"""
Integration test conftest.py - Extends root conftest with integration-specific fixtures.
"""
import pytest
import uuid
from datetime import datetime


# ============================================================================
# TEST DATA FIXTURES
# ============================================================================

@pytest.fixture
def test_apk(db_session, event_loop):
    """Create a test APK record."""
    from app.models.models import APK

    apk = APK(
        file_path=f"/tmp/test_{uuid.uuid4().hex[:8]}.apk",
        sha256=uuid.uuid4().hex + uuid.uuid4().hex,  # 64 chars - unique hash per test
        package_name="com.test.app",
        version_name="1.0.0",
        version_code=1,
        min_sdk=21,
        target_sdk=33,
        file_size=1024000,
    )

    async def add_apk():
        db_session.add(apk)
        await db_session.commit()
        await db_session.refresh(apk)
        return {
            "id": str(apk.id),
            "package_name": apk.package_name,
            "version_name": apk.version_name,
            "file_path": apk.file_path,
            "sha256": apk.sha256,
        }

    return event_loop.run_until_complete(add_apk())


@pytest.fixture
def test_device(db_session, event_loop):
    """Create a test device record."""
    from app.models.models import Device

    device = Device(
        serial=f"emulator-{uuid.uuid4().hex[:4]}",
        model="Pixel_6",
        is_emulator=True,
        android_version="13",
        sdk_version=33,
        is_rooted=True,
        status="connected",
    )

    async def add_device():
        db_session.add(device)
        await db_session.commit()
        await db_session.refresh(device)
        return {
            "id": str(device.id),
            "serial": device.serial,
            "model": device.model,
            "name": device.model,  # Use model as name for backward compatibility
            "is_emulator": device.is_emulator,
            "status": device.status,
        }

    return event_loop.run_until_complete(add_device())


@pytest.fixture
def test_user(db_session, event_loop):
    """Create a test user record."""
    from app.models.models import User
    from uuid import uuid4

    user_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    user_password = "password123"  # Plain text password for test

    user = User(
        id=uuid4(),
        email=user_email,
        password_hash="$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyKKVj8pVj6a",  # Hash of "password123"
        name="Test User",
        is_active=True,
    )

    async def add_user():
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        return {
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "password": user_password,  # Include plain password for login tests
        }

    return event_loop.run_until_complete(add_user())


@pytest.fixture
def auth_headers(test_user):
    """Create authentication headers for test user."""
    from app.core.security import create_access_token

    # Generate valid JWT token
    access_token = create_access_token(data={"sub": test_user["id"]})

    return {
        "Authorization": f"Bearer {access_token}"
    }


@pytest.fixture
def test_scan(db_session, test_apk, test_device, test_user, event_loop):
    """Create a test scan record."""
    from app.models.models import Scan, ScanStatus, AutonomyLevel
    from uuid import UUID

    scan = Scan(
        apk_id=UUID(test_apk["id"]),  # Convert string back to UUID for database
        device_id=UUID(test_device["id"]),
        status=ScanStatus.PENDING,
        autonomy_level=AutonomyLevel.SEMI_AUTO,
        started_by=UUID(test_user["id"]),
        progress=0,
        categories=["STORAGE", "NETWORK"],
        config={},
    )

    async def add_scan():
        db_session.add(scan)
        await db_session.commit()
        await db_session.refresh(scan)
        return {
            "id": str(scan.id),
            "apk_id": str(scan.apk_id),
            "device_id": str(scan.device_id),
            "status": scan.status.value,  # Convert enum to string
        }

    return event_loop.run_until_complete(add_scan())


# ============================================================================
# AGENT FIXTURES
# ============================================================================

@pytest.fixture
def mock_tool_router():
    """Mock MCP tool router for agent tests."""
    from unittest.mock import MagicMock, AsyncMock

    router = MagicMock()
    router.call_tool = AsyncMock(return_value={"success": True, "result": {}})
    router.list_tools = AsyncMock(return_value=["frida", "adb", "apktool"])
    router.get_tool = MagicMock(return_value=MagicMock())
    return router


@pytest.fixture
def agent_dependencies(
    mock_llm_client,
    mock_tool_router,
    mock_rag_engine,
    mock_event_emitter,
    mock_memory_manager,
    db_session
):
    """Bundle of all agent dependencies."""
    from uuid import uuid4
    from app.agents.base import AgentConfig

    return {
        "scan_id": uuid4(),
        "config": AgentConfig(),
        "llm_client": mock_llm_client,
        "memory_manager": mock_memory_manager,
        "tool_router": mock_tool_router,
        "event_emitter": mock_event_emitter,
    }


@pytest.fixture
async def recon_agent(agent_dependencies):
    """Create Recon Agent with mocked dependencies."""
    from app.agents.recon import ReconAgent

    agent = ReconAgent(**agent_dependencies)

    # Initialize agent with test context
    await agent.initialize({
        "apk_path": "/tmp/test.apk",
        "build_type": "production",
        "categories": ["STORAGE", "NETWORK"],
        "api_testing_enabled": True,
        "binary_analysis_enabled": False
    })

    return agent


@pytest.fixture
async def attack_agent(agent_dependencies):
    """Create Attack Agent with mocked dependencies."""
    from app.agents.attack import AttackAgent

    agent = AttackAgent(**agent_dependencies)

    # Initialize agent with test context
    await agent.initialize({
        "attack_surface": {},
        "build_type": "production",
        "categories": ["STORAGE", "NETWORK"],
        "api_testing_enabled": True,
        "binary_analysis_enabled": False
    })

    return agent


@pytest.fixture
async def exploit_agent(agent_dependencies):
    """Create Exploit Agent with mocked dependencies."""
    from app.agents.exploit import ExploitAgent
    from uuid import uuid4

    agent = ExploitAgent(**agent_dependencies)

    # Initialize agent with test context including user decisions
    # Exploit agent requires non-empty user_decisions
    await agent.initialize({
        "findings": [],
        "autonomy_level": 2,
        "categories": ["STORAGE", "NETWORK"],
        "user_decisions": {
            str(uuid4()): "skip"  # Dummy decision to satisfy validation
        }
    })

    return agent


@pytest.fixture
async def report_agent(agent_dependencies):
    """Create Report Agent with mocked dependencies."""
    from app.agents.report import ReportAgent

    agent = ReportAgent(**agent_dependencies)

    # Initialize agent with test context
    await agent.initialize({
        "findings": [],
        "scan_metadata": {
            "apk_name": "test.apk",
            "package_name": "com.example.test",
            "scan_duration": 120
        }
    })

    return agent
