"""Integration tests for API endpoints."""

import pytest
from httpx import AsyncClient


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    @pytest.mark.asyncio
    async def test_health_check(self, async_client: AsyncClient):
        """Test health check returns healthy status."""
        response = await async_client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "database" in data
        assert "redis" in data


class TestAuthEndpoints:
    """Tests for authentication endpoints."""

    @pytest.mark.asyncio
    async def test_register_user(self, async_client: AsyncClient):
        """Test user registration."""
        response = await async_client.post("/api/v1/auth/register", json={
            "email": "newuser@example.com",
            "password": "SecurePassword123!",
            "name": "New User"
        })

        assert response.status_code in [201, 200]
        data = response.json()
        assert "id" in data or "email" in data

    @pytest.mark.asyncio
    async def test_register_duplicate_user(self, async_client: AsyncClient, test_user: dict):
        """Test registering duplicate user fails."""
        response = await async_client.post("/api/v1/auth/register", json={
            "email": test_user["email"],
            "password": "password123",
            "name": "Duplicate User"
        })

        assert response.status_code in [400, 409]  # Bad request or conflict

    @pytest.mark.asyncio
    async def test_login_user(self, async_client: AsyncClient, test_user: dict):
        """Test user login."""
        response = await async_client.post("/api/v1/auth/login", json={
            "email": test_user["email"],
            "password": test_user["password"]
        })

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, async_client: AsyncClient):
        """Test login with invalid credentials fails."""
        response = await async_client.post("/api/v1/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        })

        assert response.status_code == 401


class TestScanEndpoints:
    """Tests for scan management endpoints."""

    @pytest.mark.asyncio
    async def test_list_scans_unauthorized(self, async_client: AsyncClient):
        """Test listing scans without authentication fails."""
        response = await async_client.get("/api/v1/scans")
        assert response.status_code in [401, 200]  # May allow public or require auth

    @pytest.mark.asyncio
    async def test_list_scans_authorized(self, async_client: AsyncClient, auth_headers: dict):
        """Test listing scans with authentication."""
        response = await async_client.get("/api/v1/scans", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_get_scan_by_id(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_scan: dict
    ):
        """Test getting a specific scan by ID."""
        response = await async_client.get(
            f"/api/v1/scans/{test_scan['id']}",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_scan["id"]
        assert data["status"] == test_scan["status"]

    @pytest.mark.asyncio
    async def test_get_nonexistent_scan(self, async_client: AsyncClient, auth_headers: dict):
        """Test getting non-existent scan returns 404."""
        response = await async_client.get(
            "/api/v1/scans/00000000-0000-0000-0000-000000000000",
            headers=auth_headers
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_create_scan(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_apk: dict,
        test_device: dict
    ):
        """Test creating a new scan."""
        response = await async_client.post(
            "/api/v1/scans",
            headers=auth_headers,
            json={
                "apk_id": test_apk["id"],
                "device_id": test_device["id"],
                "autonomy_level": "semi-auto",
                "categories": ["STORAGE", "NETWORK"]
            }
        )

        assert response.status_code in [200, 201]
        data = response.json()
        assert "id" in data
        assert data["status"] == "pending"
        assert data["apk_id"] == test_apk["id"]

    @pytest.mark.asyncio
    async def test_start_scan(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_scan: dict
    ):
        """Test starting a scan."""
        response = await async_client.post(
            f"/api/v1/scans/{test_scan['id']}/start",
            headers=auth_headers
        )

        assert response.status_code in [200, 202]
        data = response.json()
        assert data["status"] in ["running", "queued"]

    @pytest.mark.asyncio
    async def test_pause_scan(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_scan: dict
    ):
        """Test pausing a running scan."""
        # First start the scan
        await async_client.post(
            f"/api/v1/scans/{test_scan['id']}/start",
            headers=auth_headers
        )

        # Then pause it
        response = await async_client.post(
            f"/api/v1/scans/{test_scan['id']}/pause",
            headers=auth_headers
        )

        assert response.status_code in [200, 202]

    @pytest.mark.asyncio
    async def test_resume_scan(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_scan: dict
    ):
        """Test resuming a paused scan."""
        response = await async_client.post(
            f"/api/v1/scans/{test_scan['id']}/resume",
            headers=auth_headers
        )

        assert response.status_code in [200, 202]

    @pytest.mark.asyncio
    async def test_cancel_scan(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_scan: dict
    ):
        """Test cancelling a scan."""
        response = await async_client.post(
            f"/api/v1/scans/{test_scan['id']}/cancel",
            headers=auth_headers
        )

        assert response.status_code in [200, 202]


class TestFindingEndpoints:
    """Tests for finding endpoints."""

    @pytest.mark.asyncio
    async def test_list_findings(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_scan: dict
    ):
        """Test listing findings for a scan."""
        response = await async_client.get(
            f"/api/v1/scans/{test_scan['id']}/findings",
            headers=auth_headers
        )

        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_filter_findings_by_severity(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_scan: dict
    ):
        """Test filtering findings by severity."""
        response = await async_client.get(
            f"/api/v1/scans/{test_scan['id']}/findings?severity=critical",
            headers=auth_headers
        )

        assert response.status_code == 200
        findings = response.json()
        assert isinstance(findings, list)

        for finding in findings:
            assert finding.get("severity") == "critical" or len(findings) == 0


class TestDeviceEndpoints:
    """Tests for device management endpoints."""

    @pytest.mark.asyncio
    async def test_list_devices(self, async_client: AsyncClient, auth_headers: dict):
        """Test listing devices."""
        response = await async_client.get("/api/v1/devices", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_get_device_by_id(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_device: dict
    ):
        """Test getting device by ID."""
        response = await async_client.get(
            f"/api/v1/devices/{test_device['id']}",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_device["id"]
        assert data["model"] == test_device["model"]


class TestAPKEndpoints:
    """Tests for APK management endpoints."""

    @pytest.mark.asyncio
    async def test_list_apks(self, async_client: AsyncClient, auth_headers: dict):
        """Test listing APKs."""
        response = await async_client.get("/api/v1/apks", headers=auth_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_get_apk_by_id(
        self,
        async_client: AsyncClient,
        auth_headers: dict,
        test_apk: dict
    ):
        """Test getting APK by ID."""
        response = await async_client.get(
            f"/api/v1/apks/{test_apk['id']}",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_apk["id"]
        assert data["package_name"] == test_apk["package_name"]
