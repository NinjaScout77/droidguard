"""MobSF MCP adapter for static analysis."""

from typing import Dict, Any
import httpx

from ..base import MCPAdapter, ToolCapability, ToolError
from ...core.config import settings


class MobSFAdapter(MCPAdapter):
    """Adapter for MobSF static analysis."""

    def __init__(self):
        """Initialize MobSF adapter."""
        super().__init__(
            name="mobsf",
            capabilities=[
                ToolCapability.STATIC_SCAN,
                ToolCapability.CODE_ANALYSIS,
                ToolCapability.MANIFEST_PARSE,
            ]
        )
        self.base_url = settings.MOBSF_URL
        self.api_key = settings.MOBSF_API_KEY

    async def call(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Call MobSF API method.

        Available methods:
        - upload: Upload APK for analysis
        - scan: Run static analysis
        - report_json: Get JSON report
        - report_pdf: Get PDF report
        - view_source: View source code
        - delete_scan: Delete scan

        Args:
            method: Method name.
            params: Method parameters.

        Returns:
            Method result.

        Raises:
            ToolError: If method execution fails.
        """
        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                headers = {"Authorization": self.api_key} if self.api_key else {}

                if method == "upload":
                    # Upload APK
                    files = {"file": open(params["file_path"], "rb")}
                    response = await client.post(
                        f"{self.base_url}/api/v1/upload",
                        files=files,
                        headers=headers
                    )
                    return response.json()

                elif method == "scan":
                    # Run scan
                    data = {
                        "hash": params["hash"],
                        "scan_type": params.get("scan_type", "apk"),
                        "file_name": params.get("file_name", "")
                    }
                    response = await client.post(
                        f"{self.base_url}/api/v1/scan",
                        data=data,
                        headers=headers
                    )
                    return response.json()

                elif method == "report_json":
                    # Get JSON report
                    response = await client.post(
                        f"{self.base_url}/api/v1/report_json",
                        data={"hash": params["hash"]},
                        headers=headers
                    )
                    return response.json()

                elif method == "delete_scan":
                    # Delete scan
                    response = await client.post(
                        f"{self.base_url}/api/v1/delete_scan",
                        data={"hash": params["hash"]},
                        headers=headers
                    )
                    return response.json()

                else:
                    raise ToolError(self.name, f"Unknown method: {method}")

        except httpx.HTTPError as e:
            raise ToolError(self.name, f"MobSF HTTP error: {str(e)}")
        except Exception as e:
            raise ToolError(self.name, f"MobSF call failed: {str(e)}")

    async def health_check(self) -> bool:
        """Check if MobSF is available.

        Returns:
            True if healthy, False otherwise.
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/api/v1/scans")
                return response.status_code in [200, 401]  # 401 means needs API key but is running
        except Exception:
            return False
