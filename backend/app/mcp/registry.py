"""MCP adapter registry - initializes and registers all adapters."""

from .router import tool_router
from .adapters.android import AndroidMCPAdapter
from .adapters.mobsf import MobSFAdapter
from .adapters.apktool import APKToolAdapter
from .adapters.ghidra import GhidraMCPAdapter
from .wrappers.frida_wrapper import FridaWrapper
from .wrappers.jadx_wrapper import JADXWrapper
from .wrappers.semgrep_wrapper import SemgrepWrapper
from .wrappers.nuclei_wrapper import NucleiWrapper


async def initialize_mcp_tools() -> None:
    """Initialize and register all MCP adapters and CLI wrappers."""

    # Register MCP adapters (for installed MCP servers)
    tool_router.register(AndroidMCPAdapter())
    tool_router.register(MobSFAdapter())
    tool_router.register(APKToolAdapter())
    tool_router.register(GhidraMCPAdapter())

    # Register CLI wrappers
    tool_router.register(FridaWrapper())
    tool_router.register(JADXWrapper())
    tool_router.register(SemgrepWrapper())
    tool_router.register(NucleiWrapper())

    # Initialize all adapters
    await tool_router.initialize_all()


async def cleanup_mcp_tools() -> None:
    """Clean up all MCP adapters."""
    await tool_router.cleanup_all()


async def health_check_tools() -> dict:
    """Run health check on all tools.

    Returns:
        Dict mapping tool names to health status.
    """
    return await tool_router.health_check_all()
