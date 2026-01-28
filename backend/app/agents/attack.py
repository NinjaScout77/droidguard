"""Attack agent for vulnerability detection and exploitability assessment."""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import logging

from .base import BaseAgent, AgentType, AgentResult, AgentStatus, Handoff
from ..models.models import FindingSeverity, FindingStatus
from ..rag.query import rag_query_engine
from ..core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class TestCase:
    """Represents a security test case."""

    id: str
    name: str
    category: str
    tier: int  # 0-4: 0=detection, 1=validation, 2=simple_poc, 3-4=manual
    description: str
    steps: List[Dict[str, Any]]
    expected_evidence: List[str]


@dataclass
class Finding:
    """Security finding from testing."""

    id: str
    title: str
    description: str
    severity: str  # critical, high, medium, low, info
    category: str
    test_id: str
    affected_component: str
    evidence: Dict[str, Any]

    # Additional details
    technical_details: Optional[str] = None
    affected_file: Optional[str] = None
    affected_line: Optional[int] = None

    # Exploitation info
    exploitability: Optional[Dict[str, Any]] = None
    cvss_score: Optional[float] = None
    cwe_id: Optional[str] = None
    owasp_category: Optional[str] = None

    # Remediation and references
    remediation: Optional[str] = None
    references: Optional[List[str]] = None

    # Status
    status: str = "detected"

    def to_dict(self) -> Dict[str, Any]:
        """Convert finding to dictionary for serialization.

        Returns:
            Complete finding data with all details
        """
        exploitability_data = self.exploitability or {}
        tier = exploitability_data.get("tier", 0)

        # Determine exploitability string based on tier and confidence
        confidence = exploitability_data.get("confidence", 0.5)
        if tier == 0:
            exploitability_str = "not_exploitable"
        elif tier <= 1 and confidence >= 0.7:
            exploitability_str = "easy"
        elif tier <= 2:
            exploitability_str = "moderate"
        else:
            exploitability_str = "difficult"

        return {
            # Identity
            "id": self.id,
            "test_id": self.test_id,

            # Summary (for list view)
            "title": self.title,
            "severity": self.severity,
            "category": self.category,

            # Full Details (expandable in UI)
            "description": self.description,
            "technical_details": self.technical_details,
            "affected_component": self.affected_component,
            "affected_file": self.affected_file,
            "affected_line": self.affected_line,

            # Evidence (proof it exists)
            "evidence": {
                "code_snippet": self.evidence.get("code_snippet"),
                "log_output": self.evidence.get("log_output"),
                "screenshot_path": self.evidence.get("screenshot_path"),
                "request_response": self.evidence.get("request_response"),
                **{k: v for k, v in self.evidence.items()
                   if k not in ["code_snippet", "log_output", "screenshot_path", "request_response"]}
            },

            # Exploitation Info
            "exploitation_tier": tier,
            "exploitability": exploitability_str,
            "cvss_score": self.cvss_score,
            "cwe_id": self.cwe_id,
            "owasp_category": self.owasp_category,

            # Remediation
            "remediation": self.remediation or "No remediation guidance available.",
            "references": self.references or [],

            # Metadata
            "timestamp": datetime.utcnow().isoformat(),
            "auto_exploitable": tier <= 2,
            "status": self.status
        }


class AttackAgent(BaseAgent):
    """Agent for vulnerability detection and exploitability assessment."""

    # Predefined test cases organized by category
    PREDEFINED_TESTS = {
        "STORAGE": [
            {
                "id": "STORAGE-001",
                "name": "SharedPreferences Sensitive Data",
                "tier": 2,
                "description": "Check if sensitive data is stored in SharedPreferences without encryption"
            },
            {
                "id": "STORAGE-002",
                "name": "SQLite Unencrypted Data",
                "tier": 2,
                "description": "Check if database contains unencrypted sensitive data"
            },
            {
                "id": "STORAGE-003",
                "name": "External Storage Exposure",
                "tier": 2,
                "description": "Check if app writes sensitive data to external storage"
            },
            {
                "id": "STORAGE-004",
                "name": "Clipboard Leakage",
                "tier": 1,
                "description": "Check if app copies sensitive data to clipboard"
            },
            {
                "id": "STORAGE-005",
                "name": "Keyboard Cache",
                "tier": 1,
                "description": "Check if keyboard caching is disabled for sensitive inputs"
            },
            {
                "id": "STORAGE-006",
                "name": "Backup Enabled",
                "tier": 2,
                "description": "Check if allowBackup is enabled exposing data in backups"
            },
            {
                "id": "STORAGE-007",
                "name": "Sensitive Logging",
                "tier": 2,
                "description": "Check if app logs sensitive information"
            },
            {
                "id": "STORAGE-008",
                "name": "WebView Cache",
                "tier": 1,
                "description": "Check if WebView caches sensitive content"
            },
        ],
        "PLATFORM": [
            {
                "id": "PLATFORM-001",
                "name": "Exported Activities",
                "tier": 2,
                "description": "Test exported activities for unauthorized access"
            },
            {
                "id": "PLATFORM-002",
                "name": "Exported Services",
                "tier": 2,
                "description": "Test exported services for unauthorized access"
            },
            {
                "id": "PLATFORM-003",
                "name": "Exported Receivers",
                "tier": 2,
                "description": "Test exported broadcast receivers"
            },
            {
                "id": "PLATFORM-004",
                "name": "Content Provider Injection",
                "tier": 3,
                "description": "Test content providers for SQL injection"
            },
            {
                "id": "PLATFORM-005",
                "name": "Deep Link Validation",
                "tier": 2,
                "description": "Test deep link handling for improper validation"
            },
            {
                "id": "PLATFORM-006",
                "name": "WebView JavaScript Interface",
                "tier": 3,
                "description": "Test WebView JavaScript interfaces for RCE"
            },
            {
                "id": "PLATFORM-007",
                "name": "Pending Intent Hijacking",
                "tier": 2,
                "description": "Check for mutable PendingIntent vulnerabilities"
            },
            {
                "id": "PLATFORM-008",
                "name": "Dangerous Permissions",
                "tier": 0,
                "description": "Enumerate dangerous permissions requested"
            },
        ],
        "NETWORK": [
            {
                "id": "NETWORK-001",
                "name": "Cleartext Traffic",
                "tier": 2,
                "description": "Check if app allows cleartext HTTP traffic"
            },
            {
                "id": "NETWORK-002",
                "name": "Certificate Pinning Bypass",
                "tier": 2,
                "description": "Test certificate pinning implementation"
            },
            {
                "id": "NETWORK-003",
                "name": "Custom TrustManager",
                "tier": 2,
                "description": "Check for insecure custom TrustManager"
            },
            {
                "id": "NETWORK-004",
                "name": "Hostname Verification",
                "tier": 2,
                "description": "Check if hostname verification is disabled"
            },
            {
                "id": "NETWORK-005",
                "name": "WebSocket Security",
                "tier": 2,
                "description": "Test WebSocket connections for security issues"
            },
            {
                "id": "NETWORK-006",
                "name": "API Key Exposure",
                "tier": 2,
                "description": "Check for hardcoded API keys in network code"
            },
        ],
        "CRYPTO": [
            {
                "id": "CRYPTO-001",
                "name": "Hardcoded Encryption Keys",
                "tier": 3,
                "description": "Check for hardcoded cryptographic keys"
            },
            {
                "id": "CRYPTO-002",
                "name": "Weak Algorithms",
                "tier": 2,
                "description": "Check for weak crypto algorithms (DES, MD5, SHA1)"
            },
            {
                "id": "CRYPTO-003",
                "name": "ECB Mode Usage",
                "tier": 2,
                "description": "Check for insecure ECB mode in encryption"
            },
            {
                "id": "CRYPTO-004",
                "name": "Static IV",
                "tier": 2,
                "description": "Check for static initialization vectors"
            },
            {
                "id": "CRYPTO-005",
                "name": "Insecure PRNG",
                "tier": 2,
                "description": "Check for weak random number generation"
            },
            {
                "id": "CRYPTO-006",
                "name": "Key Derivation",
                "tier": 2,
                "description": "Check if proper key derivation functions are used"
            },
        ],
        "AUTH": [
            {
                "id": "AUTH-001",
                "name": "Biometric Bypass",
                "tier": 2,
                "description": "Test biometric authentication for bypass"
            },
            {
                "id": "AUTH-002",
                "name": "Local Auth Bypass",
                "tier": 2,
                "description": "Test local authentication mechanisms"
            },
            {
                "id": "AUTH-003",
                "name": "Session Token Handling",
                "tier": 2,
                "description": "Check session token storage and transmission"
            },
            {
                "id": "AUTH-004",
                "name": "Session Timeout",
                "tier": 1,
                "description": "Check if proper session timeout is implemented"
            },
            {
                "id": "AUTH-005",
                "name": "Logout Implementation",
                "tier": 1,
                "description": "Verify logout clears all session data"
            },
            {
                "id": "AUTH-006",
                "name": "Password Policy",
                "tier": 0,
                "description": "Check password complexity requirements"
            },
        ],
        "CODE": [
            {
                "id": "CODE-001",
                "name": "Debug Mode Enabled",
                "tier": 0,
                "description": "Check if app is debuggable"
            },
            {
                "id": "CODE-002",
                "name": "Code Obfuscation",
                "tier": 0,
                "description": "Check if code is obfuscated"
            },
            {
                "id": "CODE-003",
                "name": "Debug Logging",
                "tier": 2,
                "description": "Check for debug logging in production"
            },
            {
                "id": "CODE-004",
                "name": "Stack Trace Exposure",
                "tier": 1,
                "description": "Check if stack traces are exposed to users"
            },
            {
                "id": "CODE-005",
                "name": "Third-party Library Vulnerabilities",
                "tier": 0,
                "description": "Check for known vulnerabilities in dependencies"
            },
            {
                "id": "CODE-006",
                "name": "Unsafe Reflection",
                "tier": 2,
                "description": "Check for unsafe use of reflection"
            },
        ],
        "RESILIENCE": [
            {
                "id": "RESILIENCE-001",
                "name": "Root Detection Bypass",
                "tier": 2,
                "description": "Test root detection implementation"
            },
            {
                "id": "RESILIENCE-002",
                "name": "Emulator Detection Bypass",
                "tier": 2,
                "description": "Test emulator detection"
            },
            {
                "id": "RESILIENCE-003",
                "name": "Debugger Detection",
                "tier": 2,
                "description": "Test debugger detection mechanisms"
            },
            {
                "id": "RESILIENCE-004",
                "name": "Integrity Checks",
                "tier": 2,
                "description": "Test app integrity verification"
            },
            {
                "id": "RESILIENCE-005",
                "name": "Hooking Detection",
                "tier": 2,
                "description": "Test anti-hooking mechanisms"
            },
            {
                "id": "RESILIENCE-006",
                "name": "Reverse Engineering Protection",
                "tier": 0,
                "description": "Assess overall reverse engineering protections"
            },
        ],
        "API": [
            {
                "id": "API-001",
                "name": "Authentication Bypass",
                "tier": 3,
                "description": "Test API authentication mechanisms"
            },
            {
                "id": "API-002",
                "name": "Authorization Flaws",
                "tier": 3,
                "description": "Test for IDOR and privilege escalation"
            },
            {
                "id": "API-003",
                "name": "Rate Limiting",
                "tier": 1,
                "description": "Check if API has rate limiting"
            },
            {
                "id": "API-004",
                "name": "Input Validation",
                "tier": 2,
                "description": "Test API input validation"
            },
            {
                "id": "API-005",
                "name": "SQL Injection",
                "tier": 3,
                "description": "Test for SQL injection in API endpoints"
            },
            {
                "id": "API-006",
                "name": "IDOR",
                "tier": 3,
                "description": "Test for insecure direct object references"
            },
            {
                "id": "API-007",
                "name": "Mass Assignment",
                "tier": 2,
                "description": "Test for mass assignment vulnerabilities"
            },
            {
                "id": "API-008",
                "name": "Sensitive Data Exposure",
                "tier": 2,
                "description": "Check API responses for sensitive data"
            },
            {
                "id": "API-009",
                "name": "CORS Misconfiguration",
                "tier": 2,
                "description": "Test CORS policy configuration"
            },
            {
                "id": "API-010",
                "name": "JWT Vulnerabilities",
                "tier": 3,
                "description": "Test JWT implementation for weaknesses"
            },
        ],
    }

    # Build type configurations
    BUILD_CONFIGS = {
        "dev": {
            "skip_tests": ["CODE-001", "CODE-002"],  # Debug mode OK in dev
            "adjust_severity": {"CODE-003": "info"}  # Debug logging OK in dev
        },
        "staging": {
            "skip_tests": ["CODE-001"],
            "adjust_severity": {"CODE-003": "low"}
        },
        "production": {
            "skip_tests": [],
            "adjust_severity": {}
        },
        "custom": {
            "skip_tests": [],
            "adjust_severity": {}
        }
    }

    def __init__(self, *args, **kwargs):
        """Initialize attack agent."""
        super().__init__(AgentType.ATTACK, *args, **kwargs)
        self.attack_surface: Optional[Dict] = None
        self.findings: List[Finding] = []
        self.tests_run: int = 0
        self.tests_passed: int = 0

        # RAG integration
        self.rag_enabled = settings.RAG_ENABLED
        self.rag_engine = rag_query_engine if self.rag_enabled else None
        self.rag_initialized = False

    async def _on_initialize(self, context: Dict[str, Any]) -> None:
        """Initialize with attack surface from recon.

        Args:
            context: Initialization context with attack_surface
        """
        self.attack_surface = context.get("attack_surface", {})
        self.build_type = context.get("build_type", "production")
        self.categories = context.get("categories", [])

        # Initialize RAG if enabled
        if self.rag_enabled and self.rag_engine and not self.rag_initialized:
            try:
                await self.rag_engine.initialize()
                self.rag_initialized = True
                logger.info("RAG integration initialized for Attack Agent")
            except Exception as e:
                logger.warning(f"RAG initialization failed, continuing without RAG: {e}")
                self.rag_enabled = False

    async def _execute(self) -> AgentResult:
        """Execute attack detection.

        Returns:
            Agent execution result with findings
        """
        # Get tests to run based on categories and build type
        await self._emit_progress("Preparing test suite...")
        tests_to_run = await self._get_tests_to_run()

        await self._emit_progress(f"Running {len(tests_to_run)} security tests...")

        # Execute predefined tests
        for i, test in enumerate(tests_to_run):
            progress = int((i / len(tests_to_run)) * 100)
            await self._emit_progress(f"[{progress}%] Running {test['name']}...")

            # Run test
            result = await self._run_test(test)
            if result:
                self.findings.extend(result)

            # Generate dynamic tests based on findings
            if result and self.config.autonomy_level >= 2:
                dynamic_tests = await self._generate_dynamic_tests(test, result)
                for dyn_test in dynamic_tests:
                    await self._emit_progress(f"Running dynamic test: {dyn_test['name']}...")
                    dyn_result = await self._run_test(dyn_test)
                    if dyn_result:
                        self.findings.extend(dyn_result)

        # Deduplicate findings
        await self._emit_progress("Deduplicating findings...")
        self.findings = await self._deduplicate_findings(self.findings)

        # Assess exploitability for each finding
        await self._emit_progress("Assessing exploitability...")
        for finding in self.findings:
            finding.exploitability = await self._assess_exploitability(finding)

        # Query RAG for potentially missing tests
        missing_tests = []
        if self.rag_enabled:
            await self._emit_progress("Checking for missing test coverage...")
            missing_tests = await self._query_missing_tests_rag()
            if missing_tests:
                logger.info(f"RAG identified {len(missing_tests)} potentially missing test areas: {', '.join(missing_tests[:3])}")

        # Store findings in memory
        await self.memory.store_findings(self.findings)

        # Create handoff to user decision gate (NOT directly to exploit)
        handoff = await self.create_handoff(
            to_agent=AgentType.EXPLOIT,  # Will be intercepted by decision gate
            context={
                "findings": [self._serialize_finding(f) for f in self.findings],
                "requires_user_approval": True,
                "build_type": self.build_type,
                "rag_enabled": self.rag_enabled,
                "suggested_additional_tests": missing_tests if missing_tests else []
            }
        )

        return AgentResult(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            scan_id=self.scan_id,
            status=self.status,
            findings=self.findings,
            handoff=handoff,
            metrics=await self._collect_metrics(),
            execution_time_seconds=self._get_execution_time()
        )

    async def _get_tests_to_run(self) -> List[Dict]:
        """Get list of tests based on categories and build type.

        Returns:
            List of test definitions
        """
        tests = []

        # Get build configuration
        build_config = self.BUILD_CONFIGS.get(self.build_type, {})
        skip_tests = build_config.get("skip_tests", [])

        # Add predefined tests for selected categories
        for category in self.categories:
            if category in self.PREDEFINED_TESTS:
                for test in self.PREDEFINED_TESTS[category]:
                    if test["id"] not in skip_tests:
                        tests.append(test)

        # Add suggested tests from attack surface
        suggested = self.attack_surface.get("suggested_tests", [])
        for i, test_name in enumerate(suggested):
            if test_name not in [t["id"] for t in tests]:
                tests.append({
                    "id": f"DYN-{i:03d}",
                    "name": test_name,
                    "tier": 1,
                    "category": "SUGGESTED",
                    "description": f"Suggested test: {test_name}"
                })

        return tests

    async def _run_test(self, test: Dict) -> List[Finding]:
        """Run a single security test.

        Args:
            test: Test definition

        Returns:
            List of findings (empty if test passed)
        """
        self.tests_run += 1

        test_id = test["id"]
        category = test.get("category", "UNKNOWN")

        # Route to appropriate test executor based on category
        findings = []
        if category == "STORAGE":
            findings = await self._test_storage(test)
        elif category == "PLATFORM":
            findings = await self._test_platform(test)
        elif category == "NETWORK":
            findings = await self._test_network(test)
        elif category == "CRYPTO":
            findings = await self._test_crypto(test)
        elif category == "AUTH":
            findings = await self._test_auth(test)
        elif category == "CODE":
            findings = await self._test_code(test)
        elif category == "RESILIENCE":
            findings = await self._test_resilience(test)
        elif category == "API":
            findings = await self._test_api(test)
        else:
            # Generic test execution
            findings = await self._test_generic(test)

        # Enhance findings with RAG and emit events
        for finding in findings:
            # Enhance with RAG (if enabled)
            if self.rag_enabled:
                rag_enhancement = await self._enhance_finding_with_rag(finding)
                # Store RAG enhancement in evidence for later use
                if rag_enhancement.get("rag_enabled"):
                    if "rag_context" not in finding.evidence:
                        finding.evidence["rag_context"] = rag_enhancement

            # Emit finding.discovered event
            await self._emit_finding_discovered(finding)

        return findings

    async def _emit_finding_discovered(self, finding: Finding) -> None:
        """Emit finding.discovered event with complete details.

        Args:
            finding: Finding that was discovered
        """
        await self.events.emit("finding.discovered", {
            "scan_id": str(self.scan_id),
            "finding": finding.to_dict()
        })

    async def _test_storage(self, test: Dict) -> List[Finding]:
        """Execute storage-related security test.

        Args:
            test: Test definition

        Returns:
            List of findings
        """
        findings = []
        test_id = test["id"]

        if test_id == "STORAGE-001":  # SharedPreferences
            # Check for sensitive data in SharedPreferences
            result = await self.tools.call(
                tool="android-mcp",
                method="execute_adb_command",
                params={
                    "command": f"shell run-as {self.attack_surface.get('package_name')} cat shared_prefs/*.xml"
                }
            )
            # Analyze output for sensitive patterns
            output = result.get("output", "")
            if self._contains_sensitive_data(output):
                findings.append(Finding(
                    id=f"{test_id}-001",
                    title="Sensitive Data in SharedPreferences",
                    description="Application stores sensitive data in unencrypted SharedPreferences files",
                    severity="high",
                    category="STORAGE",
                    test_id=test_id,
                    affected_component="SharedPreferences",
                    technical_details="SharedPreferences files are stored as XML in the app's private directory (/data/data/{package}/shared_prefs/). Without encryption, sensitive data can be extracted if device is rooted or backup is enabled.",
                    affected_file="shared_prefs/*.xml",
                    evidence={
                        "log_output": output[:500],
                        "code_snippet": "SharedPreferences prefs = getSharedPreferences(\"app_prefs\", MODE_PRIVATE);\nprefs.edit().putString(\"sensitive_data\", value).apply();"
                    },
                    cwe_id="CWE-312",
                    owasp_category="M2:2024-Inadequate Supply Chain Security",
                    cvss_score=7.5,
                    remediation="Use EncryptedSharedPreferences from androidx.security.crypto library to encrypt SharedPreferences data. Example:\n\nEncryptedSharedPreferences.create(\n    \"secure_prefs\",\n    MasterKeys.getOrCreate(MasterKeys.AES256_GCM_SPEC),\n    context,\n    EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,\n    EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM\n);",
                    references=[
                        "https://developer.android.com/topic/security/data",
                        "https://github.com/OWASP/owasp-mastg/blob/master/Document/0x05d-Testing-Data-Storage.md",
                        "https://cwe.mitre.org/data/definitions/312.html"
                    ]
                ))

        elif test_id == "STORAGE-006":  # Backup enabled
            # Check manifest for allowBackup
            if self.attack_surface.get("backup_enabled", False):
                findings.append(Finding(
                    id=f"{test_id}-001",
                    title="Backup Enabled Without Exclusions",
                    description="android:allowBackup is enabled, allowing sensitive data to be backed up to cloud services",
                    severity="medium",
                    category="STORAGE",
                    test_id=test_id,
                    affected_component="AndroidManifest.xml",
                    technical_details="When allowBackup is true, Android's backup service can backup app data to Google Drive or other cloud services. This data can be restored on another device, potentially exposing sensitive information.",
                    affected_file="AndroidManifest.xml",
                    evidence={
                        "code_snippet": "<application\n    android:allowBackup=\"true\"\n    ...>",
                        "log_output": "Manifest analysis: allowBackup=true with no backup rules defined"
                    },
                    cwe_id="CWE-200",
                    owasp_category="M2:2024-Inadequate Supply Chain Security",
                    cvss_score=5.3,
                    remediation="Either disable backups completely with android:allowBackup=\"false\" or use android:fullBackupContent to specify backup rules:\n\n<application\n    android:allowBackup=\"true\"\n    android:fullBackupContent=\"@xml/backup_rules\"\n    ...>\n\nIn res/xml/backup_rules.xml, exclude sensitive files:\n<full-backup-content>\n    <exclude domain=\"sharedpref\" path=\"secure_prefs.xml\"/>\n    <exclude domain=\"database\" path=\"sensitive.db\"/>\n</full-backup-content>",
                    references=[
                        "https://developer.android.com/guide/topics/data/autobackup",
                        "https://github.com/OWASP/owasp-mastg/blob/master/Document/0x05d-Testing-Data-Storage.md"
                    ]
                ))

        return findings

    async def _test_platform(self, test: Dict) -> List[Finding]:
        """Execute platform-related security test.

        Args:
            test: Test definition

        Returns:
            List of findings
        """
        findings = []
        test_id = test["id"]

        if test_id == "PLATFORM-001":  # Exported activities
            components = self.attack_surface.get("exported_components", [])
            exported_activities = [c for c in components if c.get("type") == "activity"]

            for activity in exported_activities:
                # Try to launch exported activity
                try:
                    activity_name = activity.get("name", "")
                    package_name = self.attack_surface.get("package_name")
                    result = await self.tools.call(
                        tool="android-mcp",
                        method="execute_adb_command",
                        params={
                            "command": f"shell am start -n {package_name}/{activity_name}"
                        }
                    )
                    output = result.get("output", "")
                    if "Error" not in output:
                        findings.append(Finding(
                            id=f"{test_id}-{len(findings):03d}",
                            title=f"Exported Activity Accessible: {activity_name.split('.')[-1]}",
                            description=f"The activity '{activity_name}' is exported and can be launched by any app without authentication or permission checks",
                            severity=activity.get("risk_level", "medium"),
                            category="PLATFORM",
                            test_id=test_id,
                            affected_component=activity_name,
                            technical_details=f"Exported components can be invoked by any app on the device. If '{activity_name}' handles sensitive operations or displays sensitive data, it should be protected with permissions or android:exported=\"false\".",
                            affected_file="AndroidManifest.xml",
                            evidence={
                                "log_output": output,
                                "code_snippet": f"<activity\n    android:name=\"{activity_name}\"\n    android:exported=\"true\" />",
                                "request_response": {
                                    "command": f"am start -n {package_name}/{activity_name}",
                                    "result": "Activity launched successfully"
                                }
                            },
                            cwe_id="CWE-927",
                            owasp_category="M1:2024-Improper Platform Usage",
                            cvss_score=5.3,
                            remediation=f"If '{activity_name}' doesn't need to be accessible to other apps:\n\n<activity\n    android:name=\"{activity_name}\"\n    android:exported=\"false\" />\n\nIf it must be exported, protect it with a permission:\n\n<permission\n    android:name=\"{package_name}.permission.LAUNCH_ACTIVITY\"\n    android:protectionLevel=\"signature\" />\n\n<activity\n    android:name=\"{activity_name}\"\n    android:exported=\"true\"\n    android:permission=\"{package_name}.permission.LAUNCH_ACTIVITY\" />",
                            references=[
                                "https://developer.android.com/guide/components/activities/intro-activities#ExportingComponents",
                                "https://github.com/OWASP/owasp-mastg/blob/master/Document/0x05h-Testing-Platform-Interaction.md",
                                "https://cwe.mitre.org/data/definitions/927.html"
                            ]
                        ))
                except Exception:
                    pass

        elif test_id == "PLATFORM-008":  # Dangerous permissions
            dangerous_perms = self.attack_surface.get("dangerous_permissions", [])
            if dangerous_perms:
                findings.append(Finding(
                    id=f"{test_id}-001",
                    title=f"Dangerous Permissions Requested",
                    description=f"App requests {len(dangerous_perms)} dangerous permissions that grant access to sensitive user data or device capabilities",
                    severity="info",
                    category="PLATFORM",
                    test_id=test_id,
                    affected_component="AndroidManifest.xml",
                    technical_details=f"Dangerous permissions require explicit user approval and grant access to private user data or control over the device. Permissions requested: {', '.join(dangerous_perms[:5])}{'...' if len(dangerous_perms) > 5 else ''}",
                    affected_file="AndroidManifest.xml",
                    evidence={
                        "permissions": dangerous_perms,
                        "code_snippet": "\n".join([f"<uses-permission android:name=\"{p}\" />" for p in dangerous_perms[:3]])
                    },
                    cwe_id="CWE-250",
                    owasp_category="M1:2024-Improper Platform Usage",
                    cvss_score=3.0,
                    remediation="Review each dangerous permission and ensure it's necessary for app functionality. Remove unused permissions. Use runtime permission requests with clear explanations to users:\n\nif (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA)\n    != PackageManager.PERMISSION_GRANTED) {\n    ActivityCompat.requestPermissions(this,\n        new String[]{Manifest.permission.CAMERA},\n        CAMERA_REQUEST_CODE);\n}",
                    references=[
                        "https://developer.android.com/guide/topics/permissions/overview",
                        "https://developer.android.com/training/permissions/requesting"
                    ]
                ))

        return findings

    async def _test_network(self, test: Dict) -> List[Finding]:
        """Execute network-related tests."""
        findings = []
        # Implementation for network tests
        return findings

    async def _test_crypto(self, test: Dict) -> List[Finding]:
        """Execute cryptography-related tests."""
        findings = []
        # Implementation for crypto tests
        return findings

    async def _test_auth(self, test: Dict) -> List[Finding]:
        """Execute authentication-related tests."""
        findings = []
        # Implementation for auth tests
        return findings

    async def _test_code(self, test: Dict) -> List[Finding]:
        """Execute code quality tests."""
        findings = []
        test_id = test["id"]

        if test_id == "CODE-001":  # Debug mode
            # Check from attack surface
            if self.attack_surface.get("debuggable", False):
                severity = "high" if self.build_type == "production" else "info"
                cvss = 6.5 if self.build_type == "production" else 2.0

                findings.append(Finding(
                    id=f"{test_id}-001",
                    title="Debug Mode Enabled in Production Build",
                    description="The application has android:debuggable=\"true\" set, allowing attackers to attach debuggers and inspect runtime behavior",
                    severity=severity,
                    category="CODE",
                    test_id=test_id,
                    affected_component="AndroidManifest.xml",
                    technical_details="When debuggable is enabled, anyone can attach a debugger (like JDWP) to the running app process, inspect memory, modify variables, and bypass security controls. This is acceptable in development but critical in production builds.",
                    affected_file="AndroidManifest.xml",
                    evidence={
                        "debuggable": True,
                        "code_snippet": "<application\n    android:debuggable=\"true\"\n    ...>",
                        "log_output": f"Build type: {self.build_type}, debuggable flag: true"
                    },
                    cwe_id="CWE-489",
                    owasp_category="M7:2024-Insufficient Binary Protection",
                    cvss_score=cvss,
                    remediation="Ensure android:debuggable=\"false\" in production builds. Use build variants to automatically set this:\n\nbuildTypes {\n    debug {\n        debuggable true\n    }\n    release {\n        debuggable false\n        minifyEnabled true\n        proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'\n    }\n}\n\nVerify with: adb shell dumpsys package {package} | grep -i debuggable",
                    references=[
                        "https://developer.android.com/studio/debug",
                        "https://github.com/OWASP/owasp-mastg/blob/master/Document/0x05j-Testing-Resiliency-Against-Reverse-Engineering.md",
                        "https://cwe.mitre.org/data/definitions/489.html"
                    ]
                ))

        return findings

    async def _test_resilience(self, test: Dict) -> List[Finding]:
        """Execute resilience tests."""
        findings = []
        # Implementation for resilience tests
        return findings

    async def _test_api(self, test: Dict) -> List[Finding]:
        """Execute API security tests."""
        findings = []
        # Implementation for API tests
        return findings

    async def _test_generic(self, test: Dict) -> List[Finding]:
        """Execute generic test."""
        # Placeholder for dynamic/suggested tests
        return []

    def _contains_sensitive_data(self, text: str) -> bool:
        """Check if text contains sensitive data patterns.

        Args:
            text: Text to analyze

        Returns:
            True if sensitive patterns found
        """
        sensitive_patterns = [
            "password", "token", "secret", "api_key", "apikey",
            "auth", "session", "credit_card", "ssn", "private_key"
        ]
        text_lower = text.lower()
        return any(pattern in text_lower for pattern in sensitive_patterns)

    async def _generate_dynamic_tests(self, test: Dict, findings: List[Finding]) -> List[Dict]:
        """Generate context-aware tests based on findings.

        Args:
            test: Original test that produced findings
            findings: Findings from the test

        Returns:
            List of dynamic test definitions
        """
        if not findings or self.config.autonomy_level < 2:
            return []

        # Use LLM to suggest follow-up tests
        prompt_template = await self.memory.get_prompt("attack/generate_dynamic_tests")
        prompt = prompt_template.format(
            test=test,
            result=[self._serialize_finding(f) for f in findings],
            attack_surface=await self.memory.compress(self.attack_surface)
        )

        try:
            result = await self.llm.generate(prompt, response_format="json")
            return result.get("dynamic_tests", [])
        except Exception:
            return []

    async def _assess_exploitability(self, finding: Finding) -> Dict[str, Any]:
        """Assess if finding is exploitable.

        Args:
            finding: Finding to assess

        Returns:
            Exploitability assessment
        """
        # Build context for LLM (include RAG context if available)
        finding_dict = self._serialize_finding(finding)

        # Add RAG context to prompt if available
        rag_context = finding.evidence.get("rag_context", {})
        if rag_context.get("rag_enabled"):
            # Extract key insights from RAG
            similar_reports = rag_context.get("similar_reports", [])
            owasp_guidance = rag_context.get("owasp_guidance", [])

            rag_summary = "Knowledge Base Context:\n"
            if similar_reports:
                rag_summary += f"- Found {len(similar_reports)} similar vulnerabilities in bug bounty reports\n"
                for report in similar_reports[:2]:
                    payload = report.get("payload", {})
                    rag_summary += f"  - {payload.get('title', 'N/A')} (Severity: {payload.get('severity', 'N/A')})\n"

            if owasp_guidance:
                rag_summary += f"- Found {len(owasp_guidance)} relevant OWASP MASTG tests\n"

            finding_dict["rag_context"] = rag_summary
        else:
            finding_dict["rag_context"] = "No RAG context available"

        prompt_template = await self.memory.get_prompt("attack/assess_exploitability")
        prompt = prompt_template.format(finding=finding_dict)

        try:
            result = await self.llm.generate(prompt, response_format="json")
            return {
                "exploitable": result.get("exploitable", False),
                "confidence": result.get("confidence", 0.5),
                "tier": result.get("tier", 0),
                "reasoning": result.get("reasoning", ""),
                "prerequisites": result.get("prerequisites", []),
                "impact_if_exploited": result.get("impact_if_exploited", ""),
                "safe_poc_possible": result.get("safe_poc_possible", False),
                "poc_approach": result.get("poc_approach", ""),
                "evidence_to_collect": result.get("evidence_to_collect", [])
            }
        except Exception:
            # Default conservative assessment
            return {
                "exploitable": False,
                "confidence": 0.0,
                "tier": 0,
                "reasoning": "Exploitability assessment failed",
                "safe_poc_possible": False
            }

    async def _deduplicate_findings(self, findings: List[Finding]) -> List[Finding]:
        """Remove duplicate findings.

        Args:
            findings: List of findings

        Returns:
            Deduplicated list
        """
        seen = set()
        unique = []

        for finding in findings:
            # Create fingerprint based on title + affected_component
            fingerprint = f"{finding.title}:{finding.affected_component}"

            if fingerprint not in seen:
                seen.add(fingerprint)
                unique.append(finding)

        return unique

    async def _on_handoff(self, handoff: Handoff) -> None:
        """Handle handoff from recon agent.

        Args:
            handoff: Handoff from recon
        """
        self.attack_surface = handoff.context.get("attack_surface", {})

    async def _calculate_confidence(self) -> float:
        """Calculate confidence in findings.

        Returns:
            Confidence score
        """
        if not self.findings:
            return 0.0

        # Average confidence from exploitability assessments
        confidences = [
            f.exploitability.get("confidence", 0.5)
            for f in self.findings
            if f.exploitability
        ]

        if not confidences:
            return 0.5

        return sum(confidences) / len(confidences)

    async def _generate_reasoning(self) -> str:
        """Generate reasoning for handoff.

        Returns:
            Reasoning text
        """
        return f"""
        Completed vulnerability detection.
        Executed {self.tests_run} security tests across {len(self.categories)} categories.
        Identified {len(self.findings)} potential vulnerabilities.
        Severity breakdown:
        - Critical: {sum(1 for f in self.findings if f.severity == 'critical')}
        - High: {sum(1 for f in self.findings if f.severity == 'high')}
        - Medium: {sum(1 for f in self.findings if f.severity == 'medium')}
        - Low: {sum(1 for f in self.findings if f.severity == 'low')}

        Awaiting user decision on exploitation approach.
        """

    async def _emit_progress(self, message: str) -> None:
        """Emit progress event.

        Args:
            message: Progress message
        """
        await self.events.emit("agent_progress", {
            "agent_id": str(self.agent_id),
            "agent_type": self.agent_type.value,
            "message": message
        })

    async def _collect_metrics(self) -> Dict:
        """Collect execution metrics.

        Returns:
            Metrics dictionary
        """
        # Count RAG-enhanced findings
        rag_enhanced_count = sum(
            1 for f in self.findings
            if f.evidence.get("rag_context", {}).get("rag_enabled", False)
        )

        return {
            "tests_run": self.tests_run,
            "tests_passed": self.tests_passed,
            "findings_count": len(self.findings),
            "critical_count": sum(1 for f in self.findings if f.severity == "critical"),
            "high_count": sum(1 for f in self.findings if f.severity == "high"),
            "medium_count": sum(1 for f in self.findings if f.severity == "medium"),
            "low_count": sum(1 for f in self.findings if f.severity == "low"),
            "rag_enabled": self.rag_enabled,
            "rag_enhanced_findings": rag_enhanced_count if self.rag_enabled else 0
        }

    async def _enhance_finding_with_rag(self, finding: Finding) -> Dict[str, Any]:
        """Enhance finding with knowledge from RAG.

        Args:
            finding: Finding to enhance

        Returns:
            RAG enhancement data (similar reports, OWASP guidance, Frida scripts)
        """
        if not self.rag_enabled or not self.rag_initialized:
            return {"rag_enabled": False}

        try:
            # Map category to vulnerability type for HackerOne search
            vuln_type_map = {
                "STORAGE": "insecure_data_storage",
                "PLATFORM": "improper_platform_usage",
                "NETWORK": "insecure_communication",
                "CRYPTO": "insufficient_cryptography",
                "AUTH": "insecure_authentication",
                "CODE": "code_quality",
                "RESILIENCE": "insufficient_binary_protection",
                "API": "insecure_api"
            }
            vuln_type = vuln_type_map.get(finding.category, "other")

            # Query RAG for enhancement
            enhancement = await self.rag_engine.enhance_finding(
                finding_title=finding.title,
                finding_description=finding.description,
                vulnerability_type=vuln_type
            )

            logger.info(f"RAG enhanced finding {finding.id} with {len(enhancement.get('similar_reports', []))} similar reports")
            return {
                "rag_enabled": True,
                **enhancement
            }

        except Exception as e:
            logger.warning(f"RAG enhancement failed for finding {finding.id}: {e}")
            return {"rag_enabled": False, "error": str(e)}

    async def _query_missing_tests_rag(self) -> List[str]:
        """Query RAG to identify potentially missing test coverage.

        Returns:
            List of suggested test names/areas
        """
        if not self.rag_enabled or not self.rag_initialized:
            return []

        try:
            # Build query based on what we've tested so far
            tested_categories = ", ".join(self.categories)
            query = f"Android security testing beyond {tested_categories}. What tests might be missing?"

            # Query OWASP knowledge for comprehensive test coverage
            owasp_results = await self.rag_engine.query_owasp_knowledge(
                query=query,
                top_k=5
            )

            # Extract test suggestions from OWASP results
            suggestions = []
            for result in owasp_results:
                payload = result.get("payload", {})
                title = payload.get("title", "")
                category = payload.get("category", "")

                # Check if this category wasn't tested
                if category and category not in self.categories:
                    suggestions.append(f"{title} ({category})")

            logger.info(f"RAG suggested {len(suggestions)} additional test areas")
            return suggestions[:5]  # Limit to top 5 suggestions

        except Exception as e:
            logger.warning(f"RAG query for missing tests failed: {e}")
            return []

    def _serialize_finding(self, finding: Finding) -> Dict[str, Any]:
        """Serialize finding to dictionary with complete details.

        Args:
            finding: Finding to serialize

        Returns:
            Finding as dictionary with all details for WebSocket/API
        """
        return finding.to_dict()
