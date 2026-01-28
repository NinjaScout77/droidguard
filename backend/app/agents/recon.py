"""Reconnaissance agent for attack surface mapping."""

import os
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from datetime import datetime

from .base import BaseAgent, AgentType, AgentResult, AgentStatus, Handoff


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
        """Initialize recon agent."""
        super().__init__(AgentType.RECON, *args, **kwargs)
        self.attack_surface: Optional[AttackSurfaceDocument] = None

    async def _on_initialize(self, context: Dict[str, Any]) -> None:
        """Initialize with APK and settings.

        Args:
            context: Initialization context containing apk_path, build_type, etc.

        Raises:
            ValueError: If APK path is missing or invalid
        """
        # Validate APK path
        apk_path = context.get("apk_path", "")
        if not apk_path:
            raise ValueError("APK path is required but not provided in context")

        if not os.path.exists(apk_path):
            raise ValueError(f"APK file not found at path: {apk_path}")

        self.apk_path = apk_path
        self.build_type = context.get("build_type", "production")
        self.categories = context.get("categories", [])
        self.api_testing = context.get("api_testing_enabled", True)
        self.binary_analysis = context.get("binary_analysis_enabled", False)

    async def _execute(self) -> AgentResult:
        """Execute reconnaissance.

        Returns:
            Agent execution result with attack surface
        """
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
                "attack_surface": self._serialize_attack_surface(),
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
        """Extract APK using apktool.

        Returns:
            Path to extracted directory

        Raises:
            Exception: If extraction fails
        """
        result = await self.tools.call(
            tool="apktool-mcp",
            method="decode_apk",
            params={
                "apk_path": self.apk_path,
                "output_dir": f"/tmp/recon_{self.scan_id}"
            }
        )
        return result.get("output_dir", f"/tmp/recon_{self.scan_id}")

    async def _analyze_manifest(self, extracted_path: str) -> Dict:
        """Analyze AndroidManifest.xml.

        Args:
            extracted_path: Path to extracted APK

        Returns:
            Manifest analysis results
        """
        # Get manifest content
        manifest = await self.tools.call(
            tool="apktool-mcp",
            method="get_manifest",
            params={"project_dir": extracted_path}
        )

        # Use LLM to analyze
        prompt_template = await self.memory.get_prompt("recon/analyze_manifest")
        prompt = prompt_template.format(manifest_xml=manifest.get("content", ""))

        analysis = await self.llm.generate(
            prompt,
            response_format="json"
        )

        # Validate LLM response - return empty dict with defaults if malformed
        if not isinstance(analysis, dict):
            return {
                "exported_components": [],
                "permissions": [],
                "dangerous_permissions": [],
                "deep_links": []
            }

        return analysis

    async def _run_static_analysis(self) -> Dict:
        """Run MobSF static analysis.

        Returns:
            MobSF static analysis report
        """
        # Upload to MobSF
        upload = await self.tools.call(
            tool="mobsf",
            method="upload",
            params={"file_path": self.apk_path}
        )

        # Get scan results
        result = await self.tools.call(
            tool="mobsf",
            method="scan",
            params={"hash": upload.get("hash", "")}
        )

        # Get detailed report
        report = await self.tools.call(
            tool="mobsf",
            method="report_json",
            params={"hash": upload.get("hash", "")}
        )

        return report

    async def _analyze_code(self, extracted_path: str) -> Dict:
        """Decompile and analyze Java/Kotlin code.

        Args:
            extracted_path: Path to extracted APK

        Returns:
            Code analysis results
        """
        # Use jadx for decompilation
        classes_result = await self.tools.call(
            tool="jadx",
            method="list_smali_files",
            params={"project_dir": extracted_path}
        )
        classes = classes_result.get("files", [])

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
            try:
                results = await self.tools.call(
                    tool="semgrep",
                    method="search",
                    params={
                        "pattern": pattern,
                        "path": extracted_path
                    }
                )
                code_findings[pattern] = results
            except Exception:
                # Pattern search may fail, continue
                code_findings[pattern] = []

        return {"classes": classes, "pattern_matches": code_findings}

    async def _fingerprint_technologies(self, code_analysis: Dict) -> List[Technology]:
        """Identify technologies and frameworks.

        Args:
            code_analysis: Code analysis results

        Returns:
            List of detected technologies
        """
        prompt_template = await self.memory.get_prompt("recon/technology_fingerprint")

        # Limit classes for context window
        classes_sample = code_analysis["classes"][:100]

        prompt = prompt_template.format(
            classes=classes_sample,
            patterns=code_analysis["pattern_matches"]
        )

        result = await self.llm.generate(prompt, response_format="json")

        technologies = []
        for t in result.get("technologies", []):
            technologies.append(Technology(
                name=t.get("name", ""),
                version=t.get("version"),
                category=t.get("category", ""),
                security_implications=t.get("security_implications", [])
            ))

        return technologies

    async def _discover_apis(self, code_analysis: Dict) -> List[APIEndpoint]:
        """Discover API endpoints from code.

        Args:
            code_analysis: Code analysis results

        Returns:
            List of discovered API endpoints
        """
        # Search for URL patterns using grep or semgrep
        try:
            url_results = await self.tools.call(
                tool="semgrep",
                method="search",
                params={
                    "pattern": r'https?://[^\s"\'<>]+'
                }
            )
        except Exception:
            url_results = []

        # Use LLM to extract and classify endpoints
        prompt_template = await self.memory.get_prompt("recon/discover_apis")
        prompt = prompt_template.format(url_matches=url_results)

        result = await self.llm.generate(prompt, response_format="json")

        endpoints = []
        for e in result.get("endpoints", []):
            endpoints.append(APIEndpoint(
                url=e.get("url", ""),
                method=e.get("method", "GET"),
                parameters=e.get("parameters", []),
                auth_required=e.get("auth_required", False),
                source=e.get("source", "code_analysis")
            ))

        return endpoints

    async def _analyze_binaries(self, extracted_path: str) -> Dict:
        """Analyze native .so libraries.

        Args:
            extracted_path: Path to extracted APK

        Returns:
            Binary analysis results
        """
        # List native libraries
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

        # Analyze with Ghidra if available (limit to prevent long analysis)
        symbols = []
        for lib in libraries[:5]:
            try:
                result = await self.tools.call(
                    tool="ghidra-mcp",
                    method="list_methods",
                    params={"limit": 100}
                )
                symbols.extend(result.get("methods", []))
            except Exception:
                # Ghidra may not be available
                pass

        return {"native_libraries": libraries, "native_symbols": symbols}

    async def _build_attack_surface(
        self,
        manifest_analysis: Dict,
        static_analysis: Dict,
        code_analysis: Dict,
        technologies: List[Technology],
        api_endpoints: List[APIEndpoint],
        binary_analysis: Dict
    ) -> AttackSurfaceDocument:
        """Build comprehensive attack surface document.

        Args:
            manifest_analysis: Manifest analysis results
            static_analysis: MobSF static analysis results
            code_analysis: Code analysis results
            technologies: Detected technologies
            api_endpoints: Discovered API endpoints
            binary_analysis: Binary analysis results

        Returns:
            Complete attack surface document
        """
        # Extract exported components
        exported = []
        exported_components_data = manifest_analysis.get("exported_components", [])

        for comp in exported_components_data:
            exported.append(ExportedComponent(
                type=comp.get("type", "unknown"),
                name=comp.get("name", ""),
                intent_filters=comp.get("intent_filters", []),
                permissions=comp.get("permissions", []),
                risk_level=comp.get("risk_level", "medium"),
                attack_vectors=comp.get("attack_vectors", [])
            ))

        permissions_data = manifest_analysis.get("permissions", {})

        return AttackSurfaceDocument(
            package_name=static_analysis.get("package_name", "unknown"),
            version_name=static_analysis.get("version_name", "1.0"),
            version_code=static_analysis.get("version_code", 1),
            min_sdk=static_analysis.get("min_sdk", 21),
            target_sdk=static_analysis.get("target_sdk", 33),
            exported_components=exported,
            permissions=permissions_data.get("all", []),
            dangerous_permissions=permissions_data.get("dangerous", []),
            deep_links=manifest_analysis.get("deep_links", []),
            technologies=technologies,
            hardcoded_secrets=static_analysis.get("secrets", []),
            api_endpoints=api_endpoints,
            native_libraries=binary_analysis.get("native_libraries", []),
            native_symbols=binary_analysis.get("native_symbols", []),
            high_value_targets=[],  # Filled by _prioritize_targets
            attack_vectors=[],
            suggested_tests=[],
            skip_tests=[]
        )

    async def _prioritize_targets(self) -> None:
        """Use LLM to prioritize attack targets."""
        if not self.attack_surface:
            return

        prompt_template = await self.memory.get_prompt("recon/prioritize_targets")

        # Compress attack surface for context
        compressed = await self.memory.compress(self._serialize_attack_surface())

        prompt = prompt_template.format(
            attack_surface=compressed,
            build_type=self.build_type,
            categories=self.categories
        )

        result = await self.llm.generate(prompt, response_format="json")

        self.attack_surface.high_value_targets = result.get("high_value_targets", [])
        self.attack_surface.attack_vectors = result.get("attack_vectors", [])
        self.attack_surface.suggested_tests = result.get("suggested_test_order", [])
        self.attack_surface.skip_tests = result.get("skip_tests", [])

    async def _on_handoff(self, handoff: Handoff) -> None:
        """Recon agent doesn't receive handoffs.

        Args:
            handoff: Handoff (unused)
        """
        pass

    async def _calculate_confidence(self) -> float:
        """Calculate confidence based on analysis completeness.

        Returns:
            Confidence score between 0.0 and 1.0
        """
        if not self.attack_surface:
            return 0.0

        score = 0.0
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
        """Generate reasoning for handoff.

        Returns:
            Human-readable reasoning
        """
        if not self.attack_surface:
            return "Reconnaissance incomplete"

        return f"""
        Completed reconnaissance of {self.attack_surface.package_name}.
        Found {len(self.attack_surface.exported_components)} exported components.
        Identified {len(self.attack_surface.high_value_targets)} high-value targets.
        Discovered {len(self.attack_surface.api_endpoints)} API endpoints.
        Recommended {len(self.attack_surface.suggested_tests)} specific tests.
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
        if not self.attack_surface:
            return {}

        return {
            "components_analyzed": len(self.attack_surface.exported_components),
            "apis_discovered": len(self.attack_surface.api_endpoints),
            "technologies_identified": len(self.attack_surface.technologies),
            "native_libraries_found": len(self.attack_surface.native_libraries)
        }

    def _serialize_attack_surface(self) -> Dict[str, Any]:
        """Serialize attack surface to dictionary.

        Returns:
            Attack surface as dictionary
        """
        if not self.attack_surface:
            return {}

        return {
            "package_name": self.attack_surface.package_name,
            "version_name": self.attack_surface.version_name,
            "version_code": self.attack_surface.version_code,
            "min_sdk": self.attack_surface.min_sdk,
            "target_sdk": self.attack_surface.target_sdk,
            "exported_components": [
                {
                    "type": c.type,
                    "name": c.name,
                    "intent_filters": c.intent_filters,
                    "permissions": c.permissions,
                    "risk_level": c.risk_level,
                    "attack_vectors": c.attack_vectors
                } for c in self.attack_surface.exported_components
            ],
            "permissions": self.attack_surface.permissions,
            "dangerous_permissions": self.attack_surface.dangerous_permissions,
            "deep_links": self.attack_surface.deep_links,
            "technologies": [
                {
                    "name": t.name,
                    "version": t.version,
                    "category": t.category,
                    "security_implications": t.security_implications
                } for t in self.attack_surface.technologies
            ],
            "hardcoded_secrets": self.attack_surface.hardcoded_secrets,
            "api_endpoints": [
                {
                    "url": e.url,
                    "method": e.method,
                    "parameters": e.parameters,
                    "auth_required": e.auth_required,
                    "source": e.source
                } for e in self.attack_surface.api_endpoints
            ],
            "native_libraries": self.attack_surface.native_libraries,
            "native_symbols": self.attack_surface.native_symbols,
            "high_value_targets": self.attack_surface.high_value_targets,
            "attack_vectors": self.attack_surface.attack_vectors,
            "suggested_tests": self.attack_surface.suggested_tests,
            "skip_tests": self.attack_surface.skip_tests
        }
