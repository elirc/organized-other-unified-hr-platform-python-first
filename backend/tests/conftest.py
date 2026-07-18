"""Shared test fixtures for route-level and DB-backed backend tests.

This file is called by pytest before backend tests run.
It calls the FastAPI app factory, test DB session overrides, and reusable demo seed logic.
A junior engineer often writes tests against a different data setup than the app actually uses in development.
"""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.seed import seed_demo_data


@pytest.fixture
def test_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session(test_engine) -> Session:
    testing_session_local = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = testing_session_local()
    try:
        seed_demo_data(session)
        yield session
    finally:
        session.close()


@pytest.fixture
async def client(db_session: Session):
    app = create_app()

    def override_get_db_session():
        yield db_session

    app.dependency_overrides[get_db_session] = override_get_db_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client

    app.dependency_overrides.clear()
