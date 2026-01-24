"""HTTP client for DroidGuard API."""

from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel

from .config import CLIConfig


class APIClient:
    """HTTP client for interacting with DroidGuard backend API."""

    def __init__(self, config: CLIConfig):
        """Initialize API client.

        Args:
            config: CLI configuration.
        """
        self.config = config
        self.client = httpx.Client(
            base_url=config.api_url,
            timeout=config.timeout,
            headers={"Content-Type": "application/json"},
        )

    def __enter__(self) -> "APIClient":
        """Context manager entry."""
        return self

    def __exit__(self, *args: Any) -> None:
        """Context manager exit."""
        self.client.close()

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()

    # Scans
    def list_scans(self) -> List[Dict[str, Any]]:
        """Get all scans.

        Returns:
            List of scan dictionaries.
        """
        response = self.client.get("/api/scans")
        response.raise_for_status()
        return response.json()

    def get_scan(self, scan_id: str) -> Dict[str, Any]:
        """Get scan by ID.

        Args:
            scan_id: Scan ID.

        Returns:
            Scan dictionary.
        """
        response = self.client.get(f"/api/scans/{scan_id}")
        response.raise_for_status()
        return response.json()

    def create_scan(
        self,
        apk_id: str,
        device_id: str,
        autonomy_level: str = "semi-auto",
        categories: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create a new scan.

        Args:
            apk_id: APK ID to scan.
            device_id: Device ID to use.
            autonomy_level: Autonomy level (manual, semi-auto, full-auto).
            categories: Optional list of vulnerability categories to test.

        Returns:
            Created scan dictionary.
        """
        data = {
            "apk_id": apk_id,
            "device_id": device_id,
            "autonomy_level": autonomy_level,
            "categories": categories or [],
        }
        response = self.client.post("/api/scans", json=data)
        response.raise_for_status()
        return response.json()

    def start_scan(self, scan_id: str) -> Dict[str, Any]:
        """Start a scan.

        Args:
            scan_id: Scan ID.

        Returns:
            Updated scan dictionary.
        """
        response = self.client.post(f"/api/scans/{scan_id}/start")
        response.raise_for_status()
        return response.json()

    def pause_scan(self, scan_id: str) -> Dict[str, Any]:
        """Pause a running scan.

        Args:
            scan_id: Scan ID.

        Returns:
            Updated scan dictionary.
        """
        response = self.client.post(f"/api/scans/{scan_id}/pause")
        response.raise_for_status()
        return response.json()

    def resume_scan(self, scan_id: str) -> Dict[str, Any]:
        """Resume a paused scan.

        Args:
            scan_id: Scan ID.

        Returns:
            Updated scan dictionary.
        """
        response = self.client.post(f"/api/scans/{scan_id}/resume")
        response.raise_for_status()
        return response.json()

    def cancel_scan(self, scan_id: str) -> Dict[str, Any]:
        """Cancel a scan.

        Args:
            scan_id: Scan ID.

        Returns:
            Updated scan dictionary.
        """
        response = self.client.post(f"/api/scans/{scan_id}/cancel")
        response.raise_for_status()
        return response.json()

    # Findings
    def list_findings(
        self,
        scan_id: str,
        severity: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get findings for a scan.

        Args:
            scan_id: Scan ID.
            severity: Optional severity filter.
            category: Optional category filter.

        Returns:
            List of finding dictionaries.
        """
        params = {}
        if severity:
            params["severity"] = severity
        if category:
            params["category"] = category

        response = self.client.get(f"/api/scans/{scan_id}/findings", params=params)
        response.raise_for_status()
        return response.json()

    def get_finding(self, scan_id: str, finding_id: str) -> Dict[str, Any]:
        """Get finding by ID.

        Args:
            scan_id: Scan ID.
            finding_id: Finding ID.

        Returns:
            Finding dictionary.
        """
        response = self.client.get(f"/api/scans/{scan_id}/findings/{finding_id}")
        response.raise_for_status()
        return response.json()

    # Decisions
    def submit_decisions(
        self, scan_id: str, decisions: List[Dict[str, str]]
    ) -> None:
        """Submit exploit decisions.

        Args:
            scan_id: Scan ID.
            decisions: List of decisions (finding_id, decision).
        """
        data = {"decisions": decisions}
        response = self.client.post(f"/api/scans/{scan_id}/decisions", json=data)
        response.raise_for_status()

    # Reports
    def download_report(
        self, scan_id: str, report_format: str = "markdown"
    ) -> bytes:
        """Download scan report.

        Args:
            scan_id: Scan ID.
            report_format: Report format (markdown, html, pdf, json).

        Returns:
            Report file content as bytes.
        """
        response = self.client.get(
            f"/api/scans/{scan_id}/report",
            params={"format": report_format},
        )
        response.raise_for_status()
        return response.content

    # Devices
    def list_devices(self) -> List[Dict[str, Any]]:
        """Get all devices.

        Returns:
            List of device dictionaries.
        """
        response = self.client.get("/api/devices")
        response.raise_for_status()
        return response.json()

    def get_device(self, device_id: str) -> Dict[str, Any]:
        """Get device by ID.

        Args:
            device_id: Device ID.

        Returns:
            Device dictionary.
        """
        response = self.client.get(f"/api/devices/{device_id}")
        response.raise_for_status()
        return response.json()

    # APKs
    def list_apks(self) -> List[Dict[str, Any]]:
        """Get all APKs.

        Returns:
            List of APK dictionaries.
        """
        response = self.client.get("/api/apks")
        response.raise_for_status()
        return response.json()

    def upload_apk(self, file_path: str) -> Dict[str, Any]:
        """Upload an APK file.

        Args:
            file_path: Path to APK file.

        Returns:
            Created APK dictionary.
        """
        with open(file_path, "rb") as f:
            files = {"file": f}
            response = self.client.post("/api/apks/upload", files=files)
            response.raise_for_status()
            return response.json()
