# 🗂️ ProjectFlow — Containerized Project Management API

A production-ready, containerized RESTful API for project and task management with JWT-based user authentication. Built with **Python 3.12 + FastAPI**, **SQLAlchemy ORM**, and **PostgreSQL**, fully orchestrated with **Docker Compose**.

---

## ✨ Features

- 🔐 **JWT Authentication** — Secure register/login with bcrypt password hashing
- 📁 **Project Management** — Full CRUD with owner-based authorization
- ✅ **Task Tracking** — Tasks with TODO / IN_PROGRESS / DONE status, optional due dates
- 🏛️ **Repository Pattern** — Clean data-access layer decoupled from business logic
- 🐳 **Docker Compose** — One-command setup for API + PostgreSQL + Frontend
- 🌱 **Auto-seeding** — Test user and sample project created on first startup
- 📖 **Swagger UI** — Interactive API docs at `/docs`
- 🖥️ **Frontend Dashboard** — Bootstrap 5 + Vanilla JS SPA at port 3000
- 🧪 **Full Test Suite** — Unit + integration tests with Pytest

---

## 🏗️ Architecture

```
project-management-api/
├── src/
│   ├── api/               # HTTP layer — routers for auth, users, projects, tasks
│   ├── core/              # Security (JWT + bcrypt), config, custom exceptions
│   ├── database/          # ORM models, sync SQLAlchemy engine, Repository pattern
│   ├── schemas/           # Pydantic v2 request/response models
│   ├── services/          # Business logic — auth, project, task services
│   ├── dependencies.py    # FastAPI Depends: get_current_user, get_db
│   └── main.py            # App factory, CORS, exception handlers, startup events
├── frontend/              # Bootstrap 5 SPA (served via nginx)
├── tests/
│   ├── conftest.py        # SQLite test DB, TestClient, shared fixtures
│   ├── unit/              # Service-layer unit tests (no HTTP)
│   └── integration/       # Full API endpoint integration tests
├── scripts/seed_db.py     # Standalone DB seeding script
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── requirements.txt
```

### Layered Architecture

```
HTTP Request
    │
    ▼
┌─────────────────────────────┐
│   API Layer (src/api/)      │  ← FastAPI routers, request validation
│   auth.py / projects.py     │
│   tasks.py / users.py       │
└────────────┬────────────────┘
             │ calls
             ▼
┌─────────────────────────────┐
│  Service Layer (src/services│  ← Business logic, authorization checks
│  auth_service.py            │
│  project_service.py         │
│  task_service.py            │
└────────────┬────────────────┘
             │ uses
             ▼
┌─────────────────────────────┐
│  Repository Layer           │  ← All DB access encapsulated here
│  (src/database/repository)  │
│  UserRepository             │
│  ProjectRepository          │
│  TaskRepository             │
└────────────┬────────────────┘
             │ ORM
             ▼
┌─────────────────────────────┐
│  Database (PostgreSQL)      │  ← SQLAlchemy models + psycopg2
│  users / projects / tasks   │
└─────────────────────────────┘
```

### Entity Relationship Diagram

```
┌──────────────┐        ┌──────────────────┐        ┌──────────────────┐
│    users     │        │    projects      │        │      tasks       │
├──────────────┤        ├──────────────────┤        ├──────────────────┤
│ id (PK)      │──(1:N)─│ id (PK)          │──(1:N)─│ id (PK)          │
│ email        │        │ name             │        │ title            │
│ hashed_pass  │        │ description      │        │ description      │
│ is_active    │        │ owner_id (FK)    │        │ status (enum)    │
│ created_at   │        │ created_at       │        │ due_date         │
└──────────────┘        │ updated_at       │        │ project_id (FK)  │
                        └──────────────────┘        │ created_at       │
                                                    │ updated_at       │
                                                    └──────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- Git

### 1. Clone and configure

```bash
git clone <your-repo-url>
cd project-management-api

# Copy environment file
cp .env.example .env
```

### 2. One-command startup

```bash
docker-compose up --build
```

This will:
1. Start PostgreSQL 15 with a health check
2. Build and start the FastAPI application (waits for DB to be healthy)
3. Automatically create all database tables
4. Seed a test user + sample project + tasks
5. Start the nginx frontend server

### 3. Access the services

| Service | URL |
|---|---|
| **API** | http://localhost:8000 |
| **Swagger UI (Interactive Docs)** | http://localhost:8000/docs |
| **ReDoc** | http://localhost:8000/redoc |
| **Frontend Dashboard** | http://localhost:8085 |
| **Health Check** | http://localhost:8000/health |

### 4. Test with the seeded credentials

```
Email:    testuser@example.com
Password: testpassword123
```

---

## 🌱 Database Seeding

The database is **automatically seeded on first startup** via the FastAPI lifespan event. It creates:
- 1 test user (`testuser@example.com` / `testpassword123`)
- 1 sample project (`Sample Project`)
- 4 sample tasks with varied statuses

To manually re-seed:
```bash
docker-compose exec api python scripts/seed_db.py
```

---

## 📡 API Reference

All authenticated endpoints require the `Authorization: Bearer <token>` header.

### Authentication

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/auth/register` | No | Register a new user |
| `POST` | `/api/auth/login` | No | Login, returns JWT token |

#### POST `/api/auth/register`
```json
// Request
{ "email": "user@example.com", "password": "mypassword123" }

// Response 201
{ "id": 1, "email": "user@example.com", "is_active": true, "created_at": "..." }
```

#### POST `/api/auth/login`
```json
// Request
{ "email": "user@example.com", "password": "mypassword123" }

// Response 200
{ "access_token": "eyJ...", "token_type": "bearer" }
```

---

### Users

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/users/me` | ✅ | Get current user profile |

```json
// Response 200
{ "id": 1, "email": "user@example.com", "is_active": true, "created_at": "..." }
```

---

### Projects

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/projects` | ✅ | List own projects (paginated) |
| `POST` | `/api/projects` | ✅ | Create a project |
| `GET` | `/api/projects/{id}` | ✅ | Get a project |
| `PUT` | `/api/projects/{id}` | ✅ | Update a project |
| `DELETE` | `/api/projects/{id}` | ✅ | Delete a project + all tasks |

#### POST `/api/projects`
```json
// Request
{ "name": "Website Redesign", "description": "Redesign the company website" }

// Response 201
{ "id": 1, "name": "Website Redesign", "description": "...", "owner_id": 1, "created_at": "...", "updated_at": "..." }
```

#### GET `/api/projects?skip=0&limit=10`
```json
// Response 200
{
  "total": 3,
  "items": [{ "id": 1, "name": "Website Redesign", ... }]
}
```

---

### Tasks

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/projects/{projectId}/tasks` | ✅ | List tasks for a project |
| `POST` | `/api/projects/{projectId}/tasks` | ✅ | Create a task |
| `GET` | `/api/tasks/{id}` | ✅ | Get a task |
| `PUT` | `/api/tasks/{id}` | ✅ | Update a task |
| `DELETE` | `/api/tasks/{id}` | ✅ | Delete a task |

#### POST `/api/projects/{projectId}/tasks`
```json
// Request
{
  "title": "Design mockups",
  "description": "Create Figma mockups for all pages",
  "status": "TODO",
  "due_date": "2025-12-31T23:59:00"
}

// Response 201
{ "id": 1, "title": "Design mockups", "status": "TODO", "project_id": 1, ... }
```

#### PUT `/api/tasks/{id}`
```json
// Request (all fields optional)
{ "status": "IN_PROGRESS" }

// Response 200
{ "id": 1, "title": "Design mockups", "status": "IN_PROGRESS", ... }
```

### Status Values

| Value | Meaning |
|---|---|
| `TODO` | Not started |
| `IN_PROGRESS` | Currently being worked on |
| `DONE` | Completed |

---

## 🔒 Authorization Rules

| Scenario | Response |
|---|---|
| Missing or invalid JWT | `401 Unauthorized` |
| Accessing another user's resource | `403 Forbidden` |
| Resource not found | `404 Not Found` |
| Duplicate email on register | `409 Conflict` |
| Invalid request body | `422 Unprocessable Entity` |
| Server error | `500 Internal Server Error` |

---

## 🧪 Running Tests

Tests use **SQLite in-memory** so no Docker is needed for the unit/integration test suite.

### Install dependencies locally

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Run all tests

```bash
pytest
```

### Run with coverage report

```bash
pytest --cov=src --cov-report=term-missing
```

### Run inside Docker

```bash
docker-compose exec api pytest tests/ -v --tb=short
```

### Test structure

```
tests/
├── conftest.py                      # Shared fixtures (test DB, client, auth headers)
├── unit/
│   ├── test_auth_service.py         # Password hashing, JWT, register/login logic
│   └── test_project_service.py      # Project CRUD + 403/404 authorization checks
└── integration/
    ├── test_api_auth.py             # /register, /login, /users/me endpoints
    └── test_api_projects.py         # Full projects + tasks CRUD via HTTP
```

---

## 🐳 Docker Details

### Services

| Service | Image | Port | Description |
|---|---|---|---|
| `db` | `postgres:15-alpine` | 5432 | PostgreSQL database with health check |
| `api` | Custom (Python 3.12 slim) | 8000 | FastAPI application |
| `frontend` | `nginx:alpine` | 3000 | Static Bootstrap 5 frontend |

### Useful commands

```bash
# Start all services
docker-compose up --build

# Start in background
docker-compose up -d

# View API logs
docker-compose logs -f api

# Restart just the API
docker-compose restart api

# Connect to PostgreSQL
docker-compose exec db psql -U user -d project_management_db

# Run seed script manually
docker-compose exec api python scripts/seed_db.py

# Stop and remove containers + volumes
docker-compose down -v
```

---

## ⚙️ Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql://user:password@db:5432/project_management_db` | PostgreSQL connection string |
| `SECRET_KEY` | — | JWT signing key (change in production!) |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | JWT expiry in minutes |
| `DB_NAME` | `project_management_db` | PostgreSQL database name |
| `DB_USER` | `user` | PostgreSQL username |
| `DB_PASSWORD` | `password` | PostgreSQL password |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.12, FastAPI 0.111 |
| **ORM** | SQLAlchemy 2.0 (sync) |
| **DB Driver** | psycopg2-binary |
| **Validation** | Pydantic v2 |
| **Auth** | python-jose (JWT), passlib (bcrypt) |
| **Database** | PostgreSQL 15 |
| **Containerization** | Docker, Docker Compose |
| **Testing** | Pytest, httpx |
| **Frontend** | HTML5, Bootstrap 5, Vanilla JS |
| **Web Server** | Uvicorn, Nginx |

---

## 📝 Design Decisions

1. **Sync SQLAlchemy** — The assignment does not require async I/O. Sync `Session` + `create_engine()` + `psycopg2-binary` keeps the stack simple, debuggable, and idiomatic.

2. **Repository Pattern** — Each entity (User, Project, Task) has its own repository class in `src/database/repository.py`. Services call only repository methods, never the ORM directly. This makes services fully unit-testable with mock repositories.

3. **SQLite for tests** — Integration tests use an in-memory SQLite database via dependency override of `get_db`. This means tests run instantly without Docker.

4. **Startup auto-seeding** — The FastAPI `lifespan` event handler creates tables and seeds data on first run. This ensures `docker-compose up` truly requires zero additional steps.

5. **Cascading deletes** — Deleting a project cascades to all its tasks via `cascade="all, delete-orphan"` on the SQLAlchemy relationship, ensuring no orphan tasks remain.

6. **JWT in Bearer header** — The `Authorization: Bearer <token>` pattern follows RFC 6750. Tokens are stateless and contain the user's email as the subject claim.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'Add my feature'`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
