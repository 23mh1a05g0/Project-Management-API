"""
Integration tests for Projects and Tasks API endpoints.
Tests full CRUD cycle, authorization, and error handling.
"""
import pytest


# ===========================================================================
# Projects
# ===========================================================================


class TestCreateProject:
    def test_create_project_returns_201(self, client, auth_headers):
        response = client.post(
            "/api/projects",
            json={"name": "My Project", "description": "A test project"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "My Project"
        assert data["description"] == "A test project"
        assert "id" in data
        assert "owner_id" in data

    def test_create_project_unauthenticated_returns_401(self, client):
        response = client.post(
            "/api/projects",
            json={"name": "Unauthorized Project"},
        )
        assert response.status_code == 401

    def test_create_project_blank_name_returns_422(self, client, auth_headers):
        response = client.post(
            "/api/projects",
            json={"name": "   "},
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_create_project_missing_name_returns_422(self, client, auth_headers):
        response = client.post(
            "/api/projects",
            json={"description": "no name"},
            headers=auth_headers,
        )
        assert response.status_code == 422


class TestGetProject:
    def test_get_own_project_returns_200(self, client, auth_headers, sample_project):
        response = client.get(
            f"/api/projects/{sample_project['id']}",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["id"] == sample_project["id"]

    def test_get_nonexistent_project_returns_404(self, client, auth_headers):
        response = client.get("/api/projects/99999", headers=auth_headers)
        assert response.status_code == 404

    def test_get_other_users_project_returns_403(self, client, sample_project):
        # Register a second user and try to access first user's project
        client.post(
            "/api/auth/register",
            json={"email": "intruder@example.com", "password": "intruderpass123"},
        )
        login = client.post(
            "/api/auth/login",
            json={"email": "intruder@example.com", "password": "intruderpass123"},
        )
        intruder_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        response = client.get(
            f"/api/projects/{sample_project['id']}",
            headers=intruder_headers,
        )
        assert response.status_code == 403


class TestListProjects:
    def test_list_projects_returns_only_owned(self, client, auth_headers, sample_project):
        # Create a second project
        client.post(
            "/api/projects",
            json={"name": "Project 2"},
            headers=auth_headers,
        )
        response = client.get("/api/projects", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    def test_list_projects_unauthenticated_returns_401(self, client):
        response = client.get("/api/projects")
        assert response.status_code == 401

    def test_list_projects_pagination(self, client, auth_headers):
        for i in range(5):
            client.post("/api/projects", json={"name": f"Project {i}"}, headers=auth_headers)
        response = client.get("/api/projects?skip=0&limit=2", headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json()["items"]) == 2
        assert response.json()["total"] == 5


class TestUpdateProject:
    def test_update_project_returns_updated(self, client, auth_headers, sample_project):
        response = client.put(
            f"/api/projects/{sample_project['id']}",
            json={"name": "Updated Name", "description": "Updated desc"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Updated Name"

    def test_update_nonexistent_project_returns_404(self, client, auth_headers):
        response = client.put(
            "/api/projects/99999",
            json={"name": "Ghost"},
            headers=auth_headers,
        )
        assert response.status_code == 404

    def test_update_other_users_project_returns_403(self, client, sample_project):
        client.post(
            "/api/auth/register",
            json={"email": "attacker@example.com", "password": "attackerpass123"},
        )
        login = client.post(
            "/api/auth/login",
            json={"email": "attacker@example.com", "password": "attackerpass123"},
        )
        attacker_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        response = client.put(
            f"/api/projects/{sample_project['id']}",
            json={"name": "Hijacked"},
            headers=attacker_headers,
        )
        assert response.status_code == 403


class TestDeleteProject:
    def test_delete_project_returns_204(self, client, auth_headers, sample_project):
        response = client.delete(
            f"/api/projects/{sample_project['id']}",
            headers=auth_headers,
        )
        assert response.status_code == 204

    def test_deleted_project_returns_404(self, client, auth_headers, sample_project):
        client.delete(f"/api/projects/{sample_project['id']}", headers=auth_headers)
        response = client.get(f"/api/projects/{sample_project['id']}", headers=auth_headers)
        assert response.status_code == 404

    def test_delete_cascades_to_tasks(self, client, auth_headers, sample_project):
        # Create a task
        task = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "Task to delete", "status": "TODO"},
            headers=auth_headers,
        ).json()

        # Delete the project
        client.delete(f"/api/projects/{sample_project['id']}", headers=auth_headers)

        # Task should no longer exist
        response = client.get(f"/api/tasks/{task['id']}", headers=auth_headers)
        assert response.status_code == 404


# ===========================================================================
# Tasks
# ===========================================================================


class TestCreateTask:
    def test_create_task_returns_201(self, client, auth_headers, sample_project):
        response = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "My Task", "description": "Do the thing", "status": "TODO"},
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "My Task"
        assert data["status"] == "TODO"
        assert data["project_id"] == sample_project["id"]

    def test_create_task_invalid_status_returns_422(self, client, auth_headers, sample_project):
        response = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "Task", "status": "INVALID_STATUS"},
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_create_task_in_other_users_project_returns_403(self, client, sample_project):
        client.post(
            "/api/auth/register",
            json={"email": "stranger@example.com", "password": "strangerpass123"},
        )
        login = client.post(
            "/api/auth/login",
            json={"email": "stranger@example.com", "password": "strangerpass123"},
        )
        stranger_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        response = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "Injected Task"},
            headers=stranger_headers,
        )
        assert response.status_code == 403


class TestGetTask:
    def test_get_task_returns_200(self, client, auth_headers, sample_project):
        task = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "Fetch Me"},
            headers=auth_headers,
        ).json()
        response = client.get(f"/api/tasks/{task['id']}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["title"] == "Fetch Me"

    def test_get_nonexistent_task_returns_404(self, client, auth_headers):
        response = client.get("/api/tasks/99999", headers=auth_headers)
        assert response.status_code == 404


class TestUpdateTask:
    def test_update_task_status(self, client, auth_headers, sample_project):
        task = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "Update Me", "status": "TODO"},
            headers=auth_headers,
        ).json()
        response = client.put(
            f"/api/tasks/{task['id']}",
            json={"status": "IN_PROGRESS"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == "IN_PROGRESS"

    def test_update_task_title_and_description(self, client, auth_headers, sample_project):
        task = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "Old Title"},
            headers=auth_headers,
        ).json()
        response = client.put(
            f"/api/tasks/{task['id']}",
            json={"title": "New Title", "description": "New desc"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["title"] == "New Title"


class TestDeleteTask:
    def test_delete_task_returns_204(self, client, auth_headers, sample_project):
        task = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "Delete Me"},
            headers=auth_headers,
        ).json()
        response = client.delete(f"/api/tasks/{task['id']}", headers=auth_headers)
        assert response.status_code == 204

    def test_deleted_task_returns_404(self, client, auth_headers, sample_project):
        task = client.post(
            f"/api/projects/{sample_project['id']}/tasks",
            json={"title": "Gone"},
            headers=auth_headers,
        ).json()
        client.delete(f"/api/tasks/{task['id']}", headers=auth_headers)
        response = client.get(f"/api/tasks/{task['id']}", headers=auth_headers)
        assert response.status_code == 404


class TestListTasks:
    def test_list_tasks_for_project(self, client, auth_headers, sample_project):
        for i in range(3):
            client.post(
                f"/api/projects/{sample_project['id']}/tasks",
                json={"title": f"Task {i}"},
                headers=auth_headers,
            )
        response = client.get(
            f"/api/projects/{sample_project['id']}/tasks",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["total"] == 3
        assert len(response.json()["items"]) == 3
