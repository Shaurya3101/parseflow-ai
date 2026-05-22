from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from app.database import DATABASE_URL, USE_SQLITE, SessionLocal, engine, Base
from app.models import User
from app.routers import jobs

DEV_USER_ID = "a253a124-d72b-43fa-a8e8-d5efff6543c3"


def _ensure_dev_user() -> None:
    db = SessionLocal()
    try:
        if db.query(User).filter(User.id == DEV_USER_ID).first() is None:
            db.add(
                User(
                    id=DEV_USER_ID,
                    email="dev@parseflow.local",
                    hashed_api_key="dev-placeholder",
                )
            )
            db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("⚡ ParseFlow AI starting up...")
    try:
        Base.metadata.create_all(bind=engine)
    except OperationalError as e:
        print("\n❌ DATABASE CONNECTION FAILED\n")
        if USE_SQLITE:
            print(f"SQLite URL: {DATABASE_URL}")
        else:
            print("MySQL rejected the username/password in your .env file.")
            print("Fix DATABASE_URL in .env, for example:")
            print("  DATABASE_URL=mysql+pymysql://root:YOUR_REAL_PASSWORD@localhost:3306/parseflow_ai")
            print("\nOr use SQLite for local dev — add this line to .env:")
            print("  USE_SQLITE=true")
        print(f"\nDetails: {e.orig}\n")
        raise
    _ensure_dev_user()
    mode = "SQLite" if USE_SQLITE else "MySQL"
    print(f"✅ Database tables verified ({mode})")
    print("✅ ParseFlow AI is ready")
    yield
    print("🛑 ParseFlow AI shutting down...")


app = FastAPI(
    title="ParseFlow AI",
    description="Automated Document Intelligence — extract structured data from any document using Gemini AI.",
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