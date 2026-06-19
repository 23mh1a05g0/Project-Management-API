"""
Database seeding script.

Usage (from project root):
    python scripts/seed_db.py

Or via Docker:
    docker-compose exec api python scripts/seed_db.py
"""
import sys
import os

# Ensure src is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.security import hash_password
from src.database.base import SessionLocal, create_tables
from src.database.models import Project, Task, TaskStatus, User


def seed():
    print("Creating database tables...")
    create_tables()

    db = SessionLocal()
    try:
        test_email = "testuser@example.com"
        existing = db.query(User).filter(User.email == test_email).first()

        if existing:
            print(f"Seed user '{test_email}' already exists. Skipping.")
            return

        print(f"Creating test user: {test_email}")
        user = User(
            email=test_email,
            hashed_password=hash_password("testpassword123"),
            is_active=True,
        )
        db.add(user)
        db.flush()

        print("Creating sample project...")
        project = Project(
            name="Sample Project",
            description="A demo project created by the seed script.",
            owner_id=user.id,
        )
        db.add(project)
        db.flush()

        print("Creating sample tasks...")
        tasks = [
            Task(title="Set up repository",       description="Initialize Git and project structure",   status=TaskStatus.DONE,        project_id=project.id),
            Task(title="Design database schema",   description="Define User, Project, Task ORM models", status=TaskStatus.DONE,        project_id=project.id),
            Task(title="Implement JWT auth",       description="Login, register, token validation",      status=TaskStatus.IN_PROGRESS, project_id=project.id),
            Task(title="Write tests",              description="Unit and integration tests with Pytest", status=TaskStatus.TODO,        project_id=project.id),
            Task(title="Containerize with Docker", description="Dockerfile and docker-compose.yml",     status=TaskStatus.TODO,        project_id=project.id),
        ]
        db.add_all(tasks)
        db.commit()

        print("\n✅ Seed complete!")
        print(f"   Email:    {test_email}")
        print(f"   Password: testpassword123")
        print(f"   Project:  {project.name} (id={project.id})")
        print(f"   Tasks:    {len(tasks)} created")

    except Exception as e:
        db.rollback()
        print(f"❌ Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
