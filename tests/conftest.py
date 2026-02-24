"""
AI CFO - Pytest Configuration

Shared fixtures for testing.
"""
import pytest
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.models import Base, Company, User, UserRole
from app.database import get_db
from app.main import app
from app.utils.security import get_password_hash


# Use in-memory SQLite for tests
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="function")
def db_engine():
    """Create a fresh database engine for each test."""
    engine = create_engine(
        SQLALCHEMY_TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create a fresh database session for each test."""
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=db_engine
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session):
    """Create test client with test database."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def test_company(db_session):
    """Create a test company."""
    company = Company(
        id=uuid4(),
        name="Test Company",
        slug="test-company",
        timezone="Asia/Bangkok",
        currency="THB",
    )
    db_session.add(company)
    db_session.commit()
    db_session.refresh(company)
    return company


@pytest.fixture
def test_user(db_session, test_company):
    """Create a test user."""
    user = User(
        id=uuid4(),
        email="test@example.com",
        password_hash=get_password_hash("password123"),
        full_name="Test User",
        role=UserRole.ADMIN,
        company_id=test_company.id,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_platform_admin(db_session):
    """Create a test platform admin."""
    user = User(
        id=uuid4(),
        email="admin@platform.com",
        password_hash=get_password_hash("admin123"),
        full_name="Platform Admin",
        role=UserRole.PLATFORM_ADMIN,
        company_id=None,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user):
    """Get auth headers for test user."""
    from app.utils.security import create_access_token
    
    token = create_access_token(
        user_id=test_user.id,
        company_id=test_user.company_id,
        role=test_user.role.value,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_auth_headers(test_platform_admin):
    """Get auth headers for platform admin."""
    from app.utils.security import create_access_token
    
    token = create_access_token(
        user_id=test_platform_admin.id,
        company_id=None,
        role=test_platform_admin.role.value,
    )
    return {"Authorization": f"Bearer {token}"}
