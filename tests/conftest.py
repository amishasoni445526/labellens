"""Pytest fixtures providing an isolated temporary database and FastAPI TestClient."""

import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

# Point tests at an isolated SQLite DB before importing app modules
TEST_DB_PATH = Path(__file__).parent / "test_suite.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-key-at-least-32-characters-long"
os.environ["BLOB_READ_WRITE_TOKEN"] = ""
os.environ["GROQ_API_KEY"] = ""
os.environ["GEMINI_API_KEY"] = ""

from api.database import Base, engine  # noqa: E402
from api.index import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as c:
        yield c
