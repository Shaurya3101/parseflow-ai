from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Job
from app.schemas import JobListResponse, JobResponse
from app.services.ai_service import extract_document

router = APIRouter()

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/tiff",
    "image/webp",
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

DB = Annotated[Session, Depends(get_db)]


@router.post(
    "/upload",
    response_model=JobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload a document for processing",
)
async def upload_document(
    db: DB,
    file: UploadFile = File(..., description="PDF or image file to process"),
    document_type: str | None = Query(default=None, max_length=100),
):
    if not file.content_type or file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_FILE_TYPE",
                "message": f"File type '{file.content_type}' is not supported.",
                "details": {"allowed_types": list(ALLOWED_MIME_TYPES)},
            },
        )

    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "FILE_TOO_LARGE",
                "message": "File size exceeds the 10MB limit.",
                "details": {
                    "max_size_mb": 10,
                    "received_size_mb": round(len(file_bytes) / (1024 * 1024), 2),
                },
            },
        )

    new_job = Job(
        user_id="a253a124-d72b-43fa-a8e8-d5efff6543c3",
        status="processing",
        document_type=document_type,
        file_name=file.filename,
        file_mime_type=file.content_type,
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)

    try:
        result = extract_document(
            file_bytes, file.content_type or "application/octet-stream"
        )
        new_job.status = "completed"
        new_job.document_type = result.get("document_type", document_type)
        new_job.confidence = result.get("confidence")
        new_job.extracted_fields = result.get("extracted_fields")
        new_job.page_count = result.get("page_count")
        new_job.processing_time_ms = result.get("processing_time_ms")
        db.commit()
        db.refresh(new_job)
    except Exception as e:
        new_job.status = "failed"
        new_job.error = str(e)
        db.commit()
        db.refresh(new_job)

    return JobResponse.model_validate(new_job)


@router.get(
    "/{job_id}",
    response_model=JobResponse,
    summary="Get job status",
)
def get_job(job_id: str, db: DB):
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "JOB_NOT_FOUND",
                "message": f"No job found with ID '{job_id}'.",
            },
        )

    return JobResponse.model_validate(job)


@router.get(
    "/",
    response_model=JobListResponse,
    summary="List all jobs",
)
def list_jobs(
    db: DB,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
):
    query = db.query(Job)

    if status_filter:
        query = query.filter(Job.status == status_filter)

    total = query.count()
    offset = (page - 1) * page_size

    jobs = (
        query
        .order_by(Job.created_at.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return JobListResponse(
        items=[JobResponse.model_validate(j) for j in jobs],
        total=total,
        page=page,
        page_size=page_size,
        has_next=(offset + len(jobs)) < total,
    )
