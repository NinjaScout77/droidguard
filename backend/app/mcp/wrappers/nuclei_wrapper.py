"""Nuclei CLI wrapper for vulnerability scanning."""

import asyncio
import json
from typing import Dict, Any, List, Optional

from ..base import MCPAdapter, ToolCapability
from ...core.config import settings


class NucleiWrapper(MCPAdapter):
    """Wrapper for Nuclei command-line tool."""

    def __init__(self):
        """Initialize Nuclei wrapper."""
        super().__init__("nuclei", [
            ToolCapability.SECURITY_SCAN,
            ToolCapability.PATTERN_MATCH
        ])
        self.nuclei_path = settings.NUCLEI_PATH

    async def health_check(self) -> bool:
        """Check if Nuclei is available.

        Returns:
            True if Nuclei is installed and accessible
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self.nuclei_path,
                "-version",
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
        """Execute Nuclei operation.

        Args:
            method: Method name (scan, update_templates, etc.)
            params: Method parameters

        Returns:
            Operation result

        Raises:
            Exception: If operation fails
        """
        if method == "scan":
            return await self._scan(
                targets=params.get("targets"),
                templates=params.get("templates"),
                severity=params.get("severity")
            )
        elif method == "update_templates":
            return await self._update_templates()
        else:
            raise ValueError(f"Unknown method: {method}")

    async def _scan(
        self,
        targets: List[str],
        templates: Optional[List[str]] = None,
        severity: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Run Nuclei scan on targets.

        Args:
            targets: List of URLs/IPs to scan
            templates: Specific templates to use
            severity: Filter by severity (critical, high, medium, low, info)

        Returns:
            Scan results
        """
        cmd = [
            self.nuclei_path,
            "-json",
            "-silent"
        ]

        # Add targets
        for target in targets:
            cmd.extend(["-u", target])

        # Add templates if specified
        if templates:
            for template in templates:
                cmd.extend(["-t", template])

        # Add severity filter if specified
        if severity:
            cmd.extend(["-severity", ",".join(severity)])

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=300.0  # 5 minutes
            )

            # Parse JSON output (one JSON per line)
            results = []
            for line in stdout.decode('utf-8', errors='ignore').split('\n'):
                if line.strip():
                    try:
                        results.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue

            return {
                "success": True,
                "results": results,
                "count": len(results),
                "stderr": stderr.decode('utf-8', errors='ignore') if stderr else None
            }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "success": False,
                "error": "Scan timed out after 5 minutes"
            }

    async def _update_templates(self) -> Dict[str, Any]:
        """Update Nuclei templates.

        Returns:
            Update result
        """
        cmd = [
            self.nuclei_path,
            "-update-templates"
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=120.0
            )

            return {
                "success": process.returncode == 0,
                "stdout": stdout.decode('utf-8', errors='ignore'),
                "stderr": stderr.decode('utf-8', errors='ignore')
            }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "success": False,
                "error": "Template update timed out after 2 minutes"
            }


class NucleiTemplate:
    """Helper class for Android-specific Nuclei templates."""

    @staticmethod
    def android_webview_template() -> str:
        """Template for WebView vulnerabilities.

        Returns:
            Nuclei template YAML
        """
        return """id: android-webview-xss
info:
  name: Android WebView XSS
  author: droidguard
  severity: high
  description: Detects potential XSS in Android WebView

http:
  - method: GET
    path:
      - "{{BaseURL}}"
    matchers:
      - type: word
        words:
          - "WebView"
          - "loadUrl"
        condition: and
"""

    @staticmethod
    def android_api_exposure_template() -> str:
        """Template for exposed API endpoints.

        Returns:
            Nuclei template YAML
        """
        return """id: android-api-exposure
info:
  name: Android API Endpoint Exposure
  author: droidguard
  severity: medium
  description: Detects exposed Android API endpoints

http:
  - method: GET
    path:
      - "{{BaseURL}}/api/v1/users"
      - "{{BaseURL}}/api/users"
    matchers:
      - type: status
        status:
          - 200
"""
