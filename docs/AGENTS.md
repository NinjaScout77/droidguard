# DroidGuard AI v2.0 - Agent Specifications

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: ARCHITECTURE.md
```

---

## 1. AGENT BASE CLASS

### 1.1 Implementation Specification

```python
# File: backend/app/agents/base.py

from abc import ABC, abstractmethod
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from uuid import UUID, uuid4
from datetime import datetime

class AgentType(str, Enum):
    RECON = "recon"
    ATTACK = "attack"
    EXPLOIT = "exploit"
    REPORT = "report"

class AgentStatus(str, Enum):
    IDLE = "idle"
    INITIALIZING = "initializing"
    RUNNING = "running"
    WAITING_USER = "waiting_user"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class AgentConfig:
    """Configuration for agent behavior."""
    autonomy_level: int = 2  # 0-3
    max_retries: int = 3
    timeout_seconds: int = 300
    rate_limit_per_minute: int = 60

@dataclass
class Task:
    """A unit of work for an agent."""
    id: UUID = field(default_factory=uuid4)
    type: str = ""
    description: str = ""
    input_data: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class TaskResult:
    """Result of a task execution."""
    task_id: UUID
    success: bool
    output_data: Dict[str, Any]
    error: Optional[str] = None
    execution_time_ms: int = 0

@dataclass
class Handoff:
    """Handoff context between agents."""
    id: UUID = field(default_factory=uuid4)
    from_agent: AgentType
    to_agent: AgentType
    scan_id: UUID
    priority: str = "medium"  # high, medium, low
    context: Dict[str, Any] = field(default_factory=dict)
    findings: List[Any] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    confidence: float = 0.5
    reasoning: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

class BaseAgent(ABC):
    """Abstract base class for all agents."""
    
    def __init__(
        self,
        agent_type: AgentType,
        scan_id: UUID,
        config: AgentConfig,
        llm_client: "LLMClient",
        memory_manager: "MemoryManager",
        tool_router: "ToolRouter",
        event_emitter: "EventEmitter"
    ):
        self.agent_id = uuid4()
        self.agent_type = agent_type
        self.scan_id = scan_id
        self.config = config
        self.llm = llm_client
        self.memory = memory_manager
        self.tools = tool_router
        self.events = event_emitter
        
        self.status = AgentStatus.IDLE
        self.current_task: Optional[Task] = None
        self.completed_tasks: List[UUID] = []
        self.start_time: Optional[datetime] = None
    
    async def initialize(self, initial_context: Dict[str, Any]) -> None:
        """Initialize agent with scan context."""
        self.status = AgentStatus.INITIALIZING
        await self.events.emit("agent_initialized", {
            "agent_id": str(self.agent_id),
            "agent_type": self.agent_type.value,
            "scan_id": str(self.scan_id)
        })
        await self._on_initialize(initial_context)
        self.status = AgentStatus.IDLE
    
    @abstractmethod
    async def _on_initialize(self, context: Dict[str, Any]) -> None:
        """Agent-specific initialization logic."""
        pass
    
    async def execute(self) -> "AgentResult":
        """Main execution loop."""
        self.status = AgentStatus.RUNNING
        self.start_time = datetime.utcnow()
        
        try:
            result = await self._execute()
            self.status = AgentStatus.COMPLETED
            return result
        except Exception as e:
            self.status = AgentStatus.FAILED
            await self.events.emit("agent_failed", {
                "agent_id": str(self.agent_id),
                "error": str(e)
            })
            raise
    
    @abstractmethod
    async def _execute(self) -> "AgentResult":
        """Agent-specific execution logic."""
        pass
    
    async def handle_handoff(self, handoff: Handoff) -> None:
        """Process incoming handoff from another agent."""
        await self.memory.store_handoff(handoff)
        await self._on_handoff(handoff)
    
    @abstractmethod
    async def _on_handoff(self, handoff: Handoff) -> None:
        """Agent-specific handoff handling."""
        pass
    
    async def create_handoff(self, to_agent: AgentType, context: Dict) -> Handoff:
        """Create handoff to another agent."""
        handoff = Handoff(
            from_agent=self.agent_type,
            to_agent=to_agent,
            scan_id=self.scan_id,
            context=context,
            findings=await self.memory.get_findings(),
            confidence=await self._calculate_confidence(),
            reasoning=await self._generate_reasoning()
        )
        await self.events.emit("handoff_created", handoff.__dict__)
        return handoff
    
    @abstractmethod
    async def _calculate_confidence(self) -> float:
        """Calculate confidence in current findings."""
        pass
    
    @abstractmethod
    async def _generate_reasoning(self) -> str:
        """Generate reasoning for handoff."""
        pass
    
    async def pause(self) -> None:
        """Pause agent execution."""
        self.status = AgentStatus.PAUSED
        await self.memory.checkpoint()
    
    async def resume(self) -> None:
        """Resume agent execution."""
        self.status = AgentStatus.RUNNING
    
    async def request_user_decision(self, decision_type: str, data: Dict) -> Dict:
        """Request user decision (blocks until response)."""
        self.status = AgentStatus.WAITING_USER
        await self.events.emit("user_decision_required", {
            "agent_id": str(self.agent_id),
            "decision_type": decision_type,
            "data": data
        })
        # This will be unblocked by external user response
        response = await self.events.wait_for("user_decision_response")
        self.status = AgentStatus.RUNNING
        return response

@dataclass
class AgentResult:
    """Result of agent execution."""
    agent_id: UUID
    agent_type: AgentType
    scan_id: UUID
    status: AgentStatus
    findings: List[Any]
    handoff: Optional[Handoff]
    metrics: Dict[str, Any]
    execution_time_seconds: float
```

---

## 2. RECON AGENT

### 2.1 Purpose
Analyze APK to build comprehensive attack surface document.

### 2.2 Inputs
| Input | Type | Required | Description |
|-------|------|----------|-------------|
| apk_path | str | Yes | Path to APK file |
| build_type | str | Yes | dev/staging/prod/custom |
| categories | List[str] | Yes | Categories to test |
| api_testing_enabled | bool | Yes | Include API discovery |
| binary_analysis_enabled | bool | Yes | Analyze .so files |

### 2.3 Outputs
| Output | Type | Description |
|--------|------|-------------|
| attack_surface | AttackSurfaceDocument | Complete attack surface |
| technologies | List[Technology] | Detected technologies |
| api_endpoints | List[APIEndpoint] | Discovered API endpoints |
| handoff | Handoff | Context for Attack Agent |

### 2.4 Implementation

```python
# File: backend/app/agents/recon.py

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from .base import BaseAgent, AgentType, AgentResult, Task, Handoff

@dataclass
class ExportedComponent:
    """Represents an exported Android component."""
    type: str  # activity, service, receiver, provider
    name: str
    intent_filters: List[Dict]
    permissions: List[str]
    risk_level: str  # critical, high, medium, low, info
    attack_vectors: List[str]

@dataclass
class Technology:
    """Detected technology/framework."""
    name: str
    version: Optional[str]
    category: str  # framework, library, backend, etc.
    security_implications: List[str]

@dataclass 
class APIEndpoint:
    """Discovered API endpoint."""
    url: str
    method: str
    parameters: List[Dict]
    auth_required: bool
    source: str  # Where it was found

@dataclass
class AttackSurfaceDocument:
    """Complete attack surface analysis."""
    package_name: str
    version_name: str
    version_code: int
    min_sdk: int
    target_sdk: int
    
    # Manifest analysis
    exported_components: List[ExportedComponent]
    permissions: List[str]
    dangerous_permissions: List[str]
    deep_links: List[Dict]
    
    # Code analysis
    technologies: List[Technology]
    hardcoded_secrets: List[Dict]
    api_endpoints: List[APIEndpoint]
    
    # Binary analysis (if enabled)
    native_libraries: List[Dict]
    native_symbols: List[Dict]
    
    # Priority targets
    high_value_targets: List[Dict]
    attack_vectors: List[Dict]
    
    # Recommendations
    suggested_tests: List[str]
    skip_tests: List[str]

class ReconAgent(BaseAgent):
    """Agent for reconnaissance and attack surface mapping."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(AgentType.RECON, *args, **kwargs)
        self.attack_surface: Optional[AttackSurfaceDocument] = None
    
    async def _on_initialize(self, context: Dict[str, Any]) -> None:
        """Initialize with APK and settings."""
        self.apk_path = context["apk_path"]
        self.build_type = context["build_type"]
        self.categories = context["categories"]
        self.api_testing = context.get("api_testing_enabled", True)
        self.binary_analysis = context.get("binary_analysis_enabled", False)
    
    async def _execute(self) -> AgentResult:
        """Execute reconnaissance."""
        
        # Task 1: Extract APK
        await self._emit_progress("Extracting APK...")
        extracted_path = await self._extract_apk()
        
        # Task 2: Analyze manifest
        await self._emit_progress("Analyzing manifest...")
        manifest_analysis = await self._analyze_manifest(extracted_path)
        
        # Task 3: Static analysis with MobSF
        await self._emit_progress("Running static analysis...")
        static_analysis = await self._run_static_analysis()
        
        # Task 4: Decompile and analyze code
        await self._emit_progress("Decompiling code...")
        code_analysis = await self._analyze_code(extracted_path)
        
        # Task 5: Technology fingerprinting
        await self._emit_progress("Fingerprinting technologies...")
        technologies = await self._fingerprint_technologies(code_analysis)
        
        # Task 6: Discover API endpoints
        if self.api_testing:
            await self._emit_progress("Discovering API endpoints...")
            api_endpoints = await self._discover_apis(code_analysis)
        else:
            api_endpoints = []
        
        # Task 7: Analyze native binaries
        if self.binary_analysis:
            await self._emit_progress("Analyzing native libraries...")
            binary_analysis = await self._analyze_binaries(extracted_path)
        else:
            binary_analysis = {"native_libraries": [], "native_symbols": []}
        
        # Task 8: Build attack surface document
        await self._emit_progress("Building attack surface...")
        self.attack_surface = await self._build_attack_surface(
            manifest_analysis,
            static_analysis,
            code_analysis,
            technologies,
            api_endpoints,
            binary_analysis
        )
        
        # Task 9: Prioritize targets using LLM
        await self._emit_progress("Prioritizing attack vectors...")
        await self._prioritize_targets()
        
        # Create handoff to Attack Agent
        handoff = await self.create_handoff(
            to_agent=AgentType.ATTACK,
            context={
                "attack_surface": self.attack_surface.__dict__,
                "build_type": self.build_type,
                "categories": self.categories
            }
        )
        
        return AgentResult(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            scan_id=self.scan_id,
            status=self.status,
            findings=[],  # Recon doesn't produce findings, just attack surface
            handoff=handoff,
            metrics=await self._collect_metrics(),
            execution_time_seconds=self._get_execution_time()
        )
    
    async def _extract_apk(self) -> str:
        """Extract APK using apktool."""
        result = await self.tools.call(
            tool="apktool-mcp",
            method="decode_apk",
            params={
                "apk_path": self.apk_path,
                "output_dir": f"/tmp/recon_{self.scan_id}"
            }
        )
        return result["output_dir"]
    
    async def _analyze_manifest(self, extracted_path: str) -> Dict:
        """Analyze AndroidManifest.xml."""
        # Get manifest content
        manifest = await self.tools.call(
            tool="apktool-mcp",
            method="get_manifest",
            params={"decoded_dir": extracted_path}
        )
        
        # Use LLM to analyze
        prompt = await self.memory.get_prompt("recon/analyze_manifest")
        analysis = await self.llm.generate(
            prompt.format(manifest_xml=manifest["xml"]),
            response_format="json"
        )
        
        return analysis
    
    async def _run_static_analysis(self) -> Dict:
        """Run MobSF static analysis."""
        # Upload to MobSF
        upload = await self.tools.call(
            tool="mobsf-mcp",
            method="upload",
            params={"file_path": self.apk_path}
        )
        
        # Get scan results
        result = await self.tools.call(
            tool="mobsf-mcp",
            method="scan",
            params={"hash": upload["hash"]}
        )
        
        # Get detailed report
        report = await self.tools.call(
            tool="mobsf-mcp",
            method="report_json",
            params={"hash": upload["hash"]}
        )
        
        return report
    
    async def _analyze_code(self, extracted_path: str) -> Dict:
        """Decompile and analyze Java/Kotlin code."""
        # Use jadx for decompilation
        classes = await self.tools.call(
            tool="jadx-mcp",
            method="list_all_classes",
            params={"apk_path": self.apk_path}
        )
        
        # Search for security-relevant patterns
        patterns = [
            "getSharedPreferences",
            "SQLiteDatabase",
            "WebView",
            "addJavascriptInterface",
            "HttpURLConnection",
            "OkHttpClient",
            "Retrofit",
            "SecretKeySpec",
            "Cipher.getInstance",
            "PendingIntent",
            "ContentProvider",
            "startActivity",
            "sendBroadcast"
        ]
        
        code_findings = {}
        for pattern in patterns:
            results = await self.tools.call(
                tool="jadx-mcp",
                method="search",
                params={"apk_path": self.apk_path, "pattern": pattern}
            )
            code_findings[pattern] = results
        
        return {"classes": classes, "pattern_matches": code_findings}
    
    async def _fingerprint_technologies(self, code_analysis: Dict) -> List[Technology]:
        """Identify technologies and frameworks."""
        prompt = await self.memory.get_prompt("recon/technology_fingerprint")
        
        result = await self.llm.generate(
            prompt.format(
                classes=code_analysis["classes"][:100],  # Limit for context
                patterns=code_analysis["pattern_matches"]
            ),
            response_format="json"
        )
        
        return [Technology(**t) for t in result.get("technologies", [])]
    
    async def _discover_apis(self, code_analysis: Dict) -> List[APIEndpoint]:
        """Discover API endpoints from code."""
        # Search for URL patterns
        url_results = await self.tools.call(
            tool="jadx-mcp",
            method="search",
            params={
                "apk_path": self.apk_path,
                "pattern": r'https?://[^\s"\'<>]+'
            }
        )
        
        # Use LLM to extract and classify endpoints
        prompt = await self.memory.get_prompt("recon/discover_apis")
        result = await self.llm.generate(
            prompt.format(url_matches=url_results),
            response_format="json"
        )
        
        return [APIEndpoint(**e) for e in result.get("endpoints", [])]
    
    async def _analyze_binaries(self, extracted_path: str) -> Dict:
        """Analyze native .so libraries."""
        # List native libraries
        import os
        lib_path = os.path.join(extracted_path, "lib")
        libraries = []
        
        if os.path.exists(lib_path):
            for arch in os.listdir(lib_path):
                arch_path = os.path.join(lib_path, arch)
                if os.path.isdir(arch_path):
                    for lib in os.listdir(arch_path):
                        if lib.endswith(".so"):
                            libraries.append({
                                "name": lib,
                                "arch": arch,
                                "path": os.path.join(arch_path, lib)
                            })
        
        # Analyze with Ghidra if available
        symbols = []
        for lib in libraries[:5]:  # Limit to prevent long analysis
            try:
                result = await self.tools.call(
                    tool="ghidra-mcp",
                    method="list_functions",
                    params={"binary_path": lib["path"]}
                )
                symbols.extend(result.get("functions", []))
            except Exception:
                pass  # Ghidra may not be available
        
        return {"native_libraries": libraries, "native_symbols": symbols}
    
    async def _build_attack_surface(self, *analyses) -> AttackSurfaceDocument:
        """Build comprehensive attack surface document."""
        manifest, static, code, technologies, apis, binary = analyses
        
        # Extract exported components
        exported = []
        for comp_type in ["activities", "services", "receivers", "providers"]:
            for comp in manifest.get(f"exported_{comp_type}", []):
                exported.append(ExportedComponent(
                    type=comp_type[:-1],  # Remove 's'
                    name=comp["name"],
                    intent_filters=comp.get("intent_filters", []),
                    permissions=comp.get("permissions", []),
                    risk_level=comp.get("risk", "medium"),
                    attack_vectors=comp.get("attack_vectors", [])
                ))
        
        return AttackSurfaceDocument(
            package_name=static.get("package_name", ""),
            version_name=static.get("version_name", ""),
            version_code=static.get("version_code", 0),
            min_sdk=static.get("min_sdk", 21),
            target_sdk=static.get("target_sdk", 33),
            exported_components=exported,
            permissions=manifest.get("permissions", []),
            dangerous_permissions=manifest.get("dangerous_permissions", []),
            deep_links=manifest.get("deep_links", []),
            technologies=technologies,
            hardcoded_secrets=static.get("secrets", []),
            api_endpoints=apis,
            native_libraries=binary.get("native_libraries", []),
            native_symbols=binary.get("native_symbols", []),
            high_value_targets=[],  # Filled by _prioritize_targets
            attack_vectors=[],
            suggested_tests=[],
            skip_tests=[]
        )
    
    async def _prioritize_targets(self) -> None:
        """Use LLM to prioritize attack targets."""
        prompt = await self.memory.get_prompt("recon/prioritize_targets")
        
        # Compress attack surface for context
        compressed = await self.memory.compress(self.attack_surface.__dict__)
        
        result = await self.llm.generate(
            prompt.format(
                attack_surface=compressed,
                build_type=self.build_type,
                categories=self.categories
            ),
            response_format="json"
        )
        
        self.attack_surface.high_value_targets = result.get("high_value_targets", [])
        self.attack_surface.attack_vectors = result.get("attack_vectors", [])
        self.attack_surface.suggested_tests = result.get("suggested_tests", [])
        self.attack_surface.skip_tests = result.get("skip_tests", [])
    
    async def _on_handoff(self, handoff: Handoff) -> None:
        """Recon agent doesn't receive handoffs."""
        pass
    
    async def _calculate_confidence(self) -> float:
        """Calculate confidence based on analysis completeness."""
        score = 0.0
        if self.attack_surface:
            if self.attack_surface.exported_components:
                score += 0.2
            if self.attack_surface.technologies:
                score += 0.2
            if self.attack_surface.api_endpoints:
                score += 0.2
            if self.attack_surface.high_value_targets:
                score += 0.2
            if self.attack_surface.hardcoded_secrets:
                score += 0.2
        return score
    
    async def _generate_reasoning(self) -> str:
        """Generate reasoning for handoff."""
        return f"""
        Completed reconnaissance of {self.attack_surface.package_name}.
        Found {len(self.attack_surface.exported_components)} exported components.
        Identified {len(self.attack_surface.high_value_targets)} high-value targets.
        Discovered {len(self.attack_surface.api_endpoints)} API endpoints.
        Recommended {len(self.attack_surface.suggested_tests)} specific tests.
        """
    
    async def _emit_progress(self, message: str) -> None:
        """Emit progress event."""
        await self.events.emit("agent_progress", {
            "agent_id": str(self.agent_id),
            "message": message
        })
    
    async def _collect_metrics(self) -> Dict:
        """Collect execution metrics."""
        return {
            "components_analyzed": len(self.attack_surface.exported_components) if self.attack_surface else 0,
            "apis_discovered": len(self.attack_surface.api_endpoints) if self.attack_surface else 0,
            "technologies_identified": len(self.attack_surface.technologies) if self.attack_surface else 0
        }
    
    def _get_execution_time(self) -> float:
        """Get execution time in seconds."""
        if self.start_time:
            return (datetime.utcnow() - self.start_time).total_seconds()
        return 0.0
```

---

## 3. ATTACK AGENT

### 3.1 Purpose
Execute detection tests and assess vulnerability exploitability.

### 3.2 Inputs
| Input | Type | Required | Description |
|-------|------|----------|-------------|
| attack_surface | AttackSurfaceDocument | Yes | From Recon Agent |
| categories | List[str] | Yes | Categories to test |
| build_type | str | Yes | Build configuration |

### 3.3 Outputs
| Output | Type | Description |
|--------|------|-------------|
| findings | List[Finding] | All detected vulnerabilities |
| exploitability_map | Dict | Exploitability assessment |
| handoff | Handoff | Context for user gate |

### 3.4 Implementation Outline

```python
# File: backend/app/agents/attack.py

class AttackAgent(BaseAgent):
    """Agent for vulnerability detection."""
    
    PREDEFINED_TESTS = {
        "STORAGE": [
            {"id": "STORAGE-001", "name": "SharedPreferences Sensitive Data", "tier": 2},
            {"id": "STORAGE-002", "name": "SQLite Unencrypted Data", "tier": 2},
            {"id": "STORAGE-003", "name": "External Storage Exposure", "tier": 2},
            {"id": "STORAGE-004", "name": "Clipboard Leakage", "tier": 1},
            {"id": "STORAGE-005", "name": "Keyboard Cache", "tier": 1},
            {"id": "STORAGE-006", "name": "Backup Enabled", "tier": 2},
            {"id": "STORAGE-007", "name": "Sensitive Logging", "tier": 2},
            {"id": "STORAGE-008", "name": "WebView Cache", "tier": 1},
        ],
        "PLATFORM": [
            {"id": "PLATFORM-001", "name": "Exported Activities", "tier": 2},
            {"id": "PLATFORM-002", "name": "Exported Services", "tier": 2},
            {"id": "PLATFORM-003", "name": "Exported Receivers", "tier": 2},
            {"id": "PLATFORM-004", "name": "Content Provider Injection", "tier": 3},
            {"id": "PLATFORM-005", "name": "Deep Link Validation", "tier": 2},
            {"id": "PLATFORM-006", "name": "WebView JS Interface", "tier": 3},
            {"id": "PLATFORM-007", "name": "Pending Intent", "tier": 2},
            {"id": "PLATFORM-008", "name": "Dangerous Permissions", "tier": 0},
        ],
        "NETWORK": [
            {"id": "NETWORK-001", "name": "Cleartext Traffic", "tier": 2},
            {"id": "NETWORK-002", "name": "Certificate Pinning", "tier": 2},
            {"id": "NETWORK-003", "name": "Custom TrustManager", "tier": 2},
            {"id": "NETWORK-004", "name": "Hostname Verification", "tier": 2},
            {"id": "NETWORK-005", "name": "WebSocket Security", "tier": 2},
            {"id": "NETWORK-006", "name": "API Key Exposure", "tier": 2},
        ],
        "CRYPTO": [
            {"id": "CRYPTO-001", "name": "Hardcoded Keys", "tier": 3},
            {"id": "CRYPTO-002", "name": "Weak Algorithms", "tier": 2},
            {"id": "CRYPTO-003", "name": "ECB Mode", "tier": 2},
            {"id": "CRYPTO-004", "name": "Static IV", "tier": 2},
            {"id": "CRYPTO-005", "name": "Insecure PRNG", "tier": 2},
            {"id": "CRYPTO-006", "name": "Key Derivation", "tier": 2},
        ],
        "AUTH": [
            {"id": "AUTH-001", "name": "Biometric Bypass", "tier": 2},
            {"id": "AUTH-002", "name": "Local Auth Bypass", "tier": 2},
            {"id": "AUTH-003", "name": "Session Tokens", "tier": 2},
            {"id": "AUTH-004", "name": "Session Timeout", "tier": 1},
            {"id": "AUTH-005", "name": "Logout Implementation", "tier": 1},
            {"id": "AUTH-006", "name": "Password Policy", "tier": 0},
        ],
        "CODE": [
            {"id": "CODE-001", "name": "Debug Mode", "tier": 0},
            {"id": "CODE-002", "name": "Obfuscation", "tier": 0},
            {"id": "CODE-003", "name": "Debug Logging", "tier": 2},
            {"id": "CODE-004", "name": "Stack Traces", "tier": 1},
            {"id": "CODE-005", "name": "Third-party Vulns", "tier": 0},
            {"id": "CODE-006", "name": "Unsafe Reflection", "tier": 2},
        ],
        "RESILIENCE": [
            {"id": "RESILIENCE-001", "name": "Root Detection", "tier": 2},
            {"id": "RESILIENCE-002", "name": "Emulator Detection", "tier": 2},
            {"id": "RESILIENCE-003", "name": "Debugger Detection", "tier": 2},
            {"id": "RESILIENCE-004", "name": "Integrity Checks", "tier": 2},
            {"id": "RESILIENCE-005", "name": "Hooking Detection", "tier": 2},
            {"id": "RESILIENCE-006", "name": "Reverse Engineering Protection", "tier": 0},
        ],
        "API": [
            {"id": "API-001", "name": "Authentication Bypass", "tier": 3},
            {"id": "API-002", "name": "Authorization Flaws", "tier": 3},
            {"id": "API-003", "name": "Rate Limiting", "tier": 1},
            {"id": "API-004", "name": "Input Validation", "tier": 2},
            {"id": "API-005", "name": "SQL Injection", "tier": 3},
            {"id": "API-006", "name": "IDOR", "tier": 3},
            {"id": "API-007", "name": "Mass Assignment", "tier": 2},
            {"id": "API-008", "name": "Sensitive Data Exposure", "tier": 2},
            {"id": "API-009", "name": "CORS Misconfiguration", "tier": 2},
            {"id": "API-010", "name": "JWT Vulnerabilities", "tier": 3},
        ],
    }
    
    async def _execute(self) -> AgentResult:
        """Execute attack detection."""
        findings = []
        
        # Get tests to run
        tests_to_run = await self._get_tests_to_run()
        
        total_tests = len(tests_to_run)
        for i, test in enumerate(tests_to_run):
            progress = int((i / total_tests) * 100)
            await self._emit_progress(f"Running {test['name']} ({progress}%)")
            
            # Run predefined test
            result = await self._run_test(test)
            if result:
                findings.extend(result)
            
            # Check for dynamic tests based on result
            dynamic_tests = await self._generate_dynamic_tests(test, result)
            for dyn_test in dynamic_tests:
                dyn_result = await self._run_test(dyn_test)
                if dyn_result:
                    findings.extend(dyn_result)
        
        # Assess exploitability for each finding
        await self._emit_progress("Assessing exploitability...")
        for finding in findings:
            finding.exploitability = await self._assess_exploitability(finding)
        
        # Store findings in memory
        await self.memory.store_findings(findings)
        
        # Create handoff (goes to USER GATE, not directly to exploit)
        handoff = await self.create_handoff(
            to_agent=AgentType.EXPLOIT,
            context={
                "findings": [f.__dict__ for f in findings],
                "requires_user_approval": True
            }
        )
        
        return AgentResult(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            scan_id=self.scan_id,
            status=self.status,
            findings=findings,
            handoff=handoff,
            metrics=await self._collect_metrics(),
            execution_time_seconds=self._get_execution_time()
        )
    
    async def _get_tests_to_run(self) -> List[Dict]:
        """Get list of tests based on categories and build type."""
        tests = []
        
        # Get build config
        build_config = BUILD_CONFIGS.get(self.build_type, {})
        skip_tests = build_config.get("skip_tests", [])
        
        for category in self.categories:
            if category in self.PREDEFINED_TESTS:
                for test in self.PREDEFINED_TESTS[category]:
                    if test["id"] not in skip_tests:
                        tests.append(test)
        
        # Add suggested tests from attack surface
        for suggested in self.attack_surface.suggested_tests:
            tests.append({"id": f"DYN-{len(tests)}", "name": suggested, "tier": 1})
        
        return tests
    
    async def _generate_dynamic_tests(self, test: Dict, result: List) -> List[Dict]:
        """Generate context-aware tests based on findings."""
        if not result:
            return []
        
        prompt = await self.memory.get_prompt("attack/generate_dynamic_tests")
        
        response = await self.llm.generate(
            prompt.format(
                test=test,
                result=result,
                attack_surface=self.attack_surface_summary
            ),
            response_format="json"
        )
        
        return response.get("dynamic_tests", [])
    
    async def _assess_exploitability(self, finding: "Finding") -> Dict:
        """Assess if finding is exploitable."""
        prompt = await self.memory.get_prompt("attack/assess_exploitability")
        
        result = await self.llm.generate(
            prompt.format(finding=finding.__dict__),
            response_format="json"
        )
        
        return {
            "exploitable": result.get("exploitable", False),
            "confidence": result.get("confidence", 0.5),
            "tier": result.get("recommended_tier", 0),
            "reasoning": result.get("reasoning", "")
        }
```

---

## 4. EXPLOIT AGENT

### 4.1 Purpose
Generate and execute safe PoCs, create offline guides for advanced exploitation.

### 4.2 Key Principle
**NEVER execute aggressive exploitation. Only Tier 0-2 automated. Tier 3-4 generate guides only.**

### 4.3 Implementation Outline

```python
# File: backend/app/agents/exploit.py

class ExploitAgent(BaseAgent):
    """Agent for safe exploitation and guide generation."""
    
    async def _execute(self) -> AgentResult:
        """Execute exploitation based on user decisions."""
        
        # Get user-approved findings
        approved_findings = await self._get_approved_findings()
        
        exploited_findings = []
        offline_guides = []
        
        for finding in approved_findings:
            user_choice = finding.user_decision  # skip | simple_poc | offline_guide
            
            if user_choice == "skip":
                continue
            
            elif user_choice == "simple_poc":
                # Only for Tier 0-2
                if finding.exploitability["tier"] <= 2:
                    result = await self._execute_simple_poc(finding)
                    if result["success"]:
                        finding.evidence = result["evidence"]
                        finding.poc_code = result["poc_code"]
                        finding.status = "confirmed"
                    exploited_findings.append(finding)
                else:
                    # Tier 3-4 requested as simple - generate guide instead
                    guide = await self._generate_offline_guide(finding)
                    offline_guides.append(guide)
            
            elif user_choice == "offline_guide":
                guide = await self._generate_offline_guide(finding)
                offline_guides.append(guide)
        
        # Create handoff to Report Agent
        handoff = await self.create_handoff(
            to_agent=AgentType.REPORT,
            context={
                "exploited_findings": [f.__dict__ for f in exploited_findings],
                "offline_guides": offline_guides,
                "skipped_findings": [f for f in approved_findings if f.user_decision == "skip"]
            }
        )
        
        return AgentResult(...)
    
    async def _execute_simple_poc(self, finding: "Finding") -> Dict:
        """Execute safe, minimal PoC."""
        
        # Select PoC template based on finding type
        template = await self._get_poc_template(finding)
        
        # Generate PoC code using LLM
        prompt = await self.memory.get_prompt("exploit/generate_simple_poc")
        poc_code = await self.llm.generate(
            prompt.format(
                finding=finding.__dict__,
                template=template,
                constraints="MINIMAL IMPACT ONLY. Extract 1 row max. No data modification."
            )
        )
        
        # Execute on device
        evidence = {}
        
        if "frida" in poc_code.lower():
            # Execute Frida script
            result = await self.tools.call(
                tool="frida-mcp",
                method="inject_script",
                params={
                    "package": self.package_name,
                    "script": poc_code
                }
            )
            evidence["frida_output"] = result
        
        elif "adb" in poc_code.lower():
            # Execute ADB commands
            result = await self.tools.call(
                tool="android-mcp",
                method="execute_adb_command",
                params={"command": poc_code}
            )
            evidence["adb_output"] = result
        
        # Capture screenshot as evidence
        screenshot = await self.tools.call(
            tool="android-mcp",
            method="get_screenshot",
            params={}
        )
        evidence["screenshot"] = screenshot
        
        return {
            "success": True,
            "evidence": evidence,
            "poc_code": poc_code
        }
    
    async def _generate_offline_guide(self, finding: "Finding") -> Dict:
        """Generate detailed offline exploitation guide."""
        
        prompt = await self.memory.get_prompt("exploit/generate_offline_guide")
        
        guide = await self.llm.generate(
            prompt.format(
                finding=finding.__dict__,
                attack_surface=self.attack_surface_summary
            )
        )
        
        return {
            "finding_id": str(finding.id),
            "title": f"Exploitation Guide: {finding.title}",
            "content": guide,
            "warning": "⚠️ ADVANCED EXPLOITATION - Execute manually with caution",
            "prerequisites": await self._extract_prerequisites(guide),
            "steps": await self._extract_steps(guide)
        }
```

---

## 5. REPORT AGENT

### 5.1 Purpose
Generate bug-bounty-ready reports in multiple formats.

### 5.2 Implementation Outline

```python
# File: backend/app/agents/report.py

class ReportAgent(BaseAgent):
    """Agent for report generation."""
    
    SUPPORTED_FORMATS = ["markdown", "pdf", "html", "json", "sarif"]
    
    async def _execute(self) -> AgentResult:
        """Generate reports."""
        
        # Aggregate all findings
        all_findings = await self._aggregate_findings()
        
        # Calculate statistics
        stats = await self._calculate_stats(all_findings)
        
        # Generate walkthroughs for each finding
        for finding in all_findings:
            if not finding.detection_walkthrough:
                finding.detection_walkthrough = await self._generate_detection_walkthrough(finding)
            if not finding.exploitation_walkthrough and finding.status == "confirmed":
                finding.exploitation_walkthrough = await self._generate_exploitation_walkthrough(finding)
            if not finding.remediation:
                finding.remediation = await self._generate_remediation(finding)
        
        # Generate reports in all requested formats
        reports = []
        for format in self.requested_formats:
            report = await self._generate_report(all_findings, stats, format)
            reports.append(report)
        
        return AgentResult(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            scan_id=self.scan_id,
            status=self.status,
            findings=all_findings,
            handoff=None,  # Report is terminal agent
            metrics={"reports_generated": len(reports)},
            execution_time_seconds=self._get_execution_time()
        )
```

---

## 6. AGENT COORDINATION

### 6.1 Mission Control

```python
# File: backend/app/orchestrator/mission_control.py

class MissionControl:
    """Coordinates agent lifecycle and handoffs."""
    
    async def start_scan(self, scan_config: ScanConfig) -> UUID:
        """Start a new scan."""
        scan_id = uuid4()
        
        # Initialize agents
        self.recon = ReconAgent(scan_id=scan_id, ...)
        self.attack = AttackAgent(scan_id=scan_id, ...)
        self.exploit = ExploitAgent(scan_id=scan_id, ...)
        self.report = ReportAgent(scan_id=scan_id, ...)
        
        # Start recon
        await self.recon.initialize(scan_config.to_context())
        recon_result = await self.recon.execute()
        
        # Handoff to attack
        await self.attack.handle_handoff(recon_result.handoff)
        await self.attack.initialize(recon_result.handoff.context)
        attack_result = await self.attack.execute()
        
        # USER DECISION GATE
        user_decisions = await self._wait_for_user_decisions(attack_result.findings)
        
        # Apply user decisions and continue to exploit
        await self.exploit.handle_handoff(attack_result.handoff)
        await self.exploit.initialize({
            **attack_result.handoff.context,
            "user_decisions": user_decisions
        })
        exploit_result = await self.exploit.execute()
        
        # Generate reports
        await self.report.handle_handoff(exploit_result.handoff)
        await self.report.initialize(exploit_result.handoff.context)
        report_result = await self.report.execute()
        
        return scan_id
    
    async def _wait_for_user_decisions(self, findings: List) -> Dict:
        """Wait for user to decide on each finding."""
        # Emit event to UI
        await self.events.emit("user_decision_required", {
            "findings": [f.to_decision_view() for f in findings]
        })
        
        # Wait for response (with timeout)
        response = await self.events.wait_for(
            "user_decision_response",
            timeout=3600  # 1 hour
        )
        
        return response["decisions"]
```
