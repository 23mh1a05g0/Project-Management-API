from fastapi import APIRouter, Query, status

from src.dependencies import CurrentUser, DBSession
from src.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from src.services.project_service import ProjectService

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.get(
    "",
    response_model=ProjectListResponse,
    summary="List all projects owned by the current user",
)
def list_projects(
    db: DBSession,
    current_user: CurrentUser,
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=200, description="Max records to return"),
):
    """Returns a paginated list of projects belonging to the authenticated user."""
    return ProjectService(db).list_projects(current_user, skip=skip, limit=limit)


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
def create_project(payload: ProjectCreate, db: DBSession, current_user: CurrentUser):
    """Creates a new project owned by the currently authenticated user."""
    return ProjectService(db).create_project(payload, current_user)


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get a specific project",
)
def get_project(project_id: int, db: DBSession, current_user: CurrentUser):
    """Retrieve a project by ID. The authenticated user must be the owner."""
    return ProjectService(db).get_project(project_id, current_user)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update a project",
)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: DBSession,
    current_user: CurrentUser,
):
    """Update a project's name or description. The authenticated user must be the owner."""
    return ProjectService(db).update_project(project_id, payload, current_user)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project",
)
def delete_project(project_id: int, db: DBSession, current_user: CurrentUser):
    """
    Delete a project and **all its associated tasks** (cascade).
    The authenticated user must be the owner.
    """
    ProjectService(db).delete_project(project_id, current_user)
