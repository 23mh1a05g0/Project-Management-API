"""
Unit tests for the project service.

Tests project CRUD business logic and authorization checks
independent of the HTTP layer.
"""
import pytest

from src.core.exceptions import AuthorizationError, NotFoundError
from src.database.models import User
from src.schemas.auth import RegisterRequest
from src.schemas.project import ProjectCreate, ProjectUpdate
from src.services.auth_service import AuthService
from src.services.project_service import ProjectService


def _create_user(db, email: str = "owner@example.com") -> User:
    """Helper: register and return a User ORM object."""
    from src.database.repository import UserRepository
    from src.core.security import hash_password
    repo = UserRepository(db)
    return repo.create_user(email=email, hashed_password=hash_password("password123"))


class TestProjectService:
    def test_create_project(self, db_session):
        user = _create_user(db_session)
        service = ProjectService(db_session)

        result = service.create_project(
            ProjectCreate(name="My Project", description="Test description"), user
        )
        assert result.name == "My Project"
        assert result.description == "Test description"
        assert result.owner_id == user.id

    def test_get_project_by_owner(self, db_session):
        user = _create_user(db_session)
        service = ProjectService(db_session)
        created = service.create_project(ProjectCreate(name="Proj"), user)

        fetched = service.get_project(created.id, user)
        assert fetched.id == created.id

    def test_get_project_wrong_owner_raises_403(self, db_session):
        owner = _create_user(db_session, "owner@example.com")
        intruder = _create_user(db_session, "intruder@example.com")
        service = ProjectService(db_session)
        proj = service.create_project(ProjectCreate(name="Private"), owner)

        with pytest.raises(AuthorizationError):
            service.get_project(proj.id, intruder)

    def test_get_nonexistent_project_raises_404(self, db_session):
        user = _create_user(db_session)
        service = ProjectService(db_session)

        with pytest.raises(NotFoundError):
            service.get_project(99999, user)

    def test_list_projects_only_returns_owned(self, db_session):
        owner = _create_user(db_session, "owner@example.com")
        other = _create_user(db_session, "other@example.com")
        service = ProjectService(db_session)

        service.create_project(ProjectCreate(name="Owner Proj 1"), owner)
        service.create_project(ProjectCreate(name="Owner Proj 2"), owner)
        service.create_project(ProjectCreate(name="Other Proj"), other)

        result = service.list_projects(owner)
        assert result.total == 2
        assert all(p.owner_id == owner.id for p in result.items)

    def test_update_project(self, db_session):
        user = _create_user(db_session)
        service = ProjectService(db_session)
        proj = service.create_project(ProjectCreate(name="Old Name"), user)

        updated = service.update_project(proj.id, ProjectUpdate(name="New Name"), user)
        assert updated.name == "New Name"

    def test_update_project_wrong_owner_raises_403(self, db_session):
        owner = _create_user(db_session, "owner@example.com")
        intruder = _create_user(db_session, "intruder@example.com")
        service = ProjectService(db_session)
        proj = service.create_project(ProjectCreate(name="Private"), owner)

        with pytest.raises(AuthorizationError):
            service.update_project(proj.id, ProjectUpdate(name="Hacked"), intruder)

    def test_delete_project(self, db_session):
        user = _create_user(db_session)
        service = ProjectService(db_session)
        proj = service.create_project(ProjectCreate(name="To Delete"), user)

        service.delete_project(proj.id, user)

        with pytest.raises(NotFoundError):
            service.get_project(proj.id, user)

    def test_delete_project_wrong_owner_raises_403(self, db_session):
        owner = _create_user(db_session, "owner@example.com")
        intruder = _create_user(db_session, "intruder@example.com")
        service = ProjectService(db_session)
        proj = service.create_project(ProjectCreate(name="Protected"), owner)

        with pytest.raises(AuthorizationError):
            service.delete_project(proj.id, intruder)
