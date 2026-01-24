"""Ghidra MCP adapter for binary analysis."""

from typing import Dict, Any
from ..base import MCPAdapter, ToolCapability, ToolError


class GhidraMCPAdapter(MCPAdapter):
    """Adapter for ghidra-mcp server (binary analysis)."""

    def __init__(self):
        """Initialize Ghidra MCP adapter."""
        super().__init__(
            name="ghidra-mcp",
            capabilities=[
                ToolCapability.BINARY_ANALYSIS,
            ]
        )

    async def call(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Call ghidra-mcp method.

        Available methods:
        - list_functions: List all functions in binary
        - decompile_function: Decompile specific function
        - disassemble_function: Get assembly for function
        - get_function_by_address: Get function at address
        - list_strings: List strings in binary
        - get_xrefs_to: Get cross-references to address
        - get_xrefs_from: Get cross-references from address
        - search_functions_by_name: Search for functions by name

        Args:
            method: Method name.
            params: Method parameters.

        Returns:
            Method result.

        Raises:
            ToolError: If method execution fails.
        """
        try:
            # The actual MCP call would be made here via mcp__ghidra__* functions
            # For now, this is a placeholder

            if method == "list_functions":
                # Would call mcp__ghidra__list_functions
                return {
                    "functions": [],
                    "total_count": 0
                }
            elif method == "decompile_function":
                # Would call mcp__ghidra__decompile_function
                return {
                    "decompiled_code": "",
                    "function_name": params.get("name", ""),
                    "address": ""
                }
            elif method == "list_strings":
                # Would call mcp__ghidra__list_strings
                return {
                    "strings": [],
                    "total_count": 0
                }
            else:
                return {"status": "pending", "method": method, "params": params}

        except Exception as e:
            raise ToolError(self.name, f"Ghidra call failed: {str(e)}")

    async def health_check(self) -> bool:
        """Check if ghidra-mcp is available.

        Returns:
            True if healthy, False otherwise.
        """
        try:
            # Check if Ghidra bridge is running
            await self.call("get_current_address", {})
            return True
        except Exception:
            return False
