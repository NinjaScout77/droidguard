"""Tool router for capability-based tool selection."""

from typing import Dict, List, Optional, Any
from .base import MCPAdapter, ToolCapability, ToolError


class ToolRouter:
    """Routes tool requests to appropriate MCP adapters based on capabilities."""

    def __init__(self):
        """Initialize tool router."""
        self.adapters: Dict[str, MCPAdapter] = {}
        self.capability_map: Dict[ToolCapability, List[str]] = {}

    def register(self, adapter: MCPAdapter) -> None:
        """Register an MCP adapter.

        Args:
            adapter: MCP adapter to register.
        """
        self.adapters[adapter.name] = adapter

        # Build capability map
        for capability in adapter.capabilities:
            if capability not in self.capability_map:
                self.capability_map[capability] = []
            self.capability_map[capability].append(adapter.name)

    async def call(
        self,
        tool: str,
        method: str,
        params: Dict[str, Any],
        fallback: bool = True
    ) -> Dict[str, Any]:
        """Call a method on a specific tool.

        Args:
            tool: Tool name (adapter name).
            method: Method to call.
            params: Parameters for the method.
            fallback: If True, try alternative tools on failure.

        Returns:
            Result from tool execution.

        Raises:
            ToolError: If tool not found or execution fails.
        """
        if tool not in self.adapters:
            raise ToolError(tool, f"Tool '{tool}' not registered")

        adapter = self.adapters[tool]

        if not adapter.enabled:
            if fallback:
                # Try to find alternative tool
                return await self._call_with_fallback(adapter.capabilities[0], method, params)
            raise ToolError(tool, f"Tool '{tool}' is disabled")

        try:
            result = await adapter.call(method, params)
            return result
        except Exception as e:
            if fallback:
                # Try alternative tool
                return await self._call_with_fallback(adapter.capabilities[0], method, params)
            raise ToolError(tool, f"Tool execution failed: {str(e)}")

    async def call_by_capability(
        self,
        capability: ToolCapability,
        method: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call a method on any tool that supports the capability.

        Args:
            capability: Required capability.
            method: Method to call.
            params: Parameters for the method.

        Returns:
            Result from tool execution.

        Raises:
            ToolError: If no tool supports the capability or execution fails.
        """
        if capability not in self.capability_map:
            raise ToolError(
                "router",
                f"No tool registered for capability: {capability.value}"
            )

        tool_names = self.capability_map[capability]

        # Try tools in order until one succeeds
        last_error = None
        for tool_name in tool_names:
            adapter = self.adapters[tool_name]

            if not adapter.enabled:
                continue

            try:
                result = await adapter.call(method, params)
                return result
            except Exception as e:
                last_error = e
                continue

        # All tools failed
        raise ToolError(
            "router",
            f"All tools for capability {capability.value} failed",
            {"last_error": str(last_error)}
        )

    async def _call_with_fallback(
        self,
        capability: ToolCapability,
        method: str,
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Try to call method with an alternative tool.

        Args:
            capability: Required capability.
            method: Method to call.
            params: Parameters for the method.

        Returns:
            Result from tool execution.
        """
        return await self.call_by_capability(capability, method, params)

    async def health_check_all(self) -> Dict[str, bool]:
        """Check health of all registered tools.

        Returns:
            Dict mapping tool names to health status.
        """
        health_status = {}

        for name, adapter in self.adapters.items():
            try:
                is_healthy = await adapter.health_check()
                health_status[name] = is_healthy
            except Exception:
                health_status[name] = False

        return health_status

    def get_tools_for_capability(self, capability: ToolCapability) -> List[str]:
        """Get all tools that support a capability.

        Args:
            capability: Capability to query.

        Returns:
            List of tool names that support the capability.
        """
        return self.capability_map.get(capability, [])

    def list_capabilities(self) -> Dict[ToolCapability, List[str]]:
        """List all capabilities and their supporting tools.

        Returns:
            Dict mapping capabilities to tool names.
        """
        return self.capability_map.copy()

    async def initialize_all(self) -> None:
        """Initialize all registered adapters."""
        for adapter in self.adapters.values():
            try:
                await adapter.initialize()
            except Exception as e:
                print(f"Warning: Failed to initialize {adapter.name}: {e}")

    async def cleanup_all(self) -> None:
        """Clean up all registered adapters."""
        for adapter in self.adapters.values():
            try:
                await adapter.cleanup()
            except Exception as e:
                print(f"Warning: Failed to cleanup {adapter.name}: {e}")


# Global tool router instance
tool_router = ToolRouter()
