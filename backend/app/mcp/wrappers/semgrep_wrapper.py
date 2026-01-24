"""Semgrep CLI wrapper for static code analysis."""

import asyncio
import json
from typing import Dict, Any, List, Optional

from ..base import MCPAdapter, ToolCapability
from ...core.config import settings


class SemgrepWrapper(MCPAdapter):
    """Wrapper for Semgrep command-line tool."""

    def __init__(self):
        """Initialize Semgrep wrapper."""
        super().__init__("semgrep", [
            ToolCapability.CODE_ANALYSIS,
            ToolCapability.PATTERN_MATCH,
            ToolCapability.SECURITY_SCAN
        ])
        self.semgrep_path = settings.SEMGREP_PATH

    async def health_check(self) -> bool:
        """Check if Semgrep is available.

        Returns:
            True if Semgrep is installed and accessible
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self.semgrep_path,
                "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=5.0
            )
            return process.returncode == 0
        except Exception:
            return False

    async def call(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Semgrep operation.

        Args:
            method: Method name (scan, search, etc.)
            params: Method parameters

        Returns:
            Operation result

        Raises:
            Exception: If operation fails
        """
        if method == "scan":
            return await self._scan(
                path=params.get("path"),
                config=params.get("config", "auto"),
                rules=params.get("rules")
            )
        elif method == "search":
            return await self._search(
                pattern=params.get("pattern"),
                path=params.get("path", "."),
                lang=params.get("lang", "java")
            )
        else:
            raise ValueError(f"Unknown method: {method}")

    async def _scan(
        self,
        path: str,
        config: str = "auto",
        rules: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Run Semgrep scan on path.

        Args:
            path: Path to scan (file or directory)
            config: Semgrep config (auto, p/ci, p/security-audit, etc.)
            rules: List of custom rule IDs

        Returns:
            Scan results
        """
        cmd = [
            self.semgrep_path,
            "scan",
            "--json",
            "--config", config,
            path
        ]

        if rules:
            for rule in rules:
                cmd.extend(["--config", rule])

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=120.0  # 2 minutes
            )

            # Parse JSON output
            try:
                results = json.loads(stdout.decode('utf-8'))
                return {
                    "success": True,
                    "results": results.get("results", []),
                    "errors": results.get("errors", []),
                    "count": len(results.get("results", []))
                }
            except json.JSONDecodeError:
                return {
                    "success": False,
                    "error": "Failed to parse Semgrep output",
                    "stdout": stdout.decode('utf-8', errors='ignore'),
                    "stderr": stderr.decode('utf-8', errors='ignore')
                }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "success": False,
                "error": "Scan timed out after 2 minutes"
            }

    async def _search(
        self,
        pattern: str,
        path: str = ".",
        lang: str = "java"
    ) -> Dict[str, Any]:
        """Search for pattern using Semgrep.

        Args:
            pattern: Pattern to search for (Semgrep pattern syntax)
            path: Path to search in
            lang: Language (java, kotlin, xml, etc.)

        Returns:
            Search results
        """
        cmd = [
            self.semgrep_path,
            "scan",
            "--json",
            "--lang", lang,
            "-e", pattern,
            path
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=60.0
            )

            # Parse JSON output
            try:
                results = json.loads(stdout.decode('utf-8'))
                matches = results.get("results", [])

                return {
                    "success": True,
                    "matches": matches,
                    "count": len(matches),
                    "pattern": pattern
                }
            except json.JSONDecodeError:
                return {
                    "success": False,
                    "error": "Failed to parse search results",
                    "stdout": stdout.decode('utf-8', errors='ignore')
                }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "success": False,
                "error": "Search timed out after 60 seconds"
            }


class SemgrepRule:
    """Helper class for creating custom Semgrep rules."""

    @staticmethod
    def create_android_security_rule(
        rule_id: str,
        pattern: str,
        message: str,
        severity: str = "WARNING"
    ) -> Dict[str, Any]:
        """Create custom Android security rule.

        Args:
            rule_id: Unique rule ID
            pattern: Semgrep pattern
            message: Finding message
            severity: ERROR, WARNING, or INFO

        Returns:
            Semgrep rule definition
        """
        return {
            "id": rule_id,
            "pattern": pattern,
            "message": message,
            "severity": severity,
            "languages": ["java", "kotlin"],
            "metadata": {
                "category": "security",
                "technology": ["android"]
            }
        }
