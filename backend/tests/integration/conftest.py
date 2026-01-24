"""Shared fixtures for integration tests."""

import os
import sys
from pathlib import Path

# Load .env file before any imports that depend on settings
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent.parent.parent / ".env"
load_dotenv(env_path)

import pytest
import pytest_asyncio
import asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base, get_db
from app.core.config import settings


# Test database URL (use separate test database)
# Only replace the database name at the end of the URL, not in the username
import re
TEST_DATABASE_URL = re.sub(r'/droidguard$', '/droidguard_test', settings.DATABASE_URL)


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create test database engine and tables."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, future=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create database session for tests."""
    async_session = sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    """Create test HTTP client with database session override."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(client: AsyncClient) -> dict:
    """Create a test user and return user data."""
    user_data = {
        "email": "test@example.com",
        "password": "testpassword123",
        "name": "Test User"
    }

    # Register user
    response = await client.post("/api/v1/auth/register", json=user_data)

    if response.status_code == 201:
        return {**user_data, **response.json()}

    # If user already exists, just return the data
    return user_data


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, test_user: dict) -> dict:
    """Get authentication headers for test user."""
    # Login
    response = await client.post("/api/v1/auth/login", json={
        "email": test_user["email"],
        "password": test_user["password"]
    })

    if response.status_code == 200:
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    # If auth is not implemented yet, return empty headers
    return {}


@pytest_asyncio.fixture
async def test_device(client: AsyncClient, auth_headers: dict, db_session: AsyncSession) -> dict:
    """Create a test device."""
    from app.models.device import Device

    device = Device(
        device_id="test_device_001",
        name="Test Android Device",
        type="emulator",
        status="online",
        os_version="14.0",
        api_level=34,
        architecture="x86_64",
        is_rooted=True,
        capabilities=["frida", "ssl_unpinning"],
    )

    db_session.add(device)
    await db_session.commit()
    await db_session.refresh(device)

    return {
        "id": device.id,
        "device_id": device.device_id,
        "name": device.name,
        "type": device.type,
    }


@pytest_asyncio.fixture
async def test_apk(client: AsyncClient, auth_headers: dict, db_session: AsyncSession) -> dict:
    """Create a test APK."""
    from app.models.apk import APK

    apk = APK(
        file_name="test.apk",
        file_path="/tmp/test.apk",
        file_hash="abc123def456",
        package_name="com.example.testapp",
        version_name="1.0.0",
        version_code=1,
        min_sdk=21,
        target_sdk=34,
        file_size=1024000,
    )

    db_session.add(apk)
    await db_session.commit()
    await db_session.refresh(apk)

    return {
        "id": apk.id,
        "package_name": apk.package_name,
        "version_name": apk.version_name,
        "file_path": apk.file_path,
    }


@pytest_asyncio.fixture
async def test_scan(
    client: AsyncClient,
    auth_headers: dict,
    test_apk: dict,
    test_device: dict,
    db_session: AsyncSession
) -> dict:
    """Create a test scan."""
    from app.models.scan import Scan

    scan = Scan(
        apk_id=test_apk["id"],
        device_id=test_device["id"],
        autonomy_level="semi-auto",
        status="pending",
        progress=0,
        categories=["STORAGE", "NETWORK"],
        config={},
    )

    db_session.add(scan)
    await db_session.commit()
    await db_session.refresh(scan)

    return {
        "id": scan.id,
        "apk_id": scan.apk_id,
        "device_id": scan.device_id,
        "status": scan.status,
    }


@pytest.fixture
def mock_llm_client():
    """Mock LLM client for testing without actual LLM calls."""
    from unittest.mock import AsyncMock, MagicMock

    mock_client = MagicMock()
    mock_client.generate = AsyncMock(return_value={
        "text": "Mock LLM response",
        "usage": {"prompt_tokens": 10, "completion_tokens": 20}
    })

    return mock_client
