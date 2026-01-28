"""Base MCP adapter class for tool integrations."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from enum import Enum


class ToolCapability(str, Enum):
    """Tool capability enumeration."""

    # Static Analysis
    APK_DECOMPILE = "apk_decompile"
    CODE_ANALYSIS = "code_analysis"
    MANIFEST_PARSE = "manifest_parse"
    BINARY_ANALYSIS = "binary_analysis"
    STATIC_SCAN = "static_scan"

    # Dynamic Analysis
    RUNTIME_HOOK = "runtime_hook"
    TRAFFIC_INTERCEPT = "traffic_intercept"
    DEVICE_CONTROL = "device_control"
    PROCESS_MONITOR = "process_monitor"
    DATA_EXTRACTION = "data_extraction"

    # Vulnerability Detection
    PATTERN_MATCH = "pattern_match"
    SECURITY_SCAN = "security_scan"
    DEPENDENCY_CHECK = "dependency_check"


class MCPAdapter(ABC):
    """Base class for all MCP adapters.

    Each adapter wraps an external tool (MCP server or CLI) and provides
    a unified interface for the agent system.
    """

    def __init__(self, name: str, capabilities: List[ToolCapability]):
        """Initialize MCP adapter.

        Args:
            name: Unique name for this adapter.
            capabilities: List of capabilities this tool provides.
        """
        self.name = name
        self.capabilities = capabilities
        self.enabled = True

    @abstractmethod
    async def call(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Call a method on the underlying tool.

        Args:
            method: Method name to call.
            params: Parameters for the method.

        Returns:
            Result dictionary from the tool.

        Raises:
            ToolError: If the tool call fails.
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the tool is available and functioning.

        Returns:
            True if tool is healthy, False otherwise.
        """
        pass

    def supports(self, capability: ToolCapability) -> bool:
        """Check if this adapter supports a capability.

        Args:
            capability: Capability to check.

        Returns:
            True if supported, False otherwise.
        """
        return capability in self.capabilities

    async def initialize(self) -> None:
        """Initialize the adapter (e.g., start subprocess, check connection).

        Override in subclasses if initialization is needed.
        """
        pass

    async def cleanup(self) -> None:
        """Clean up resources (e.g., stop subprocess, close connections).

        Override in subclasses if cleanup is needed.
        """
        pass


class ToolError(Exception):
    """Exception raised when tool execution fails."""

    def __init__(self, tool_name: str, message: str, details: Optional[Dict] = None):
        """Initialize tool error.

        Args:
            tool_name: Name of the tool that failed.
            message: Error message.
            details: Optional additional error details.
        """
        self.tool_name = tool_name
        self.message = message
        self.details = details or {}
        super().__init__(f"[{tool_name}] {message}")
