"""
Root conftest.py - Properly managed async fixtures for all tests.
"""
import os
import sys
from pathlib import Path

# Load .env file before any imports that depend on settings
from dotenv import load_dotenv
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(env_path)

import pytest
import asyncio
import warnings
from typing import AsyncGenerator, Generator
from unittest.mock import MagicMock, AsyncMock

# Filter out the specific asyncio warnings during test teardown
warnings.filterwarnings("ignore", message=".*Event loop is closed.*")
warnings.filterwarnings("ignore", message=".*coroutine.*was never awaited.*")


# ============================================================================
# EVENT LOOP MANAGEMENT
# ============================================================================

@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """
    Create a single event loop for the entire test session.
    This prevents "attached to a different loop" errors.
    """
    # Create new loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    yield loop

    # Cleanup: Cancel all pending tasks
    try:
        pending = asyncio.all_tasks(loop)
        for task in pending:
            task.cancel()

        # Wait for cancellation with timeout
        if pending:
            loop.run_until_complete(
                asyncio.wait(pending, timeout=5.0)
            )
    except Exception:
        pass
    finally:
        try:
            loop.run_until_complete(loop.shutdown_asyncgens())
        except Exception:
            pass
        loop.close()


# ============================================================================
# DATABASE FIXTURES - Session Scoped Engine, Function Scoped Sessions
# ============================================================================

@pytest.fixture(scope="session")
def _db_engine(event_loop):
    """
    Create database engine once per session.
    Using sync fixture that creates async engine to avoid loop issues.
    """
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool
    from app.core.config import settings
    import re

    # Build async URL
    db_url = settings.DATABASE_URL
    # Replace database name with test database
    db_url = re.sub(r'/droidguard$', '/droidguard_test', db_url)
    if "postgresql://" in db_url and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")

    engine = create_async_engine(
        db_url,
        poolclass=NullPool,  # NullPool prevents connection sharing issues
        echo=False,
    )

    # Create tables synchronously using the event loop
    async def setup_db():
        from app.core.database import Base
        # Import all models so they register with Base.metadata
        from app.models import (
            Team, User, Device, APK, Scan, Finding, Report, AuditLog, SessionMemory
        )
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    event_loop.run_until_complete(setup_db())

    yield engine

    # Cleanup
    async def teardown_db():
        from app.core.database import Base
        # Import all models so they register with Base.metadata
        from app.models import (
            Team, User, Device, APK, Scan, Finding, Report, AuditLog, SessionMemory
        )
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
        except Exception:
            pass
        await engine.dispose()

    event_loop.run_until_complete(teardown_db())




# ============================================================================
# ASYNC DATABASE SESSION (for tests that need async fixtures)
# ============================================================================

@pytest.fixture
async def async_db_session(_db_engine) -> AsyncGenerator:
    """
    Async database session - use this for all async tests.
    Properly manages session lifecycle without event loop conflicts.
    """
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    async_session_factory = async_sessionmaker(
        _db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    async with async_session_factory() as session:
        try:
            yield session
        finally:
            await session.rollback()
            await session.close()


@pytest.fixture
async def db_session(async_db_session) -> AsyncGenerator:
    """
    Alias for async_db_session for backward compatibility.
    All tests should use async database sessions to avoid event loop conflicts.
    """
    yield async_db_session


# ============================================================================
# HTTP CLIENT FIXTURE
# ============================================================================

@pytest.fixture
async def client(async_db_session) -> AsyncGenerator:
    """
    Async HTTP client for testing API endpoints.
    Use with: async def test_something(client): response = await client.get(...)

    This fixture provides a properly async client that works inside async tests
    without nested event loop issues.
    """
    from httpx import AsyncClient, ASGITransport
    from app.main import app
    from app.core.database import get_db

    # Override database dependency
    async def override_get_db():
        yield async_db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        follow_redirects=True
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def async_client(client) -> AsyncGenerator:
    """
    Alias for 'client' fixture for backward compatibility.
    Both 'client' and 'async_client' now point to the same async fixture.
    """
    yield client


@pytest.fixture
def sync_client():
    """
    Sync HTTP client for non-async tests only.
    Most tests should use the async 'client' fixture instead.

    Use this only for synchronous test functions that don't use 'async def'.
    """
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c:
        yield c


# ============================================================================
# MOCK FIXTURES
# ============================================================================

@pytest.fixture
def mock_llm_client():
    """Mock LLM client."""
    client = MagicMock()
    client.generate = AsyncMock(return_value="Mocked response")
    client.analyze = AsyncMock(return_value={
        "decision": "proceed",
        "confidence": 0.85,
        "findings": []
    })
    return client


@pytest.fixture
def mock_mcp_client():
    """Mock MCP tool client."""
    client = MagicMock()
    client.call_tool = AsyncMock(return_value={"success": True})
    client.list_tools = AsyncMock(return_value=["frida", "adb"])
    return client


@pytest.fixture
def mock_rag_engine():
    """Mock RAG engine."""
    rag = MagicMock()
    rag.enabled = False
    rag.search = AsyncMock(return_value=[])
    return rag


@pytest.fixture
def mock_event_emitter():
    """Mock WebSocket event emitter."""
    emitter = MagicMock()
    emitter.emit = AsyncMock()
    emitter.emit_progress = AsyncMock()
    emitter.emit_finding = AsyncMock()
    return emitter


@pytest.fixture
def mock_memory_manager():
    """Mock memory manager."""
    manager = MagicMock()
    manager.store = AsyncMock()
    manager.retrieve = AsyncMock(return_value=[])
    return manager
