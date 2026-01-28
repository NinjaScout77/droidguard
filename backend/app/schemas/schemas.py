"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, ConfigDict

from ..models.models import (
    UserRole,
    ScanStatus,
    FindingSeverity,
    FindingStatus,
    ExploitDecision,
    AutonomyLevel,
    BuildType,
)


# =============================================================================
# AUTH SCHEMAS
# =============================================================================


class Token(BaseModel):
    """JWT token response."""

    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """JWT token payload data."""

    user_id: Optional[str] = None


class UserLogin(BaseModel):
    """User login request."""

    email: EmailStr
    password: str


class UserCreate(BaseModel):
    """User registration request."""

    email: EmailStr
    password: str = Field(..., min_length=8)
    name: Optional[str] = None


class UserResponse(BaseModel):
    """User response."""

    id: UUID
    email: str
    name: Optional[str]
    role: UserRole
    is_active: bool
    team_id: Optional[UUID]
    created_at: datetime
    last_login: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# DEVICE SCHEMAS
# =============================================================================


class DeviceCreate(BaseModel):
    """Create device request."""

    serial: str
    model: Optional[str] = None
    android_version: Optional[str] = None
    sdk_version: Optional[int] = None
    is_rooted: bool = False
    is_emulator: bool = False


class DeviceUpdate(BaseModel):
    """Update device request."""

    model: Optional[str] = None
    android_version: Optional[str] = None
    sdk_version: Optional[int] = None
    is_rooted: Optional[bool] = None
    status: Optional[str] = None


class DeviceResponse(BaseModel):
    """Device response."""

    id: UUID
    serial: str
    model: Optional[str]
    android_version: Optional[str]
    sdk_version: Optional[int]
    is_rooted: bool
    is_emulator: bool
    status: str
    last_seen: Optional[datetime]
    metadata_json: Dict[str, Any]

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# APK SCHEMAS
# =============================================================================


class APKUpload(BaseModel):
    """APK upload metadata."""

    package_name: Optional[str] = None
    version_name: Optional[str] = None


class APKCreate(BaseModel):
    """Create APK record."""

    package_name: str
    version_name: Optional[str]
    version_code: Optional[int]
    file_path: str
    sha256: str
    file_size: int
    min_sdk: Optional[int]
    target_sdk: Optional[int]


class APKResponse(BaseModel):
    """APK response."""

    id: UUID
    package_name: str
    version_name: Optional[str]
    version_code: Optional[int]
    file_path: str
    sha256: str
    file_size: int
    min_sdk: Optional[int]
    target_sdk: Optional[int]
    uploaded_by: Optional[UUID]
    uploaded_at: datetime
    metadata_json: Dict[str, Any]

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# SCAN SCHEMAS
# =============================================================================


class ScanCreate(BaseModel):
    """Create scan request."""

    apk_id: UUID
    device_id: UUID
    autonomy_level: AutonomyLevel = AutonomyLevel.SEMI_AUTO
    build_type: BuildType = BuildType.PRODUCTION
    categories: List[str] = Field(default_factory=lambda: [
        "STORAGE", "PLATFORM", "NETWORK", "CRYPTO", "AUTH", "CODE", "API"
    ])
    config: Dict[str, Any] = Field(default_factory=dict)


class ScanUpdate(BaseModel):
    """Update scan request."""

    status: Optional[ScanStatus] = None
    progress: Optional[int] = Field(None, ge=0, le=100)
    current_phase: Optional[str] = None
    current_agent: Optional[str] = None
    error_message: Optional[str] = None


class APKSummary(BaseModel):
    """APK summary for scan responses."""

    id: UUID
    package_name: str
    version_name: Optional[str]
    file_size: int

    model_config = ConfigDict(from_attributes=True)


class DeviceSummary(BaseModel):
    """Device summary for scan responses."""

    id: UUID
    serial: str
    model: Optional[str]
    android_version: Optional[str]
    is_rooted: bool

    model_config = ConfigDict(from_attributes=True)


class ScanResponse(BaseModel):
    """Scan response."""

    id: UUID
    apk_id: UUID
    device_id: UUID
    started_by: UUID
    team_id: Optional[UUID]
    status: ScanStatus
    autonomy_level: AutonomyLevel
    build_type: BuildType
    categories: List[str]
    config: Dict[str, Any]
    progress: int
    current_phase: Optional[str]
    current_agent: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    attack_surface: Optional[Dict[str, Any]]
    error_message: Optional[str]

    # Nested relationships for frontend display
    apk: Optional[APKSummary] = None
    device: Optional[DeviceSummary] = None

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# FINDING SCHEMAS
# =============================================================================


class FindingUpdate(BaseModel):
    """Update finding request."""

    user_decision: Optional[ExploitDecision] = None
    status: Optional[FindingStatus] = None
    poc_code: Optional[str] = None
    evidence: Optional[Dict[str, Any]] = None
    offline_guide: Optional[str] = None


class FindingResponse(BaseModel):
    """Finding response."""

    id: UUID
    scan_id: UUID
    test_id: str
    title: str
    description: Optional[str]
    category: str
    severity: Optional[FindingSeverity]
    cvss_score: Optional[float]
    cvss_vector: Optional[str]
    affected_component: Optional[str]
    affected_file: Optional[str]
    affected_line: Optional[int]
    detection_walkthrough: Optional[str]
    exploitation_walkthrough: Optional[str]
    remediation: Optional[str]
    exploitability: Optional[Dict[str, Any]]
    user_decision: Optional[ExploitDecision]
    poc_code: Optional[str]
    evidence: Dict[str, Any]
    offline_guide: Optional[str]
    tool_sources: List[str]
    confidence: int
    status: FindingStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# REPORT SCHEMAS
# =============================================================================


class ReportResponse(BaseModel):
    """Report response."""

    id: UUID
    scan_id: UUID
    format: str
    file_path: str
    generated_at: datetime
    metadata_json: Dict[str, Any]

    model_config = ConfigDict(from_attributes=True)
