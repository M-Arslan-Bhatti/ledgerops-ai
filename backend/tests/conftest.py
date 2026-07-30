import os
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test-ledgerops.db"
os.environ["UPLOAD_DIR"] = "./test-uploads"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    Path("./test-ledgerops.db").unlink(missing_ok=True)
