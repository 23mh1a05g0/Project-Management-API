import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError as PydanticValidationError

from src.api import auth, projects, tasks, users
from src.core.exceptions import AppException
from src.database.base import create_tables
from src.database.base import SessionLocal
from src.core.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Startup / shutdown lifecycle
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — creating database tables...")
    create_tables()
    _seed_database()
    logger.info("Database ready.")
    yield
    logger.info("Shutting down.")


def _seed_database() -> None:
    """Seed the database with a test user and project if they don't exist."""
    from src.core.security import hash_password
    from src.database.models import Project, Task, TaskStatus, User

    db = SessionLocal()
    try:
        test_email = "testuser@example.com"
        existing = db.query(User).filter(User.email == test_email).first()
        if existing:
            logger.info("Seed data already present — skipping.")
            return

        logger.info("Seeding database with test user, project, and tasks...")

        # Create test user
        user = User(
            email=test_email,
            hashed_password=hash_password("testpassword123"),
            is_active=True,
        )
        db.add(user)
        db.flush()

        # Create test project
        project = Project(
            name="Sample Project",
            description="A demo project seeded on startup.",
            owner_id=user.id,
        )
        db.add(project)
        db.flush()

        # Create sample tasks
        tasks_data = [
            Task(title="Set up repository", description="Initialize Git and project structure", status=TaskStatus.DONE, project_id=project.id),
            Task(title="Design database schema", description="Define User, Project, Task models", status=TaskStatus.DONE, project_id=project.id),
            Task(title="Implement authentication", description="JWT-based login and register", status=TaskStatus.IN_PROGRESS, project_id=project.id),
            Task(title="Write integration tests", description="Cover all API endpoints with Pytest", status=TaskStatus.TODO, project_id=project.id),
        ]
        db.add_all(tasks_data)
        db.commit()
        logger.info("Seed complete. Test user: testuser@example.com / testpassword123")
    except Exception as e:
        db.rollback()
        logger.error(f"Seeding failed: {e}")
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------


app = FastAPI(
    title="Project Management API",
    description=(
        "A containerized RESTful API for project and task management "
        "with JWT-based user authentication. Built with FastAPI, SQLAlchemy, and PostgreSQL."
    ),
    version="1.0.0",
    contact={"name": "API Support", "email": "support@example.com"},
    license_info={"name": "MIT"},
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Global exception handlers
# ---------------------------------------------------------------------------


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "status_code": exc.status_code},
    )


@app.exception_handler(PydanticValidationError)
async def pydantic_validation_handler(request: Request, exc: PydanticValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "status_code": 422},
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal server error occurred.", "status_code": 500},
    )


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(projects.router)
app.include_router(tasks.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@app.get("/health", tags=["Health"], summary="Health check endpoint")
def health_check():
    """Returns API health status."""
    return {"status": "healthy", "version": "1.0.0"}
