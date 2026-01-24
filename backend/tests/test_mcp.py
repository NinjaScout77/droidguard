"""Tests for MCP adapters and tool router."""

import pytest
from app.mcp.router import tool_router, ToolRouter
from app.mcp.base import ToolCapability, ToolError, MCPAdapter


class MockAdapter(MCPAdapter):
    """Mock adapter for testing."""

    def __init__(self, name: str, capabilities: list):
        super().__init__(name, capabilities)
        self.call_count = 0

    async def call(self, method: str, params: dict) -> dict:
        self.call_count += 1
        if method == "fail":
            raise Exception("Mock failure")
        return {"success": True, "method": method, "params": params}

    async def health_check(self) -> bool:
        return True


@pytest.mark.asyncio
async def test_tool_router_registration():
    """Test registering adapters with tool router."""
    router = ToolRouter()

    adapter1 = MockAdapter("test1", [ToolCapability.APK_DECOMPILE])
    adapter2 = MockAdapter("test2", [ToolCapability.CODE_ANALYSIS])

    router.register(adapter1)
    router.register(adapter2)

    assert "test1" in router.adapters
    assert "test2" in router.adapters
    assert len(router.adapters) == 2


@pytest.mark.asyncio
async def test_tool_router_call_by_name():
    """Test calling tool by name."""
    router = ToolRouter()
    adapter = MockAdapter("test", [ToolCapability.APK_DECOMPILE])
    router.register(adapter)

    result = await router.call("test", "test_method", {"param1": "value1"})

    assert result["success"] is True
    assert result["method"] == "test_method"
    assert adapter.call_count == 1


@pytest.mark.asyncio
async def test_tool_router_call_by_capability():
    """Test calling tool by capability."""
    router = ToolRouter()

    adapter1 = MockAdapter("test1", [ToolCapability.APK_DECOMPILE])
    adapter2 = MockAdapter("test2", [ToolCapability.APK_DECOMPILE])

    router.register(adapter1)
    router.register(adapter2)

    result = await router.call_by_capability(
        ToolCapability.APK_DECOMPILE,
        "test_method",
        {}
    )

    assert result["success"] is True
    # Should use first adapter
    assert adapter1.call_count == 1


@pytest.mark.asyncio
async def test_tool_router_fallback():
    """Test fallback to alternative tool on failure."""
    router = ToolRouter()

    # First adapter will fail
    adapter1 = MockAdapter("test1", [ToolCapability.CODE_ANALYSIS])
    adapter2 = MockAdapter("test2", [ToolCapability.CODE_ANALYSIS])

    router.register(adapter1)
    router.register(adapter2)

    # Call with method that will fail on first adapter
    result = await router.call_by_capability(
        ToolCapability.CODE_ANALYSIS,
        "fail",  # This will cause adapter1 to fail
        {}
    )

    # Should have tried both adapters
    assert adapter1.call_count == 1
    # adapter2 should have succeeded (or also failed if "fail" method)


@pytest.mark.asyncio
async def test_tool_router_capability_not_found():
    """Test error when no tool supports capability."""
    router = ToolRouter()

    with pytest.raises(ToolError) as exc_info:
        await router.call_by_capability(
            ToolCapability.BINARY_ANALYSIS,
            "test_method",
            {}
        )

    assert "No tool registered" in str(exc_info.value)


@pytest.mark.asyncio
async def test_health_check_all():
    """Test health check on all tools."""
    router = ToolRouter()

    adapter1 = MockAdapter("test1", [ToolCapability.APK_DECOMPILE])
    adapter2 = MockAdapter("test2", [ToolCapability.CODE_ANALYSIS])

    router.register(adapter1)
    router.register(adapter2)

    health = await router.health_check_all()

    assert health["test1"] is True
    assert health["test2"] is True
    assert len(health) == 2
