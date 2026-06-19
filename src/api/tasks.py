from fastapi import APIRouter, Query, status

from src.dependencies import CurrentUser, DBSession
from src.schemas.task import TaskCreate, TaskListResponse, TaskResponse, TaskUpdate
from src.services.task_service import TaskService

router = APIRouter(tags=["Tasks"])


# ---------------------------------------------------------------------------
# Tasks nested under projects
# ---------------------------------------------------------------------------


@router.get(
    "/api/projects/{project_id}/tasks",
    response_model=TaskListResponse,
    summary="List tasks for a project",
)
def list_tasks(
    project_id: int,
    db: DBSession,
    current_user: CurrentUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
):
    """Returns all tasks for the specified project. The authenticated user must own the project."""
    return TaskService(db).list_tasks(project_id, current_user, skip=skip, limit=limit)


@router.post(
    "/api/projects/{project_id}/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task in a project",
)
def create_task(
    project_id: int,
    payload: TaskCreate,
    db: DBSession,
    current_user: CurrentUser,
):
    """Creates a new task within the specified project. The authenticated user must own the project."""
    return TaskService(db).create_task(project_id, payload, current_user)


# ---------------------------------------------------------------------------
# Standalone task operations
# ---------------------------------------------------------------------------


@router.get(
    "/api/tasks/{task_id}",
    response_model=TaskResponse,
    summary="Get a specific task",
)
def get_task(task_id: int, db: DBSession, current_user: CurrentUser):
    """Retrieve a task by ID. The authenticated user must own the task's project."""
    return TaskService(db).get_task(task_id, current_user)


@router.put(
    "/api/tasks/{task_id}",
    response_model=TaskResponse,
    summary="Update a task",
)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: DBSession,
    current_user: CurrentUser,
):
    """Update a task's title, description, status, or due date. The authenticated user must own the task's project."""
    return TaskService(db).update_task(task_id, payload, current_user)


@router.delete(
    "/api/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
)
def delete_task(task_id: int, db: DBSession, current_user: CurrentUser):
    """Delete a specific task. The authenticated user must own the task's project."""
    TaskService(db).delete_task(task_id, current_user)
