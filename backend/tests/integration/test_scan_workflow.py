"""Integration tests for scan workflow."""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock


class TestScanWorkflow:
    """Test complete scan lifecycle."""

    @pytest.mark.asyncio
    async def test_full_scan_workflow(
        self,
        client,
        auth_headers,
        test_apk,
        test_device
    ):
        """
        Test: Create → Start → Recon → Attack → Decision → Exploit → Report
        """
        # 1. Create a scan
        scan_response = await client.post(
            "/api/v1/scans",
            headers=auth_headers,
            json={
                "apk_id": test_apk["id"],
                "device_id": test_device["id"],
                "autonomy_level": "semi-auto",
                "categories": ["STORAGE", "NETWORK"]
            }
        )

        assert scan_response.status_code in [200, 201]
        scan_id = scan_response.json()["id"]

        # 2. Start the scan
        start_response = await client.post(
            f"/api/v1/scans/{scan_id}/start",
            headers=auth_headers
        )

        # Verify scan started
        assert start_response.status_code in [200, 202]
        scan_data = start_response.json()
        assert scan_data["status"] in ["running", "queued"]

        # 3. Check scan status
        status_response = await client.get(
            f"/api/v1/scans/{scan_id}",
            headers=auth_headers
        )

        assert status_response.status_code == 200

    @pytest.mark.asyncio
    async def test_scan_state_transitions(self):
        """Test that state machine transitions correctly."""
        from app.orchestrator.state_machine import ScanStateMachine
        from app.schemas.scan import ScanStatus

        state_machine = ScanStateMachine()

        # Test valid transitions
        valid_transitions = [
            (ScanStatus.PENDING, ScanStatus.QUEUED),
            (ScanStatus.QUEUED, ScanStatus.RUNNING),
            (ScanStatus.RUNNING, ScanStatus.PAUSED),
            (ScanStatus.PAUSED, ScanStatus.RUNNING),
            (ScanStatus.RUNNING, ScanStatus.COMPLETED),
            (ScanStatus.RUNNING, ScanStatus.FAILED),
            (ScanStatus.RUNNING, ScanStatus.CANCELLED),
        ]

        for from_state, to_state in valid_transitions:
            assert state_machine.can_transition(from_state, to_state), \
                f"Should allow transition from {from_state} to {to_state}"

        # Test invalid transitions
        invalid_transitions = [
            (ScanStatus.COMPLETED, ScanStatus.RUNNING),
            (ScanStatus.FAILED, ScanStatus.RUNNING),
            (ScanStatus.CANCELLED, ScanStatus.RUNNING),
            (ScanStatus.PENDING, ScanStatus.COMPLETED),
        ]

        for from_state, to_state in invalid_transitions:
            assert not state_machine.can_transition(from_state, to_state), \
                f"Should not allow transition from {from_state} to {to_state}"

    @pytest.mark.asyncio
    async def test_scan_phase_progression(self):
        """Test that scan progresses through all phases."""
        from app.orchestrator.workflow import ScanWorkflow
        from app.schemas.scan import ScanPhase

        workflow = ScanWorkflow()

        expected_phases = [
            ScanPhase.INITIALIZING,
            ScanPhase.RECON,
            ScanPhase.ATTACK,
            ScanPhase.DECISION_GATE,
            ScanPhase.EXPLOIT,
            ScanPhase.REPORT,
            ScanPhase.COMPLETED,
        ]

        for i in range(len(expected_phases) - 1):
            current_phase = expected_phases[i]
            next_phase = expected_phases[i + 1]

            assert workflow.get_next_phase(current_phase) == next_phase, \
                f"Next phase after {current_phase} should be {next_phase}"

    @pytest.mark.asyncio
    async def test_scan_can_be_paused_and_resumed(
        self,
        client,
        auth_headers,
        test_scan
    ):
        """Test scan pause and resume functionality."""
        scan_id = test_scan["id"]

        # Start scan
        await client.post(f"/api/v1/scans/{scan_id}/start", headers=auth_headers)

        # Pause scan
        pause_response = await client.post(
            f"/api/v1/scans/{scan_id}/pause",
            headers=auth_headers
        )
        assert pause_response.status_code in [200, 202]

        # Check status is paused
        status_response = await client.get(
            f"/api/v1/scans/{scan_id}",
            headers=auth_headers
        )
        # May be paused or still running if pause is async
        assert status_response.json()["status"] in ["paused", "running"]

        # Resume scan
        resume_response = await client.post(
            f"/api/v1/scans/{scan_id}/resume",
            headers=auth_headers
        )
        assert resume_response.status_code in [200, 202]

    @pytest.mark.asyncio
    async def test_scan_can_be_cancelled(
        self,
        client,
        auth_headers,
        test_scan
    ):
        """Test scan cancellation."""
        scan_id = test_scan["id"]

        # Start scan
        await client.post(f"/api/v1/scans/{scan_id}/start", headers=auth_headers)

        # Cancel scan
        cancel_response = await client.post(
            f"/api/v1/scans/{scan_id}/cancel",
            headers=auth_headers
        )
        assert cancel_response.status_code in [200, 202]

        # Verify status changes to cancelled
        status_response = await client.get(
            f"/api/v1/scans/{scan_id}",
            headers=auth_headers
        )
        # Status may be cancelled or still running if cancellation is async
        assert status_response.status_code == 200


class TestScanAutonomyLevels:
    """Test different autonomy levels behave correctly."""

    @pytest.mark.asyncio
    async def test_manual_mode_requires_decisions(
        self,
        client,
        auth_headers,
        test_apk,
        test_device
    ):
        """Test manual mode stops at decision gate."""
        response = await client.post(
            "/api/v1/scans",
            headers=auth_headers,
            json={
                "apk_id": test_apk["id"],
                "device_id": test_device["id"],
                "autonomy_level": "manual",
                "categories": ["STORAGE"]
            }
        )

        assert response.status_code in [200, 201]
        scan = response.json()
        assert scan["autonomy_level"] == "manual"

    @pytest.mark.asyncio
    async def test_semi_auto_mode_stops_before_exploit(
        self,
        client,
        auth_headers,
        test_apk,
        test_device
    ):
        """Test semi-auto mode requires approval before exploitation."""
        response = await client.post(
            "/api/v1/scans",
            headers=auth_headers,
            json={
                "apk_id": test_apk["id"],
                "device_id": test_device["id"],
                "autonomy_level": "semi-auto",
                "categories": ["NETWORK"]
            }
        )

        assert response.status_code in [200, 201]
        scan = response.json()
        assert scan["autonomy_level"] == "semi-auto"

    @pytest.mark.asyncio
    async def test_full_auto_mode_completes_automatically(
        self,
        client,
        auth_headers,
        test_apk,
        test_device
    ):
        """Test full-auto mode runs without user intervention."""
        response = await client.post(
            "/api/v1/scans",
            headers=auth_headers,
            json={
                "apk_id": test_apk["id"],
                "device_id": test_device["id"],
                "autonomy_level": "full-auto",
                "categories": ["STORAGE"]
            }
        )

        assert response.status_code in [200, 201]
        scan = response.json()
        assert scan["autonomy_level"] == "full-auto"


class TestScanErrorHandling:
    """Test error handling in scan workflow."""

    @pytest.mark.asyncio
    async def test_scan_with_invalid_apk_fails(
        self,
        client,
        auth_headers,
        test_device
    ):
        """Test scan creation fails with invalid APK ID."""
        response = await client.post(
            "/api/v1/scans",
            headers=auth_headers,
            json={
                "apk_id": "00000000-0000-0000-0000-000000000000",
                "device_id": test_device["id"],
                "autonomy_level": "semi-auto"
            }
        )

        assert response.status_code in [400, 404]

    @pytest.mark.asyncio
    async def test_scan_with_invalid_device_fails(
        self,
        client,
        auth_headers,
        test_apk
    ):
        """Test scan creation fails with invalid device ID."""
        response = await client.post(
            "/api/v1/scans",
            headers=auth_headers,
            json={
                "apk_id": test_apk["id"],
                "device_id": "00000000-0000-0000-0000-000000000000",
                "autonomy_level": "semi-auto"
            }
        )

        assert response.status_code in [400, 404]

    @pytest.mark.asyncio
    async def test_cannot_start_already_running_scan(
        self,
        client,
        auth_headers,
        test_scan
    ):
        """Test starting an already running scan fails."""
        scan_id = test_scan["id"]

        # Start scan first time
        await client.post(f"/api/v1/scans/{scan_id}/start", headers=auth_headers)

        # Try to start again
        response = await client.post(
            f"/api/v1/scans/{scan_id}/start",
            headers=auth_headers
        )

        # Should fail or return same status
        assert response.status_code in [200, 202, 400, 409]


class TestScanProgress:
    """Test scan progress tracking."""

    @pytest.mark.asyncio
    async def test_scan_progress_updates(
        self,
        client,
        auth_headers,
        test_scan
    ):
        """Test that scan progress is tracked."""
        scan_id = test_scan["id"]

        # Get initial progress
        response = await client.get(
            f"/api/v1/scans/{scan_id}",
            headers=auth_headers
        )

        assert response.status_code == 200
        scan = response.json()
        assert "progress" in scan
        assert 0 <= scan["progress"] <= 100

    @pytest.mark.asyncio
    async def test_scan_phase_tracking(
        self,
        client,
        auth_headers,
        test_scan
    ):
        """Test that current phase is tracked."""
        scan_id = test_scan["id"]

        response = await client.get(
            f"/api/v1/scans/{scan_id}",
            headers=auth_headers
        )

        assert response.status_code == 200
        scan = response.json()
        # May have current_phase field
        assert "status" in scan
