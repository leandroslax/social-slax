import os
from pathlib import Path
import tempfile
import hashlib

os.environ['ENVIRONMENT'] = 'test'
os.environ['ORIGIN'] = 'http://testserver'
os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(tempfile.mkdtemp()) / 'test.db')
token_file = Path(tempfile.mkdtemp()) / 'bootstrap'
bootstrap_code = 'test-bootstrap-token-with-at-least-32-characters'
token_file.write_text(hashlib.sha256(bootstrap_code.encode()).hexdigest())
os.environ['BOOTSTRAP_TOKEN_FILE'] = str(token_file)

import fakeredis  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from app.db import Base, engine, SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import EditorialSettings  # noqa: E402
from app import security, main  # noqa: E402


@pytest.fixture(autouse=True)
def database(monkeypatch, tmp_path):
    from app.config import settings
    monkeypatch.setattr(settings(), "reshare_root", str(tmp_path / "reshare"))
    Base.metadata.create_all(engine)
    cache = fakeredis.FakeRedis()
    security.cache = cache
    main.cache = cache
    with SessionLocal() as db:
        db.add(EditorialSettings(id=1))
        db.commit()
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def client():
    with TestClient(app, headers={'Origin': 'http://testserver', 'X-Slax-Request': '1'}) as client:
        yield client


@pytest.fixture
def admin(client):
    result = client.post('/api/auth/bootstrap', json={'name': 'Admin', 'email': 'admin@example.com',
        'password': 'a-long-test-password', 'token': bootstrap_code})
    assert result.status_code == 201
    return client
