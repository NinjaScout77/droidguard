"""Unit tests for decision service and API endpoints."""

import asyncio
import pytest
from uuid import uuid4, UUID
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch

from app.services.decision import DecisionService
from app.models.models import Finding, ExploitDecision, FindingSeverity, FindingStatus
from app.core.events import EventEmitter


@pytest.fixture
def event_emitter():
    """Create event emitter for testing."""
    return EventEmitter()


@pytest.fixture
def decision_service(event_emitter):
    """Create decision service instance."""
    return DecisionService(event_emitter)


@pytest.fixture
def mock_db():
    """Create mock database session."""
    db = AsyncMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    return db


@pytest.fixture
def sample_findings():
    """Create sample findings for testing."""
    return [
        Finding(
            id=uuid4(),
            scan_id=uuid4(),
            title="Exported Activity",
            description="MainActivity is exported",
            severity=FindingSeverity.MEDIUM,
            category="component_security",
            affected_component="MainActivity",
            evidence={"exported": True},
            exploitability={
                "exploitable": True,
                "tier": 1,
                "confidence": 0.9,
                "safe_poc_possible": True
            },
            cvss_score=5.3,
            status=FindingStatus.OPEN,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        ),
        Finding(
            id=uuid4(),
            scan_id=uuid4(),
            title="SQL Injection",
            description="Potential SQL injection in search",
            severity=FindingSeverity.HIGH,
            category="injection",
            affected_component="SearchActivity",
            evidence={"query": "SELECT * FROM users WHERE name='" + "user_input" + "'"},
            exploitability={
                "exploitable": True,
                "tier": 3,
                "confidence": 0.8,
                "safe_poc_possible": False
            },
            cvss_score=8.2,
            status=FindingStatus.OPEN,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
    ]


class TestDecisionService:
    """Test decision service functionality."""

    @pytest.mark.asyncio
    async def test_request_decisions_blocks_until_response(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test that request_decisions blocks until user responds."""
        scan_id = uuid4()

        # Simulate user responding after 0.1 seconds
        async def submit_after_delay():
            await asyncio.sleep(0.1)
            decisions = {
                sample_findings[0].id: ExploitDecision.SIMPLE_POC,
                sample_findings[1].id: ExploitDecision.SKIP
            }
            await decision_service.submit_decisions(
                scan_id,
                {str(k): v.value for k, v in decisions.items()},
                mock_db
            )

        # Start submission task
        submit_task = asyncio.create_task(submit_after_delay())

        # Request decisions (should block until submit completes)
        start_time = asyncio.get_event_loop().time()
        result = await decision_service.request_decisions(scan_id, sample_findings, mock_db)
        elapsed = asyncio.get_event_loop().time() - start_time

        # Verify blocking behavior
        assert elapsed >= 0.1  # Blocked for at least 0.1 seconds
        assert len(result) == 2
        assert result[sample_findings[0].id] == ExploitDecision.SIMPLE_POC
        assert result[sample_findings[1].id] == ExploitDecision.SKIP

        await submit_task

    @pytest.mark.asyncio
    async def test_decision_timeout_applies_default(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test that timeout applies default SKIP decisions."""
        scan_id = uuid4()

        # Override timeout to 0.2 seconds for testing
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.DECISION_GATE_TIMEOUT = 0.2

            # Request decisions without submitting (will timeout)
            result = await decision_service.request_decisions(
                scan_id,
                sample_findings,
                mock_db
            )

        # Verify all defaulted to SKIP
        assert len(result) == 2
        assert all(decision == ExploitDecision.SKIP for decision in result.values())

    @pytest.mark.asyncio
    async def test_submit_decisions_unblocks_scan(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test that submitting decisions unblocks waiting scan."""
        scan_id = uuid4()

        # Create pending decision request
        decision_future = asyncio.Future()
        decision_service._pending_decisions[scan_id] = decision_future

        # Submit decisions
        decisions = {
            sample_findings[0].id: "simple_poc",
            sample_findings[1].id: "skip"
        }

        await decision_service.submit_decisions(scan_id, decisions, mock_db)

        # Verify future was resolved
        assert decision_future.done()
        result = decision_future.result()
        assert result[sample_findings[0].id] == ExploitDecision.SIMPLE_POC
        assert result[sample_findings[1].id] == ExploitDecision.SKIP

    @pytest.mark.asyncio
    async def test_submit_decisions_validates_input(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test that submit_decisions validates decision strings."""
        scan_id = uuid4()
        decision_service._pending_decisions[scan_id] = asyncio.Future()

        # Invalid decision string
        decisions = {sample_findings[0].id: "invalid_decision"}

        with pytest.raises(ValueError, match="Invalid decision"):
            await decision_service.submit_decisions(scan_id, decisions, mock_db)

    @pytest.mark.asyncio
    async def test_submit_decisions_rejects_non_waiting_scan(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test that submitting to non-waiting scan raises error."""
        scan_id = uuid4()
        decisions = {sample_findings[0].id: "skip"}

        with pytest.raises(ValueError, match="not waiting for decisions"):
            await decision_service.submit_decisions(scan_id, decisions, mock_db)

    @pytest.mark.asyncio
    async def test_bulk_decision_skip_all(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test skip_all bulk decision rule."""
        scan_id = uuid4()

        result = await decision_service.apply_bulk_decision(
            scan_id,
            "skip_all",
            sample_findings,
            mock_db
        )

        assert len(result) == 2
        assert all(decision == ExploitDecision.SKIP for decision in result.values())

    @pytest.mark.asyncio
    async def test_bulk_decision_approve_safe(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test approve_safe bulk decision rule (tier 0-2 approved)."""
        scan_id = uuid4()

        result = await decision_service.apply_bulk_decision(
            scan_id,
            "approve_safe",
            sample_findings,
            mock_db
        )

        # Finding 0 is tier 1 -> SIMPLE_POC
        # Finding 1 is tier 3 -> OFFLINE_GUIDE
        assert result[sample_findings[0].id] == ExploitDecision.SIMPLE_POC
        assert result[sample_findings[1].id] == ExploitDecision.OFFLINE_GUIDE

    @pytest.mark.asyncio
    async def test_bulk_decision_approve_tier_0_1(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test approve_tier_0_1 bulk decision rule."""
        scan_id = uuid4()

        result = await decision_service.apply_bulk_decision(
            scan_id,
            "approve_tier_0_1",
            sample_findings,
            mock_db
        )

        # Finding 0 is tier 1 -> SIMPLE_POC
        # Finding 1 is tier 3 -> SKIP
        assert result[sample_findings[0].id] == ExploitDecision.SIMPLE_POC
        assert result[sample_findings[1].id] == ExploitDecision.SKIP

    @pytest.mark.asyncio
    async def test_bulk_decision_skip_tier_3_4(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test skip_tier_3_4 bulk decision rule."""
        scan_id = uuid4()

        result = await decision_service.apply_bulk_decision(
            scan_id,
            "skip_tier_3_4",
            sample_findings,
            mock_db
        )

        # Finding 0 is tier 1 -> no decision
        # Finding 1 is tier 3 -> OFFLINE_GUIDE
        assert sample_findings[0].id not in result
        assert result[sample_findings[1].id] == ExploitDecision.OFFLINE_GUIDE

    @pytest.mark.asyncio
    async def test_bulk_decision_unknown_rule(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test that unknown bulk rule raises error."""
        scan_id = uuid4()

        with pytest.raises(ValueError, match="Unknown bulk decision rule"):
            await decision_service.apply_bulk_decision(
                scan_id,
                "unknown_rule",
                sample_findings,
                mock_db
            )

    @pytest.mark.asyncio
    async def test_get_pending_decisions(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test getting pending decisions for a scan."""
        scan_id = uuid4()

        # No pending decisions
        result = await decision_service.get_pending_decisions(scan_id, mock_db)
        assert result is None

        # Create pending decision
        decision_service._pending_decisions[scan_id] = asyncio.Future()

        # Mock database query
        mock_result = Mock()
        mock_result.scalars.return_value.all.return_value = sample_findings
        mock_db.execute.return_value = mock_result

        result = await decision_service.get_pending_decisions(scan_id, mock_db)

        assert result is not None
        assert result["scan_id"] == str(scan_id)
        assert len(result["findings"]) == 2
        assert "timeout_remaining" in result

    def test_serialize_finding_for_decision(
        self,
        decision_service,
        sample_findings
    ):
        """Test finding serialization for decision UI."""
        finding = sample_findings[0]

        serialized = decision_service._serialize_finding_for_decision(finding)

        assert serialized["id"] == str(finding.id)
        assert serialized["title"] == finding.title
        assert serialized["severity"] == finding.severity.value
        assert serialized["exploitability"]["tier"] == 1
        assert serialized["exploitability"]["safe_poc_possible"] is True
        assert "recommended_decision" in serialized

    def test_recommend_decision_tier_0(self, decision_service):
        """Test decision recommendation for tier 0 finding."""
        finding = Finding(
            id=uuid4(),
            scan_id=uuid4(),
            title="Info Finding",
            description="Informational",
            severity=FindingSeverity.INFO,
            category="info",
            affected_component="N/A",
            evidence={},
            exploitability={"tier": 0, "exploitable": False},
            cvss_score=0.0,
            status=FindingStatus.OPEN,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        recommendation = decision_service._recommend_decision(finding)
        assert recommendation == "skip"

    def test_recommend_decision_tier_1_safe(self, decision_service):
        """Test decision recommendation for tier 1 safe finding."""
        finding = Finding(
            id=uuid4(),
            scan_id=uuid4(),
            title="Safe Finding",
            description="Safe to exploit",
            severity=FindingSeverity.MEDIUM,
            category="test",
            affected_component="Test",
            evidence={},
            exploitability={
                "tier": 1,
                "exploitable": True,
                "safe_poc_possible": True
            },
            cvss_score=5.0,
            status=FindingStatus.OPEN,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        recommendation = decision_service._recommend_decision(finding)
        assert recommendation == "simple_poc"

    def test_recommend_decision_tier_3_dangerous(self, decision_service):
        """Test decision recommendation for tier 3 dangerous finding."""
        finding = Finding(
            id=uuid4(),
            scan_id=uuid4(),
            title="Dangerous Finding",
            description="Requires manual exploitation",
            severity=FindingSeverity.HIGH,
            category="test",
            affected_component="Test",
            evidence={},
            exploitability={
                "tier": 3,
                "exploitable": True,
                "safe_poc_possible": False
            },
            cvss_score=8.0,
            status=FindingStatus.OPEN,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        recommendation = decision_service._recommend_decision(finding)
        assert recommendation == "offline_guide"

    @pytest.mark.asyncio
    async def test_decision_persistence(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test that decisions are persisted to database."""
        scan_id = uuid4()
        decisions = {
            sample_findings[0].id: ExploitDecision.SIMPLE_POC,
            sample_findings[1].id: ExploitDecision.SKIP
        }

        await decision_service._persist_decisions(scan_id, decisions, mock_db)

        # Verify database updates were called
        assert mock_db.execute.call_count == 2
        assert mock_db.commit.called

    @pytest.mark.asyncio
    async def test_event_emission_on_request(
        self,
        decision_service,
        sample_findings,
        mock_db
    ):
        """Test that user_decision_required event is emitted."""
        scan_id = uuid4()
        events_emitted = []

        # Capture emitted events
        async def capture_event(name, data):
            events_emitted.append((name, data))

        decision_service.events.emit = capture_event

        # Submit decision immediately to avoid timeout
        async def submit_quickly():
            await asyncio.sleep(0.05)
            await decision_service.submit_decisions(
                scan_id,
                {str(sample_findings[0].id): "skip"},
                mock_db
            )

        submit_task = asyncio.create_task(submit_quickly())

        with patch('app.core.config.settings') as mock_settings:
            mock_settings.DECISION_GATE_TIMEOUT = 1
            await decision_service.request_decisions(scan_id, sample_findings, mock_db)

        await submit_task

        # Verify event was emitted
        assert len(events_emitted) > 0
        assert events_emitted[0][0] == "user_decision_required"
        assert events_emitted[0][1]["scan_id"] == str(scan_id)


class TestDecisionAPI:
    """Test decision API endpoints (integration-style tests)."""

    @pytest.mark.asyncio
    async def test_get_pending_decisions_endpoint(self):
        """Test GET /scans/{scan_id}/decisions endpoint."""
        # This would require FastAPI TestClient setup
        # Placeholder for integration test
        pass

    @pytest.mark.asyncio
    async def test_submit_decisions_endpoint(self):
        """Test POST /scans/{scan_id}/decisions endpoint."""
        # This would require FastAPI TestClient setup
        # Placeholder for integration test
        pass

    @pytest.mark.asyncio
    async def test_bulk_decision_endpoint(self):
        """Test POST /scans/{scan_id}/decisions/bulk endpoint."""
        # This would require FastAPI TestClient setup
        # Placeholder for integration test
        pass
