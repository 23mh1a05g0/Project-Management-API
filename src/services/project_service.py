from typing import Optional

from sqlalchemy.orm import Session

from src.core.exceptions import AuthorizationError, NotFoundError
from src.database.models import Project, User
from src.database.repository import ProjectRepository
from src.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)


class ProjectService:
    def __init__(self, db: Session) -> None:
        self.repo = ProjectRepository(db)

    def create_project(self, payload: ProjectCreate, current_user: User) -> ProjectResponse:
        project = self.repo.create_project(
            name=payload.name,
            description=payload.description,
            owner_id=current_user.id,
        )
        return ProjectResponse.model_validate(project)

    def get_project(self, project_id: int, current_user: User) -> ProjectResponse:
        project = self._get_owned_project(project_id, current_user)
        return ProjectResponse.model_validate(project)

    def list_projects(
        self, current_user: User, skip: int = 0, limit: int = 100
    ) -> ProjectListResponse:
        projects = self.repo.get_all_by_owner(current_user.id, skip=skip, limit=limit)
        total = self.repo.count_by_owner(current_user.id)
        return ProjectListResponse(
            total=total,
            items=[ProjectResponse.model_validate(p) for p in projects],
        )

    def update_project(
        self, project_id: int, payload: ProjectUpdate, current_user: User
    ) -> ProjectResponse:
        project = self._get_owned_project(project_id, current_user)
        updated = self.repo.update_project(
            project, name=payload.name, description=payload.description
        )
        return ProjectResponse.model_validate(updated)

    def delete_project(self, project_id: int, current_user: User) -> None:
        project = self._get_owned_project(project_id, current_user)
        self.repo.delete_project(project)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_owned_project(self, project_id: int, current_user: User) -> Project:
        """Fetch a project or raise 404/403 as appropriate."""
        project: Optional[Project] = self.repo.get_by_id(project_id)
        if not project:
            raise NotFoundError("Project")
        if project.owner_id != current_user.id:
            raise AuthorizationError("You do not own this project")
        return project
