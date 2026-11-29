import os
import secrets
from pathlib import Path

import pytest
from dotenv import dotenv_values
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[3]
url = make_url(
    os.environ.get("TEST_DATABASE_URL") or dotenv_values(ROOT / ".env")["DATABASE_URL"]
)
if not url.database.endswith("_test"):
    url = url.set(database="linkstar_test")
os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)
os.environ["DATA_ROOT"] = str(ROOT / ".local" / "test-files")
os.environ["APP_ENV"] = "development"
os.environ["APP_BASE_URL"] = "http://127.0.0.1:5173"

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.auth import hasher
from app.db import Base, Membership, Organization, User, engine, transaction
from app.main import app
from app.seed import seed_demo, seed_organization


@pytest.fixture(scope="session", autouse=True)
def migrate():
    assert engine.url.database.endswith("_test"), "Refusing to use a non-test database"
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")


@pytest.fixture(autouse=True)
def clean_database(migrate):
    names = ", ".join('"' + t.name + '"' for t in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {names} CASCADE"))


@pytest.fixture
def owner():
    password = secrets.token_urlsafe(24)
    with transaction() as db:
        org = Organization(name="Acceptance demo enterprise")
        db.add(org)
        db.flush()
        seed_organization(db, org)
        user = User(login="acceptance-owner", password_hash=hasher.hash(password))
        db.add(user)
        db.flush()
        db.add(
            Membership(
                org_id=org.id,
                user_id=user.id,
                role="owner",
                department_scopes=["content", "bd", "selection", "ads"],
            )
        )
        db.flush()
        seed_demo(db, org, user)
        # Remove queued sample tasks: individual tests create explicit cases.
        from app.db import AuditEvent, Job, Run, Task, TaskEvent

        for cls in [Job, Run, TaskEvent, AuditEvent, Task]:
            db.query(cls).delete()
        org.event_cursor = 0
        user_id, org_id = user.id, org.id
    return {
        "login": "acceptance-owner",
        "password": password,
        "user_id": user_id,
        "org_id": org_id,
    }


@pytest.fixture
def client(owner):
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/auth/login",
            json={"login": owner["login"], "password": owner["password"]},
        )
        assert response.status_code == 200, response.text
        client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
        yield client
