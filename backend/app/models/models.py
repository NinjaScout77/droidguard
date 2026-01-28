"""SQLAlchemy database models."""

import enum
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from ..core.database import Base


# =============================================================================
# ENUMS
# =============================================================================


class UserRole(str, enum.Enum):
    """User role enumeration."""

    SUPERADMIN = "SUPERADMIN"  # System-wide administrator
    ADMIN = "ADMIN"            # Team administrator
    MEMBER = "MEMBER"          # Team member


class ScanStatus(str, enum.Enum):
    """Scan status enumeration."""

    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    WAITING_USER = "waiting_user"
    COMPLETED = "completed"
    FAILED = "failed"


class FindingSeverity(str, enum.Enum):
    """Finding severity enumeration."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class FindingStatus(str, enum.Enum):
    """Finding status enumeration."""

    OPEN = "open"
    CONFIRMED = "confirmed"
    FALSE_POSITIVE = "false_positive"
    FIXED = "fixed"


class ExploitDecision(str, enum.Enum):
    """User exploitation decision enumeration."""

    SKIP = "skip"
    SIMPLE_POC = "simple_poc"
    OFFLINE_GUIDE = "offline_guide"


class AutonomyLevel(str, enum.Enum):
    """Agent autonomy level enumeration."""

    MANUAL = "manual"
    GUIDED = "guided"
    SEMI_AUTO = "semi_auto"
    FULL_AUTO = "full_auto"


class BuildType(str, enum.Enum):
    """APK build type enumeration."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    CUSTOM = "custom"


# =============================================================================
# MODELS
# =============================================================================


class Team(Base):
    """Team model for multi-tenancy."""

    __tablename__ = "teams"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    users = relationship("User", back_populates="team")
    scans = relationship("Scan", back_populates="team")


class User(Base):
    """User model for authentication and authorization."""

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)  # ALWAYS hashed with bcrypt
    name = Column(String(255))
    team_id = Column(UUID(as_uuid=True), ForeignKey("teams.id", ondelete="SET NULL"), index=True)
    role = Column(Enum(UserRole), default=UserRole.MEMBER)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)  # Email verification status
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True))
    password_changed_at = Column(DateTime(timezone=True))

    # Relationships
    team = relationship("Team", back_populates="users")
    uploaded_apks = relationship("APK", back_populates="uploader")
    started_scans = relationship("Scan", back_populates="starter")
    audit_logs = relationship("AuditLog", back_populates="user")

    def is_superadmin(self) -> bool:
        """Check if user is a superadmin."""
        return self.role == UserRole.SUPERADMIN

    def is_team_admin(self) -> bool:
        """Check if user is a team admin or superadmin."""
        return self.role in [UserRole.ADMIN, UserRole.SUPERADMIN]

    def can_access_team(self, team_id) -> bool:
        """Check if user can access a specific team."""
        if self.is_superadmin():
            return True
        return str(self.team_id) == str(team_id)


class Device(Base):
    """Android device model."""

    __tablename__ = "devices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    serial = Column(String(255), unique=True, nullable=False)
    model = Column(String(255))
    android_version = Column(String(50))
    sdk_version = Column(Integer)
    is_rooted = Column(Boolean, default=False)
    is_emulator = Column(Boolean, default=False)
    status = Column(String(50), default="disconnected")
    last_seen = Column(DateTime(timezone=True))
    metadata_json = Column(JSONB, default={})

    # Relationships
    scans = relationship("Scan", back_populates="device")


class APK(Base):
    """APK file model."""

    __tablename__ = "apks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    package_name = Column(String(255), nullable=False, index=True)
    version_name = Column(String(100))
    version_code = Column(Integer)
    file_path = Column(String(500), nullable=False)
    sha256 = Column(String(64), unique=True, nullable=False, index=True)
    file_size = Column(Integer)
    min_sdk = Column(Integer)
    target_sdk = Column(Integer)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    metadata_json = Column(JSONB, default={})

    # Relationships
    uploader = relationship("User", back_populates="uploaded_apks")
    scans = relationship("Scan", back_populates="apk")


class Scan(Base):
    """Scan session model."""

    __tablename__ = "scans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    apk_id = Column(UUID(as_uuid=True), ForeignKey("apks.id", ondelete="CASCADE"), nullable=False)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id"), nullable=False)
    started_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    team_id = Column(UUID(as_uuid=True), ForeignKey("teams.id", ondelete="SET NULL"), index=True)

    status = Column(Enum(ScanStatus), default=ScanStatus.PENDING, index=True)
    autonomy_level = Column(Enum(AutonomyLevel), default=AutonomyLevel.SEMI_AUTO)
    build_type = Column(Enum(BuildType), default=BuildType.PRODUCTION)
    categories = Column(JSONB, default=[])
    config = Column(JSONB, default={})

    progress = Column(Integer, default=0)
    current_phase = Column(String(100))
    current_agent = Column(String(50))

    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))

    attack_surface = Column(JSONB)
    error_message = Column(Text)

    # Constraints
    __table_args__ = (
        CheckConstraint("progress >= 0 AND progress <= 100", name="check_progress_range"),
    )

    # Relationships
    apk = relationship("APK", back_populates="scans")
    device = relationship("Device", back_populates="scans")
    starter = relationship("User", back_populates="started_scans")
    team = relationship("Team", back_populates="scans")
    findings = relationship("Finding", back_populates="scan", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="scan", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="scan", cascade="all, delete-orphan")
    session_memory = relationship("SessionMemory", back_populates="scan", cascade="all, delete-orphan")


class Finding(Base):
    """Vulnerability finding model."""

    __tablename__ = "findings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    scan_id = Column(UUID(as_uuid=True), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True)

    test_id = Column(String(50), nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    technical_details = Column(Text)
    category = Column(String(100), nullable=False, index=True)

    severity = Column(Enum(FindingSeverity), index=True)
    cvss_score = Column(Numeric(3, 1))
    cvss_vector = Column(String(100))
    cwe_id = Column(String(20))
    owasp_category = Column(String(100))

    affected_component = Column(String(500))
    affected_file = Column(String(500))
    affected_line = Column(Integer)

    detection_walkthrough = Column(Text)
    exploitation_walkthrough = Column(Text)
    remediation = Column(Text)
    references = Column(JSONB, default=[])

    exploitability = Column(JSONB)
    user_decision = Column(Enum(ExploitDecision))
    poc_code = Column(Text)
    evidence = Column(JSONB, default={})
    offline_guide = Column(Text)

    tool_sources = Column(JSONB, default=[])
    confidence = Column(Integer, default=50)
    status = Column(Enum(FindingStatus), default=FindingStatus.OPEN)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint("cvss_score >= 0 AND cvss_score <= 10", name="check_cvss_range"),
        CheckConstraint("confidence >= 0 AND confidence <= 100", name="check_confidence_range"),
    )

    # Relationships
    scan = relationship("Scan", back_populates="findings")


class Report(Base):
    """Generated report model."""

    __tablename__ = "reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    scan_id = Column(UUID(as_uuid=True), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True)
    format = Column(String(50), nullable=False)
    file_path = Column(String(500), nullable=False)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    metadata_json = Column(JSONB, default={})

    # Relationships
    scan = relationship("Scan", back_populates="reports")


class AuditLog(Base):
    """Audit log for all actions."""

    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    scan_id = Column(UUID(as_uuid=True), ForeignKey("scans.id", ondelete="CASCADE"), index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))

    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    agent = Column(String(50))
    action = Column(String(255), nullable=False)
    target = Column(String(500))
    input_data = Column(JSONB)
    output_data = Column(JSONB)
    status = Column(String(50), nullable=False)
    error = Column(Text)
    user_approved = Column(Boolean, default=False)
    execution_time_ms = Column(Integer)

    # Relationships
    scan = relationship("Scan", back_populates="audit_logs")
    user = relationship("User", back_populates="audit_logs")


class SessionMemory(Base):
    """Session memory for scan context."""

    __tablename__ = "session_memory"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    scan_id = Column(UUID(as_uuid=True), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True)
    key = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    # Note: embedding VECTOR(768) requires pgvector extension - will be added in migration
    metadata_json = Column(JSONB, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    scan = relationship("Scan", back_populates="session_memory")
