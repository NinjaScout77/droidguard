"""WebSocket message schemas for real-time updates."""

from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class EventType(str, Enum):
    """WebSocket event types."""

    CONNECTED = "connected"
    AGENT_PROGRESS = "agent_progress"
    FINDING_DISCOVERED = "finding.discovered"
    USER_DECISION_REQUIRED = "user_decision_required"
    DECISIONS_SUBMITTED = "decisions_submitted"
    DECISION_TIMEOUT = "decision_timeout"
    SCAN_COMPLETED = "scan_completed"
    AGENT_FAILED = "agent_failed"
    ERROR = "error"


class FindingEvidence(BaseModel):
    """Evidence data for a finding."""

    code_snippet: Optional[str] = Field(None, description="Relevant code snippet")
    log_output: Optional[str] = Field(None, description="Log output from testing")
    screenshot_path: Optional[str] = Field(None, description="Path to screenshot evidence")
    request_response: Optional[Dict[str, Any]] = Field(None, description="API request/response data")


class FindingDetail(BaseModel):
    """Complete finding details for WebSocket messages."""

    # Identity
    id: str = Field(..., description="Unique finding identifier")
    test_id: str = Field(..., description="Test case identifier")

    # Summary (for list view)
    title: str = Field(..., description="Finding title")
    severity: str = Field(..., description="Severity: critical, high, medium, low, info")
    category: str = Field(..., description="Category: STORAGE, PLATFORM, NETWORK, CRYPTO, AUTH, API, CODE, RESILIENCE")

    # Full Details (expandable in UI)
    description: str = Field(..., description="Detailed description of the finding")
    technical_details: Optional[str] = Field(None, description="Technical details and root cause")
    affected_component: Optional[str] = Field(None, description="Affected component name")
    affected_file: Optional[str] = Field(None, description="File path where vulnerability exists")
    affected_line: Optional[int] = Field(None, description="Line number in affected file")

    # Evidence (proof it exists)
    evidence: Dict[str, Any] = Field(default_factory=dict, description="Evidence data")

    # Exploitation
    exploitation_tier: int = Field(..., description="Exploitation tier 0-4")
    exploitability: str = Field(..., description="Exploitability: not_exploitable, easy, moderate, difficult")
    cvss_score: Optional[float] = Field(None, description="CVSS score 0.0-10.0")
    cwe_id: Optional[str] = Field(None, description="CWE identifier")
    owasp_category: Optional[str] = Field(None, description="OWASP category")

    # Remediation
    remediation: str = Field(..., description="Remediation guidance")
    references: List[str] = Field(default_factory=list, description="Reference URLs")

    # Metadata
    timestamp: str = Field(..., description="Discovery timestamp (ISO 8601)")
    auto_exploitable: bool = Field(..., description="Whether auto-exploitation is possible")
    status: str = Field(default="detected", description="Finding status")

    class Config:
        """Pydantic config."""

        schema_extra = {
            "example": {
                "id": "f-123-456",
                "test_id": "API-005",
                "title": "SQL Injection in /api/v1/users endpoint",
                "severity": "critical",
                "category": "API",
                "description": "The /api/v1/users endpoint is vulnerable to SQL injection via the 'id' parameter.",
                "technical_details": "The parameter is directly concatenated into the SQL query without sanitization",
                "affected_component": "UserController.getUser()",
                "affected_file": "com/example/app/controllers/UserController.java",
                "affected_line": 45,
                "evidence": {
                    "code_snippet": "String query = \"SELECT * FROM users WHERE id = '\" + userId + \"'\";",
                    "log_output": "SQLite returned 15 rows when injecting: 1' OR '1'='1",
                    "request_response": {
                        "request": "GET /api/v1/users?id=1' OR '1'='1",
                        "response": "[{\"id\":1,\"username\":\"admin\"}]"
                    }
                },
                "exploitation_tier": 2,
                "exploitability": "easy",
                "cvss_score": 9.8,
                "cwe_id": "CWE-89",
                "owasp_category": "A03:2021-Injection",
                "remediation": "Use parameterized queries or prepared statements",
                "references": [
                    "https://owasp.org/Top10/A03_2021-Injection/",
                    "https://cwe.mitre.org/data/definitions/89.html"
                ],
                "timestamp": "2026-01-24T15:30:45.123Z",
                "auto_exploitable": True,
                "status": "detected"
            }
        }


class WebSocketMessage(BaseModel):
    """WebSocket message wrapper."""

    type: EventType = Field(..., description="Event type")
    data: Dict[str, Any] = Field(default_factory=dict, description="Event data")

    class Config:
        """Pydantic config."""

        schema_extra = {
            "example": {
                "type": "finding.discovered",
                "data": {
                    "scan_id": "550e8400-e29b-41d4-a716-446655440000",
                    "finding": {
                        "id": "f-123-456",
                        "test_id": "API-005",
                        "title": "SQL Injection in /api/v1/users endpoint",
                        "severity": "critical",
                        "category": "API"
                    }
                }
            }
        }
