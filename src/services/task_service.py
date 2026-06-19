from typing import Optional

from sqlalchemy.orm import Session

from src.core.exceptions import AuthorizationError, NotFoundError
from src.database.models import Project, Task, User
from src.database.repository import ProjectRepository, TaskRepository
from src.schemas.task import TaskCreate, TaskListResponse, TaskResponse, TaskUpdate


class TaskService:
    def __init__(self, db: Session) -> None:
        self.task_repo = TaskRepository(db)
        self.project_repo = ProjectRepository(db)

    def create_task(
        self, project_id: int, payload: TaskCreate, current_user: User
    ) -> TaskResponse:
        project = self._get_owned_project(project_id, current_user)
        task = self.task_repo.create_task(
            title=payload.title,
            description=payload.description,
            status=payload.status,
            due_date=payload.due_date,
            project_id=project.id,
        )
        return TaskResponse.model_validate(task)

    def get_task(self, task_id: int, current_user: User) -> TaskResponse:
        task = self._get_owned_task(task_id, current_user)
        return TaskResponse.model_validate(task)

    def list_tasks(
        self, project_id: int, current_user: User, skip: int = 0, limit: int = 100
    ) -> TaskListResponse:
        self._get_owned_project(project_id, current_user)
        tasks = self.task_repo.get_all_by_project(project_id, skip=skip, limit=limit)
        total = self.task_repo.count_by_project(project_id)
        return TaskListResponse(
            total=total,
            items=[TaskResponse.model_validate(t) for t in tasks],
        )

    def update_task(
        self, task_id: int, payload: TaskUpdate, current_user: User
    ) -> TaskResponse:
        task = self._get_owned_task(task_id, current_user)
        updated = self.task_repo.update_task(
            task,
            title=payload.title,
            description=payload.description,
            status=payload.status,
            due_date=payload.due_date,
        )
        return TaskResponse.model_validate(updated)

    def delete_task(self, task_id: int, current_user: User) -> None:
        task = self._get_owned_task(task_id, current_user)
        self.task_repo.delete_task(task)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_owned_project(self, project_id: int, current_user: User) -> Project:
        project: Optional[Project] = self.project_repo.get_by_id(project_id)
        if not project:
            raise NotFoundError("Project")
        if project.owner_id != current_user.id:
            raise AuthorizationError("You do not own this project")
        return project

    def _get_owned_task(self, task_id: int, current_user: User) -> Task:
        task: Optional[Task] = self.task_repo.get_by_id(task_id)
        if not task:
            raise NotFoundError("Task")
        # Verify ownership via project
        project: Optional[Project] = self.project_repo.get_by_id(task.project_id)
        if not project or project.owner_id != current_user.id:
            raise AuthorizationError("You do not own this task's project")
        return task
