"""Tests for Recon Agent."""

import pytest
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from app.agents.base import AgentType, AgentConfig, AgentStatus
from app.agents.recon import ReconAgent, AttackSurfaceDocument
from app.llm.client import LLMClient
from app.memory.manager import MemoryManager
from app.core.events import EventEmitter


@pytest.fixture
def mock_llm_client():
    """Mock LLM client."""
    llm = MagicMock(spec=LLMClient)
    llm.generate = AsyncMock(return_value={
        "exported_components": [],
        "permissions": {"all": [], "dangerous": []},
        "misconfigurations": [],
        "deep_links": [],
        "technologies": [],
        "endpoints": [],
        "high_value_targets": [],
        "attack_vectors": [],
        "suggested_test_order": [],
        "skip_tests": []
    })
    return llm


@pytest.fixture
def mock_memory_manager():
    """Mock memory manager."""
    memory = MagicMock(spec=MemoryManager)
    memory.get_prompt = AsyncMock(return_value="Mock prompt: {manifest_xml}")
    memory.store_findings = AsyncMock()
    memory.get_findings = AsyncMock(return_value=[])
    memory.compress = AsyncMock(return_value="{compressed}")
    return memory


@pytest.fixture
def mock_tool_router():
    """Mock tool router."""
    router = MagicMock()
    router.call = AsyncMock(return_value={
        "output_dir": "/tmp/test",
        "content": "<manifest></manifest>",
        "hash": "abc123",
        "package_name": "com.example.test",
        "version_name": "1.0",
        "version_code": 1,
        "min_sdk": 21,
        "target_sdk": 33,
        "files": [],
        "methods": []
    })
    return router


@pytest.fixture
def mock_event_emitter():
    """Mock event emitter."""
    emitter = MagicMock(spec=EventEmitter)
    emitter.emit = AsyncMock()
    return emitter


@pytest.fixture
def recon_agent(
    mock_llm_client,
    mock_memory_manager,
    mock_tool_router,
    mock_event_emitter
):
    """Create recon agent for testing."""
    scan_id = uuid4()
    config = AgentConfig(autonomy_level=2)

    agent = ReconAgent(
        scan_id=scan_id,
        config=config,
        llm_client=mock_llm_client,
        memory_manager=mock_memory_manager,
        tool_router=mock_tool_router,
        event_emitter=mock_event_emitter
    )
    return agent


@pytest.mark.asyncio
async def test_recon_agent_initialization(recon_agent):
    """Test recon agent initialization."""
    context = {
        "apk_path": "/path/to/app.apk",
        "build_type": "production",
        "categories": ["STORAGE", "NETWORK"],
        "api_testing_enabled": True,
        "binary_analysis_enabled": False
    }

    await recon_agent.initialize(context)

    assert recon_agent.status == AgentStatus.IDLE
    assert recon_agent.apk_path == "/path/to/app.apk"
    assert recon_agent.build_type == "production"
    assert recon_agent.categories == ["STORAGE", "NETWORK"]
    assert recon_agent.api_testing is True
    assert recon_agent.binary_analysis is False


@pytest.mark.asyncio
async def test_recon_agent_execution(recon_agent):
    """Test recon agent execution flow."""
    context = {
        "apk_path": "/path/to/app.apk",
        "build_type": "production",
        "categories": ["STORAGE"],
        "api_testing_enabled": False,
        "binary_analysis_enabled": False
    }

    await recon_agent.initialize(context)
    result = await recon_agent.execute()

    assert result.agent_type == AgentType.RECON
    assert result.status == AgentStatus.COMPLETED
    assert result.handoff is not None
    assert result.handoff.to_agent == AgentType.ATTACK
    assert "attack_surface" in result.handoff.context


@pytest.mark.asyncio
async def test_extract_apk(recon_agent, mock_tool_router):
    """Test APK extraction."""
    recon_agent.apk_path = "/path/to/app.apk"
    recon_agent.scan_id = uuid4()

    mock_tool_router.call.return_value = {"output_dir": "/tmp/extracted"}

    extracted = await recon_agent._extract_apk()

    assert extracted == "/tmp/extracted"
    mock_tool_router.call.assert_called_once()


@pytest.mark.asyncio
async def test_analyze_manifest(recon_agent, mock_tool_router, mock_llm_client, mock_memory_manager):
    """Test manifest analysis."""
    mock_tool_router.call.return_value = {"content": "<manifest></manifest>"}
    mock_memory_manager.get_prompt.return_value = "Analyze: {manifest_xml}"
    mock_llm_client.generate.return_value = {
        "exported_components": [
            {
                "type": "activity",
                "name": "com.example.MainActivity",
                "exported": True,
                "risk_level": "medium"
            }
        ],
        "permissions": {"all": ["INTERNET"], "dangerous": []}
    }

    result = await recon_agent._analyze_manifest("/tmp/extracted")

    assert "exported_components" in result
    assert len(result["exported_components"]) == 1


@pytest.mark.asyncio
async def test_build_attack_surface(recon_agent):
    """Test attack surface document building."""
    manifest_analysis = {
        "exported_components": [
            {
                "type": "activity",
                "name": "com.example.MainActivity",
                "intent_filters": [],
                "permissions": [],
                "risk_level": "medium",
                "attack_vectors": []
            }
        ],
        "permissions": {"all": ["INTERNET"], "dangerous": []},
        "deep_links": []
    }

    static_analysis = {
        "package_name": "com.example.test",
        "version_name": "1.0",
        "version_code": 1,
        "min_sdk": 21,
        "target_sdk": 33,
        "secrets": []
    }

    attack_surface = await recon_agent._build_attack_surface(
        manifest_analysis,
        static_analysis,
        {"classes": [], "pattern_matches": {}},
        [],
        [],
        {"native_libraries": [], "native_symbols": []}
    )

    assert isinstance(attack_surface, AttackSurfaceDocument)
    assert attack_surface.package_name == "com.example.test"
    assert len(attack_surface.exported_components) == 1


@pytest.mark.asyncio
async def test_calculate_confidence(recon_agent):
    """Test confidence calculation."""
    recon_agent.attack_surface = AttackSurfaceDocument(
        package_name="test",
        version_name="1.0",
        version_code=1,
        min_sdk=21,
        target_sdk=33,
        exported_components=[MagicMock()],
        permissions=[],
        dangerous_permissions=[],
        deep_links=[],
        technologies=[MagicMock()],
        hardcoded_secrets=[],
        api_endpoints=[MagicMock()],
        native_libraries=[],
        native_symbols=[],
        high_value_targets=[MagicMock()],
        attack_vectors=[],
        suggested_tests=[],
        skip_tests=[]
    )

    confidence = await recon_agent._calculate_confidence()

    assert confidence == 0.8  # 4 out of 5 criteria met


@pytest.mark.asyncio
async def test_emit_progress(recon_agent, mock_event_emitter):
    """Test progress emission."""
    await recon_agent._emit_progress("Test message")

    mock_event_emitter.emit.assert_called_once_with("agent_progress", {
        "agent_id": str(recon_agent.agent_id),
        "agent_type": "recon",
        "message": "Test message"
    })
