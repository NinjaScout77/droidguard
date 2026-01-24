"""Tests for Attack Agent."""

import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock

from app.agents.base import AgentType, AgentConfig, AgentStatus
from app.agents.attack import AttackAgent, Finding
from app.llm.client import LLMClient
from app.memory.manager import MemoryManager
from app.core.events import EventEmitter


@pytest.fixture
def mock_llm_client():
    """Mock LLM client."""
    llm = MagicMock(spec=LLMClient)
    llm.generate = AsyncMock(return_value={
        "dynamic_tests": [],
        "exploitable": True,
        "confidence": 0.8,
        "tier": 2,
        "reasoning": "Test reasoning",
        "prerequisites": [],
        "impact_if_exploited": "Test impact",
        "safe_poc_possible": True,
        "poc_approach": "Test approach",
        "evidence_to_collect": []
    })
    return llm


@pytest.fixture
def mock_memory_manager():
    """Mock memory manager."""
    memory = MagicMock(spec=MemoryManager)
    memory.get_prompt = AsyncMock(return_value="Mock prompt: {finding}")
    memory.store_findings = AsyncMock()
    memory.get_findings = AsyncMock(return_value=[])
    memory.compress = AsyncMock(return_value="{compressed}")
    return memory


@pytest.fixture
def mock_tool_router():
    """Mock tool router."""
    router = MagicMock()
    router.call = AsyncMock(return_value={
        "output": "Test output",
        "success": True
    })
    return router


@pytest.fixture
def mock_event_emitter():
    """Mock event emitter."""
    emitter = MagicMock(spec=EventEmitter)
    emitter.emit = AsyncMock()
    return emitter


@pytest.fixture
def attack_agent(
    mock_llm_client,
    mock_memory_manager,
    mock_tool_router,
    mock_event_emitter
):
    """Create attack agent for testing."""
    scan_id = uuid4()
    config = AgentConfig(autonomy_level=2)

    agent = AttackAgent(
        scan_id=scan_id,
        config=config,
        llm_client=mock_llm_client,
        memory_manager=mock_memory_manager,
        tool_router=mock_tool_router,
        event_emitter=mock_event_emitter
    )
    return agent


@pytest.fixture
def sample_attack_surface():
    """Sample attack surface document."""
    return {
        "package_name": "com.example.test",
        "version_name": "1.0",
        "exported_components": [
            {
                "type": "activity",
                "name": "com.example.MainActivity",
                "risk_level": "medium",
                "permissions": []
            }
        ],
        "dangerous_permissions": ["READ_CONTACTS", "ACCESS_FINE_LOCATION"],
        "debuggable": True,
        "backup_enabled": True,
        "suggested_tests": []
    }


@pytest.mark.asyncio
async def test_attack_agent_initialization(attack_agent, sample_attack_surface):
    """Test attack agent initialization."""
    context = {
        "attack_surface": sample_attack_surface,
        "build_type": "production",
        "categories": ["STORAGE", "PLATFORM"]
    }

    await attack_agent.initialize(context)

    assert attack_agent.status == AgentStatus.IDLE
    assert attack_agent.attack_surface == sample_attack_surface
    assert attack_agent.build_type == "production"
    assert attack_agent.categories == ["STORAGE", "PLATFORM"]


@pytest.mark.asyncio
async def test_get_tests_to_run(attack_agent, sample_attack_surface):
    """Test test selection based on categories."""
    attack_agent.attack_surface = sample_attack_surface
    attack_agent.build_type = "production"
    attack_agent.categories = ["STORAGE", "PLATFORM"]

    tests = await attack_agent._get_tests_to_run()

    assert len(tests) > 0
    # Should have STORAGE and PLATFORM tests
    storage_tests = [t for t in tests if t.get("category") == "STORAGE"]
    platform_tests = [t for t in tests if t.get("category") == "PLATFORM"]

    assert len(storage_tests) > 0
    assert len(platform_tests) > 0


@pytest.mark.asyncio
async def test_get_tests_skip_dev_tests(attack_agent, sample_attack_surface):
    """Test that dev build skips certain tests."""
    attack_agent.attack_surface = sample_attack_surface
    attack_agent.build_type = "dev"
    attack_agent.categories = ["CODE"]

    tests = await attack_agent._get_tests_to_run()

    # CODE-001 (debug mode) and CODE-002 (obfuscation) should be skipped in dev
    test_ids = [t["id"] for t in tests]
    assert "CODE-001" not in test_ids
    assert "CODE-002" not in test_ids


@pytest.mark.asyncio
async def test_test_storage_sharedprefs(attack_agent, mock_tool_router, sample_attack_surface):
    """Test SharedPreferences security test."""
    attack_agent.attack_surface = sample_attack_surface

    mock_tool_router.call.return_value = {
        "output": "password=mySecretPassword123\ntoken=abc123def456"
    }

    test = {
        "id": "STORAGE-001",
        "name": "SharedPreferences Sensitive Data",
        "category": "STORAGE"
    }

    findings = await attack_agent._test_storage(test)

    assert len(findings) == 1
    assert findings[0].title == "Sensitive Data in SharedPreferences"
    assert findings[0].severity == "high"
    assert "password" in findings[0].evidence["output"]


@pytest.mark.asyncio
async def test_test_storage_backup_enabled(attack_agent, sample_attack_surface):
    """Test backup enabled detection."""
    attack_agent.attack_surface = sample_attack_surface
    attack_agent.attack_surface["backup_enabled"] = True

    test = {
        "id": "STORAGE-006",
        "name": "Backup Enabled",
        "category": "STORAGE"
    }

    findings = await attack_agent._test_storage(test)

    assert len(findings) == 1
    assert "Backup Enabled" in findings[0].title
    assert findings[0].severity == "medium"


@pytest.mark.asyncio
async def test_test_platform_exported_activities(attack_agent, mock_tool_router, sample_attack_surface):
    """Test exported activity detection."""
    attack_agent.attack_surface = sample_attack_surface

    mock_tool_router.call.return_value = {
        "output": "Starting: Intent { cmp=com.example.test/.MainActivity }"
    }

    test = {
        "id": "PLATFORM-001",
        "name": "Exported Activities",
        "category": "PLATFORM"
    }

    findings = await attack_agent._test_platform(test)

    assert len(findings) == 1
    assert "Exported Activity Accessible" in findings[0].title


@pytest.mark.asyncio
async def test_test_platform_dangerous_permissions(attack_agent, sample_attack_surface):
    """Test dangerous permissions detection."""
    attack_agent.attack_surface = sample_attack_surface

    test = {
        "id": "PLATFORM-008",
        "name": "Dangerous Permissions",
        "category": "PLATFORM"
    }

    findings = await attack_agent._test_platform(test)

    assert len(findings) == 1
    assert "Dangerous Permissions Requested" in findings[0].title
    assert len(findings[0].evidence["permissions"]) == 2


@pytest.mark.asyncio
async def test_test_code_debug_mode(attack_agent, sample_attack_surface):
    """Test debug mode detection."""
    attack_agent.attack_surface = sample_attack_surface
    attack_agent.attack_surface["debuggable"] = True
    attack_agent.build_type = "production"

    test = {
        "id": "CODE-001",
        "name": "Debug Mode Enabled",
        "category": "CODE"
    }

    findings = await attack_agent._test_code(test)

    assert len(findings) == 1
    assert "Debug Mode Enabled" in findings[0].title
    assert findings[0].severity == "high"  # High in production


@pytest.mark.asyncio
async def test_assess_exploitability(attack_agent, mock_llm_client):
    """Test exploitability assessment."""
    finding = Finding(
        id="TEST-001",
        title="Test Finding",
        description="Test description",
        severity="high",
        category="PLATFORM",
        test_id="PLATFORM-001",
        affected_component="MainActivity",
        evidence={}
    )

    mock_llm_client.generate.return_value = {
        "exploitable": True,
        "confidence": 0.9,
        "tier": 2,
        "reasoning": "Can be exploited via ADB",
        "safe_poc_possible": True
    }

    result = await attack_agent._assess_exploitability(finding)

    assert result["exploitable"] is True
    assert result["confidence"] == 0.9
    assert result["tier"] == 2
    assert result["safe_poc_possible"] is True


@pytest.mark.asyncio
async def test_deduplicate_findings(attack_agent):
    """Test finding deduplication."""
    findings = [
        Finding(
            id="1", title="Test Finding", description="Desc",
            severity="high", category="PLATFORM", test_id="TEST-001",
            affected_component="MainActivity", evidence={}
        ),
        Finding(
            id="2", title="Test Finding", description="Desc",
            severity="high", category="PLATFORM", test_id="TEST-001",
            affected_component="MainActivity", evidence={}
        ),
        Finding(
            id="3", title="Different Finding", description="Desc",
            severity="medium", category="STORAGE", test_id="TEST-002",
            affected_component="SharedPrefs", evidence={}
        )
    ]

    deduplicated = await attack_agent._deduplicate_findings(findings)

    assert len(deduplicated) == 2  # First two are duplicates


@pytest.mark.asyncio
async def test_contains_sensitive_data(attack_agent):
    """Test sensitive data detection."""
    assert attack_agent._contains_sensitive_data("password=secret123") is True
    assert attack_agent._contains_sensitive_data("api_key=abc123") is True
    assert attack_agent._contains_sensitive_data("random_text") is False


@pytest.mark.asyncio
async def test_attack_agent_execution(attack_agent, sample_attack_surface):
    """Test full attack agent execution."""
    context = {
        "attack_surface": sample_attack_surface,
        "build_type": "production",
        "categories": ["CODE"]  # Use simple category for testing
    }

    await attack_agent.initialize(context)
    result = await attack_agent.execute()

    assert result.agent_type == AgentType.ATTACK
    assert result.status == AgentStatus.COMPLETED
    assert result.handoff is not None
    assert result.handoff.to_agent == AgentType.EXPLOIT
    assert result.handoff.context["requires_user_approval"] is True


@pytest.mark.asyncio
async def test_calculate_confidence(attack_agent):
    """Test confidence calculation."""
    attack_agent.findings = [
        Finding(
            id="1", title="F1", description="D", severity="high",
            category="PLATFORM", test_id="T1", affected_component="C",
            evidence={},
            exploitability={"confidence": 0.8}
        ),
        Finding(
            id="2", title="F2", description="D", severity="medium",
            category="STORAGE", test_id="T2", affected_component="C",
            evidence={},
            exploitability={"confidence": 0.6}
        )
    ]

    confidence = await attack_agent._calculate_confidence()

    assert confidence == 0.7  # Average of 0.8 and 0.6


@pytest.mark.asyncio
async def test_emit_progress(attack_agent, mock_event_emitter):
    """Test progress emission."""
    await attack_agent._emit_progress("Test progress message")

    mock_event_emitter.emit.assert_called_once_with("agent_progress", {
        "agent_id": str(attack_agent.agent_id),
        "agent_type": "attack",
        "message": "Test progress message"
    })
