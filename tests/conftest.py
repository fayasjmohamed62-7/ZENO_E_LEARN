import os
import tempfile
from pathlib import Path
from typing import Generator
import pytest
from fastapi.testclient import TestClient
from app.config import settings

@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    temp_dir = tempfile.TemporaryDirectory()
    test_db = Path(temp_dir.name) / "test_zeno.db"
    settings.database_path = str(test_db)
    from app.db import init_db
    init_db()
    yield
    temp_dir.cleanup()

@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    from app.main import app
    with TestClient(app) as c:
        yield c
