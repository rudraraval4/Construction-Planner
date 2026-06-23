"""Shared test fixtures: isolated in-memory DB, test client, and auth helpers."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.costing.rates import invalidate_rate_cache
from app.core.ratelimit import limiter
from app.database import Base, SessionLocal, engine, get_db
from app.main import app
from app.seed import seed_rates


@pytest.fixture
def db_engine():
    """A fresh in-memory SQLite DB per test (shared across connections)."""
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    yield test_engine
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture(autouse=True)
def _rates_in_test_db(db_engine):
    """Seed rates into the test DB and point the rate resolver (which uses the
    global SessionLocal) at it. Restores the original binding afterwards."""
    SessionLocal.configure(bind=db_engine)
    s = SessionLocal()
    try:
        seed_rates(s)  # also invalidates the cache
    finally:
        s.close()
    invalidate_rate_cache()
    yield
    SessionLocal.configure(bind=engine)
    invalidate_rate_cache()


@pytest.fixture
def client(db_engine) -> Iterator[TestClient]:
    TestingSessionLocal = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    limiter.enabled = False  # don't rate-limit the test suite
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    limiter.enabled = True


def register_user(
    client: TestClient,
    email: str = "user@test.com",
    password: str = "password123",
    name: str = "Test User",
) -> dict[str, str]:
    """Register a user and return a Bearer auth header (cookies cleared so CSRF
    isn't required for the bulk of API tests)."""
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": password, "name": name},
    )
    assert resp.status_code == 201, resp.text
    token = client.cookies.get("access_token")
    client.cookies.clear()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    return register_user(client)


@pytest.fixture
def admin_headers(client: TestClient) -> dict[str, str]:
    """Register a user, promote to admin in the DB, return a Bearer header."""
    from app.seed import promote_admin

    headers = register_user(client, email="admin@test.com")
    s = SessionLocal()
    try:
        promote_admin(s, "admin@test.com")
    finally:
        s.close()
    return headers
