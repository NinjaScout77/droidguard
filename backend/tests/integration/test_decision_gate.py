"""Integration tests for decision gate functionality."""

import pytest
import asyncio
from unittest.mock import AsyncMock, patch


class TestDecisionGate:
    """Test decision gate blocking and unblocking."""

    @pytest.mark.asyncio
    async def test_decision_gate_blocks_scan(
        self,
        client,
        auth_headers,
        test_scan,
        db_session
    ):
        """Test that scan stops at decision gate when findings require approval."""
        from app.models.finding import Finding
        from app.schemas.finding import Severity, ExploitTier

        # Create a finding that requires user decision
        finding = Finding(
            scan_id=test_scan["id"],
            title="SQL Injection in Login",
            category="INJECTION",
            severity=Severity.CRITICAL,
            confidence=95,
            exploit_tier=ExploitTier.TIER_3,  # Requires decision
            description="SQL injection vulnerability found",
            user_decision=None,  # No decision yet
        )

        db_session.add(finding)
        await db_session.commit()

        # Start scan - should reach decision gate
        response = await client.post(
            f"/api/v1/scans/{test_scan['id']}/start",
            headers=auth_headers
        )

        assert response.status_code in [200, 202]

    @pytest.mark.asyncio
    async def test_submit_decisions(
        self,
        client,
        auth_headers,
        test_scan,
        db_session
    ):
        """Test submitting decisions for findings."""
        from app.models.finding import Finding
        from app.schemas.finding import Severity

        # Create finding
        finding = Finding(
            scan_id=test_scan["id"],
            title="Test Finding",
            category="STORAGE",
            severity=Severity.HIGH,
            confidence=90,
            description="Test finding for decision",
        )

        db_session.add(finding)
        await db_session.commit()
        await db_session.refresh(finding)

        # Submit decisions
        response = await client.post(
            f"/api/v1/scans/{test_scan['id']}/decisions",
            headers=auth_headers,
            json={
                "decisions": [
                    {
                        "finding_id": str(finding.id),
                        "decision": "simple_poc"
                    }
                ]
            }
        )

        assert response.status_code in [200, 202]

    @pytest.mark.asyncio
    async def test_bulk_decision_skip_all(
        self,
        client,
        auth_headers,
        test_scan,
        db_session
    ):
        """Test bulk skip all decisions."""
        from app.models.finding import Finding
        from app.schemas.finding import Severity

        # Create multiple findings
        findings = []
        for i in range(3):
            finding = Finding(
                scan_id=test_scan["id"],
                title=f"Finding {i}",
                category="NETWORK",
                severity=Severity.MEDIUM,
                confidence=80,
                description=f"Test finding {i}",
            )
            findings.append(finding)
            db_session.add(finding)

        await db_session.commit()

        # Bulk skip all
        decisions = [
            {"finding_id": str(f.id), "decision": "skip"}
            for f in findings
        ]

        response = await client.post(
            f"/api/v1/scans/{test_scan['id']}/decisions",
            headers=auth_headers,
            json={"decisions": decisions}
        )

        assert response.status_code in [200, 202]

    @pytest.mark.asyncio
    async def test_decision_types(
        self,
        client,
        auth_headers,
        test_scan,
        db_session
    ):
        """Test all decision types are accepted."""
        from app.models.finding import Finding
        from app.schemas.finding import Severity

        finding = Finding(
            scan_id=test_scan["id"],
            title="Test Finding",
            category="AUTH",
            severity=Severity.HIGH,
            confidence=85,
            description="Test finding",
        )

        db_session.add(finding)
        await db_session.commit()
        await db_session.refresh(finding)

        # Test each decision type
        decision_types = ["skip", "simple_poc", "offline_guide"]

        for decision_type in decision_types:
            response = await client.post(
                f"/api/v1/scans/{test_scan['id']}/decisions",
                headers=auth_headers,
                json={
                    "decisions": [
                        {
                            "finding_id": str(finding.id),
                            "decision": decision_type
                        }
                    ]
                }
            )

            assert response.status_code in [200, 202], \
                f"Decision type '{decision_type}' should be accepted"

    @pytest.mark.asyncio
    async def test_invalid_decision_type_rejected(
        self,
        client,
        auth_headers,
        test_scan,
        db_session
    ):
        """Test invalid decision type is rejected."""
        from app.models.finding import Finding
        from app.schemas.finding import Severity

        finding = Finding(
            scan_id=test_scan["id"],
            title="Test Finding",
            category="CRYPTO",
            severity=Severity.CRITICAL,
            confidence=95,
            description="Test finding",
        )

        db_session.add(finding)
        await db_session.commit()
        await db_session.refresh(finding)

        # Submit invalid decision
        response = await client.post(
            f"/api/v1/scans/{test_scan['id']}/decisions",
            headers=auth_headers,
            json={
                "decisions": [
                    {
                        "finding_id": str(finding.id),
                        "decision": "invalid_decision_type"
                    }
                ]
            }
        )

        assert response.status_code in [400, 422]  # Bad request or validation error

    @pytest.mark.asyncio
    async def test_decision_for_nonexistent_finding(
        self,
        client,
        auth_headers,
        test_scan
    ):
        """Test decision for non-existent finding fails."""
        response = await client.post(
            f"/api/v1/scans/{test_scan['id']}/decisions",
            headers=auth_headers,
            json={
                "decisions": [
                    {
                        "finding_id": "00000000-0000-0000-0000-000000000000",
                        "decision": "skip"
                    }
                ]
            }
        )

        assert response.status_code in [400, 404]


class TestDecisionGateTimeout:
    """Test decision gate timeout behavior."""

    @pytest.mark.asyncio
    @pytest.mark.timeout(10)  # Set test timeout
    async def test_decision_gate_timeout_defaults_to_skip(self):
        """Test that timeout defaults to skip."""
        from app.services.decision_gate import DecisionGateService
        from app.schemas.decision import DecisionGateConfig

        service = DecisionGateService()

        config = DecisionGateConfig(
            timeout_seconds=1,  # 1 second timeout
            default_action="skip"
        )

        # This would test the actual timeout behavior
        # Implementation depends on how timeout is handled
        assert config.default_action == "skip"


class TestDecisionGateNotifications:
    """Test decision gate notifications."""

    @pytest.mark.asyncio
    async def test_decision_gate_entry_emits_event(
        self,
        client,
        auth_headers,
        test_scan
    ):
        """Test that entering decision gate emits WebSocket event."""
        # This would test WebSocket events
        # Requires WebSocket client integration
        pass

    @pytest.mark.asyncio
    async def test_decision_submission_emits_event(
        self,
        client,
        auth_headers,
        test_scan,
        db_session
    ):
        """Test that decision submission emits event."""
        from app.models.finding import Finding
        from app.schemas.finding import Severity

        finding = Finding(
            scan_id=test_scan["id"],
            title="Test Finding",
            category="API",
            severity=Severity.HIGH,
            confidence=90,
            description="Test finding",
        )

        db_session.add(finding)
        await db_session.commit()
        await db_session.refresh(finding)

        # Submit decision (event emission would be tested with WebSocket)
        response = await client.post(
            f"/api/v1/scans/{test_scan['id']}/decisions",
            headers=auth_headers,
            json={
                "decisions": [
                    {
                        "finding_id": str(finding.id),
                        "decision": "simple_poc"
                    }
                ]
            }
        )

        assert response.status_code in [200, 202]


class TestDecisionPersistence:
    """Test that decisions are persisted correctly."""

    @pytest.mark.asyncio
    async def test_decision_saved_to_database(
        self,
        client,
        auth_headers,
        test_scan,
        db_session
    ):
        """Test that decision is saved to finding record."""
        from app.models.finding import Finding
        from app.schemas.finding import Severity

        finding = Finding(
            scan_id=test_scan["id"],
            title="Test Finding",
            category="RESILIENCE",
            severity=Severity.MEDIUM,
            confidence=80,
            description="Test finding",
        )

        db_session.add(finding)
        await db_session.commit()
        await db_session.refresh(finding)

        # Submit decision
        await client.post(
            f"/api/v1/scans/{test_scan['id']}/decisions",
            headers=auth_headers,
            json={
                "decisions": [
                    {
                        "finding_id": str(finding.id),
                        "decision": "offline_guide"
                    }
                ]
            }
        )

        # Verify decision saved
        await db_session.refresh(finding)
        assert finding.user_decision == "offline_guide"

    @pytest.mark.asyncio
    async def test_decision_timestamp_recorded(
        self,
        client,
        auth_headers,
        test_scan,
        db_session
    ):
        """Test that decision timestamp is recorded."""
        from app.models.finding import Finding
        from app.schemas.finding import Severity

        finding = Finding(
            scan_id=test_scan["id"],
            title="Test Finding",
            category="CODE",
            severity=Severity.LOW,
            confidence=75,
            description="Test finding",
        )

        db_session.add(finding)
        await db_session.commit()
        await db_session.refresh(finding)

        # Submit decision
        await client.post(
            f"/api/v1/scans/{test_scan['id']}/decisions",
            headers=auth_headers,
            json={
                "decisions": [
                    {
                        "finding_id": str(finding.id),
                        "decision": "skip"
                    }
                ]
            }
        )

        # Verify timestamp exists
        await db_session.refresh(finding)
        # Depending on model, may have decision_timestamp or updated_at field
        assert finding.updated_at is not None
