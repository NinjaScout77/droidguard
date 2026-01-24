# DroidGuard AI v2.0 - Database Schema

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: ARCHITECTURE.md
```

---

## 1. POSTGRESQL CONFIGURATION

### Version: PostgreSQL 16

### Connection String
```
postgresql+asyncpg://droidguard:${DB_PASSWORD}@localhost:5432/droidguard
```

---

## 2. COMPLETE SQL SCHEMA

```sql
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enums
CREATE TYPE user_role AS ENUM ('admin', 'member');
CREATE TYPE scan_status AS ENUM ('pending', 'running', 'paused', 'waiting_user', 'completed', 'failed');
CREATE TYPE finding_severity AS ENUM ('critical', 'high', 'medium', 'low', 'info');
CREATE TYPE finding_status AS ENUM ('open', 'confirmed', 'false_positive', 'fixed');
CREATE TYPE exploit_decision AS ENUM ('skip', 'simple_poc', 'offline_guide');
CREATE TYPE autonomy_level AS ENUM ('manual', 'guided', 'semi_auto', 'full_auto');
CREATE TYPE build_type AS ENUM ('development', 'staging', 'production', 'custom');

-- Teams
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Users
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    name VARCHAR(255),
    team_id UUID REFERENCES teams(id) ON DELETE SET NULL,
    role user_role DEFAULT 'member',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_login TIMESTAMPTZ
);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_team ON users(team_id);

-- Devices
CREATE TABLE devices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    serial VARCHAR(255) UNIQUE NOT NULL,
    model VARCHAR(255),
    android_version VARCHAR(50),
    sdk_version INTEGER,
    is_rooted BOOLEAN DEFAULT FALSE,
    is_emulator BOOLEAN DEFAULT FALSE,
    status VARCHAR(50) DEFAULT 'disconnected',
    last_seen TIMESTAMPTZ,
    metadata_json JSONB DEFAULT '{}'
);

-- APKs
CREATE TABLE apks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    package_name VARCHAR(255) NOT NULL,
    version_name VARCHAR(100),
    version_code INTEGER,
    file_path VARCHAR(500) NOT NULL,
    sha256 VARCHAR(64) UNIQUE NOT NULL,
    file_size INTEGER,
    min_sdk INTEGER,
    target_sdk INTEGER,
    uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    uploaded_at TIMESTAMPTZ DEFAULT NOW(),
    metadata_json JSONB DEFAULT '{}'
);
CREATE INDEX idx_apks_sha256 ON apks(sha256);
CREATE INDEX idx_apks_package ON apks(package_name);

-- Scans
CREATE TABLE scans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    apk_id UUID NOT NULL REFERENCES apks(id) ON DELETE CASCADE,
    device_id UUID NOT NULL REFERENCES devices(id),
    started_by UUID NOT NULL REFERENCES users(id),
    team_id UUID REFERENCES teams(id),
    
    status scan_status DEFAULT 'pending',
    autonomy_level autonomy_level DEFAULT 'semi_auto',
    build_type build_type DEFAULT 'production',
    categories JSONB DEFAULT '[]',
    config JSONB DEFAULT '{}',
    
    progress INTEGER DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
    current_phase VARCHAR(100),
    current_agent VARCHAR(50),
    
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    
    attack_surface JSONB,
    error_message TEXT
);
CREATE INDEX idx_scans_team ON scans(team_id);
CREATE INDEX idx_scans_status ON scans(status);

-- Findings
CREATE TABLE findings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    
    test_id VARCHAR(50) NOT NULL,
    title VARCHAR(500) NOT NULL,
    description TEXT,
    category VARCHAR(100) NOT NULL,
    
    severity finding_severity,
    cvss_score DECIMAL(3,1) CHECK (cvss_score >= 0 AND cvss_score <= 10),
    cvss_vector VARCHAR(100),
    
    affected_component VARCHAR(500),
    affected_file VARCHAR(500),
    affected_line INTEGER,
    
    detection_walkthrough TEXT,
    exploitation_walkthrough TEXT,
    remediation TEXT,
    
    exploitability JSONB,
    user_decision exploit_decision,
    poc_code TEXT,
    evidence JSONB DEFAULT '{}',
    offline_guide TEXT,
    
    tool_sources JSONB DEFAULT '[]',
    confidence INTEGER DEFAULT 50 CHECK (confidence >= 0 AND confidence <= 100),
    status finding_status DEFAULT 'open',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_findings_scan ON findings(scan_id);
CREATE INDEX idx_findings_severity ON findings(severity);
CREATE INDEX idx_findings_category ON findings(category);

-- Reports
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    format VARCHAR(50) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    metadata_json JSONB DEFAULT '{}'
);
CREATE INDEX idx_reports_scan ON reports(scan_id);

-- Audit Logs
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scan_id UUID REFERENCES scans(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    agent VARCHAR(50),
    action VARCHAR(255) NOT NULL,
    target VARCHAR(500),
    input_data JSONB,
    output_data JSONB,
    status VARCHAR(50) NOT NULL,
    error TEXT,
    user_approved BOOLEAN DEFAULT FALSE,
    execution_time_ms INTEGER
);
CREATE INDEX idx_audit_timestamp ON audit_logs(timestamp);
CREATE INDEX idx_audit_scan ON audit_logs(scan_id);

-- Session Memory (for RAG)
CREATE TABLE session_memory (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scan_id UUID NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    key VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(768),  -- For pgvector
    metadata_json JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_session_scan ON session_memory(scan_id);
```

---

## 3. JSONB FIELD STRUCTURES

### scan.config
```json
{
  "exploitation_enabled": true,
  "api_testing_enabled": true,
  "binary_analysis_enabled": false,
  "timeout_per_test": 60,
  "skip_tests": ["RESILIENCE-001"],
  "custom_settings": {}
}
```

### scan.attack_surface
```json
{
  "package_name": "com.example.app",
  "version_name": "1.0.0",
  "exported_components": [
    {"type": "activity", "name": "MainActivity", "risk": "high"}
  ],
  "permissions": ["INTERNET", "CAMERA"],
  "api_endpoints": [
    {"url": "https://api.example.com", "method": "POST"}
  ],
  "high_value_targets": [
    {"component": "PaymentActivity", "reason": "handles financial data"}
  ]
}
```

### finding.exploitability
```json
{
  "exploitable": true,
  "confidence": 0.85,
  "tier": 2,
  "reasoning": "SQL injection confirmed with test payload"
}
```

### finding.evidence
```json
{
  "screenshots": ["/evidence/scan123/finding456/screen1.png"],
  "logs": "logcat output...",
  "frida_output": "hook result...",
  "adb_output": "command result...",
  "traffic": {"request": "...", "response": "..."}
}
```
