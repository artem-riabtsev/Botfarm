import pytest
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool

from app.main import app
from app.database import get_db
from app.models import Base

# Тестовая PostgreSQL база
TEST_DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5433/botfarm_test"

engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool,
)

TestingAsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    async with TestingAsyncSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True, scope="function")
async def setup_database():
    """Создает таблицы перед каждым тестом и удаляет после"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """HTTP клиент для тестирования"""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        yield client


@pytest.fixture
async def sample_user_data():
    return {
        "login": "test@example.com",
        "password": "secret123",
        "project_id": "123e4567-e89b-12d3-a456-426614174000",
        "env": "prod",
        "domain": "regular"
    }


@pytest.fixture
async def created_user(client, sample_user_data):
    response = await client.post("/users/", json=sample_user_data)
    assert response.status_code == 201
    return response.json()