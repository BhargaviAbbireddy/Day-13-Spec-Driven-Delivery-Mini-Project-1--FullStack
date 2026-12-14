from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import User
from app.security import create_access_token, hash_password


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _enable_fks(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def users(db_session: Session) -> dict[str, User]:
    emp1 = User(
        email="emp1@example.com",
        full_name="Employee One",
        role="employee",
        hashed_password=hash_password("Pass123!"),
    )
    emp2 = User(
        email="emp2@example.com",
        full_name="Employee Two",
        role="employee",
        hashed_password=hash_password("Pass123!"),
    )
    agent = User(
        email="agent1@example.com",
        full_name="Agent One",
        role="agent",
        hashed_password=hash_password("Pass123!"),
    )
    db_session.add_all([emp1, emp2, agent])
    db_session.commit()
    for u in (emp1, emp2, agent):
        db_session.refresh(u)
    return {"emp1": emp1, "emp2": emp2, "agent": agent}


@pytest.fixture()
def auth_headers(users: dict[str, User]) -> dict[str, dict[str, str]]:
    return {
        key: {"Authorization": f"Bearer {create_access_token(user)}"}
        for key, user in users.items()
    }
