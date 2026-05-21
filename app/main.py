from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import jobs


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("⚡ ParseFlow AI starting up...")
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables verified")
    print("✅ ParseFlow AI is ready")
    yield
    print("🛑 ParseFlow AI shutting down...")


app = FastAPI(
    title="ParseFlow AI",
    description="Automated Document Intelligence — extract structured data from any document using Claude AI.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "app": "ParseFlow AI",
        "version": "1.0.0"
    }


@app.get("/", tags=["System"])
def root():
    return {
        "message": "Welcome to ParseFlow AI",
        "docs": "/docs",
        "redoc": "/redoc",
    }