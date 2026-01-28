"""Report Agent - Bug bounty report generation and formatting."""

import asyncio
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .base import BaseAgent, AgentType, AgentStatus, AgentResult, Handoff
from ..models.models import Finding, FindingSeverity, FindingStatus, Scan
from ..core.database import get_db
from ..rag.query import rag_query_engine
from ..core.config import settings

logger = logging.getLogger(__name__)


class ReportAgent(BaseAgent):
    """Agent for comprehensive security report generation.

    Generates bug-bounty-ready reports in multiple formats (Markdown, HTML, PDF, JSON).
    Includes executive summary, findings, remediation guidance, and evidence.
    """

    SUPPORTED_FORMATS = ["markdown", "html", "pdf", "json"]

    def __init__(self, *args, **kwargs):
        """Initialize Report Agent."""
        super().__init__(AgentType.REPORT, *args, **kwargs)

        self.requested_formats: List[str] = []
        self.scan_metadata: Dict[str, Any] = {}
        self.findings: List[Finding] = []
        self.stats: Dict[str, Any] = {}
        self.prompt_dir = Path(__file__).parent.parent.parent / "prompts" / "agents" / "report"
        self.output_dir = Path(__file__).parent.parent.parent.parent / "storage" / "reports"

        # RAG integration
        self.rag_enabled = settings.RAG_ENABLED
        self.rag_engine = rag_query_engine if self.rag_enabled else None
        self.rag_initialized = False
        self.rag_calibrated_count = 0
        self.rag_remediation_enhanced_count = 0

    async def _on_initialize(self, context: Dict[str, Any]) -> None:
        """Initialize report agent with scan context.

        Args:
            context: Should contain 'formats' (list of report formats to generate)
        """
        self.requested_formats = context.get("formats", ["markdown", "json"])

        # Validate formats
        invalid = [f for f in self.requested_formats if f not in self.SUPPORTED_FORMATS]
        if invalid:
            raise ValueError(f"Unsupported formats: {invalid}. Use: {self.SUPPORTED_FORMATS}")

        # Initialize RAG if enabled
        if self.rag_enabled and self.rag_engine and not self.rag_initialized:
            try:
                await self.rag_engine.initialize()
                self.rag_initialized = True
                logger.info("RAG integration initialized for Report Agent")
            except Exception as e:
                logger.warning(f"RAG initialization failed, continuing without RAG: {e}")
                self.rag_enabled = False

        await self.events.emit("report_agent_initialized", {
            "agent_id": str(self.agent_id),
            "formats": self.requested_formats,
            "rag_enabled": self.rag_enabled
        })

    async def _execute(self) -> AgentResult:
        """Generate comprehensive security reports.

        Returns:
            AgentResult with generated reports
        """
        try:
            # Step 1: Aggregate all findings
            await self.events.emit("report_progress", {
                "step": "aggregating_findings",
                "message": "Aggregating scan findings..."
            })
            self.findings = await self._aggregate_findings()

            # Step 2: Calculate statistics
            await self.events.emit("report_progress", {
                "step": "calculating_stats",
                "message": "Calculating statistics..."
            })
            self.stats = await self._calculate_stats(self.findings)

            # Step 3: Load scan metadata
            self.scan_metadata = await self._load_scan_metadata()

            # Step 4: Enrich findings with LLM-generated content
            await self.events.emit("report_progress", {
                "step": "enriching_findings",
                "message": f"Enriching {len(self.findings)} findings..."
            })
            await self._enrich_findings()

            # Step 5: Generate executive summary
            await self.events.emit("report_progress", {
                "step": "generating_summary",
                "message": "Generating executive summary..."
            })
            executive_summary = await self._generate_executive_summary()

            # Step 6: Generate reports in all requested formats
            reports = []
            for report_format in self.requested_formats:
                await self.events.emit("report_progress", {
                    "step": f"generating_{report_format}",
                    "message": f"Generating {report_format.upper()} report..."
                })

                report_path = await self._generate_report(
                    report_format,
                    executive_summary
                )
                reports.append({
                    "format": report_format,
                    "path": str(report_path)
                })

            await self.events.emit("report_completed", {
                "agent_id": str(self.agent_id),
                "reports": reports,
                "findings_count": len(self.findings),
                "stats": self.stats
            })

            return AgentResult(
                agent_id=self.agent_id,
                agent_type=self.agent_type,
                scan_id=self.scan_id,
                status=AgentStatus.COMPLETED,
                findings=self.findings,
                handoff=None,  # Report agent is terminal
                metrics={
                    "reports_generated": len(reports),
                    "findings_count": len(self.findings),
                    "critical_count": self.stats["by_severity"].get("critical", 0),
                    "high_count": self.stats["by_severity"].get("high", 0),
                    "rag_enabled": self.rag_enabled,
                    "rag_calibrated_findings": self.rag_calibrated_count,
                    "rag_remediation_enhanced": self.rag_remediation_enhanced_count
                },
                execution_time_seconds=self._get_execution_time()
            )

        except Exception as e:
            await self.events.emit("report_failed", {
                "agent_id": str(self.agent_id),
                "error": str(e)
            })
            raise

    async def _on_handoff(self, handoff: Handoff) -> None:
        """Process handoff from Exploit Agent.

        Args:
            handoff: Handoff containing exploitation results
        """
        # Store exploitation context for report
        await self.memory.store_context("exploitation_results", handoff.context)

    async def _calculate_confidence(self) -> float:
        """Calculate confidence in report completeness.

        Returns:
            Confidence score (0.0-1.0)
        """
        # Report agent confidence is based on finding enrichment completeness
        if not self.findings:
            return 0.0

        enriched_count = sum(
            1 for f in self.findings
            if f.detection_walkthrough and f.remediation
        )

        return enriched_count / len(self.findings)

    async def _generate_reasoning(self) -> str:
        """Generate reasoning for report generation.

        Returns:
            Human-readable reasoning
        """
        return (
            f"Generated comprehensive security report with {len(self.findings)} findings. "
            f"Critical: {self.stats['by_severity'].get('critical', 0)}, "
            f"High: {self.stats['by_severity'].get('high', 0)}. "
            f"Report formats: {', '.join(self.requested_formats)}."
        )

    async def _aggregate_findings(self) -> List[Finding]:
        """Aggregate all findings for this scan.

        Returns:
            List of Finding objects
        """
        async for db in get_db():
            result = await db.execute(
                select(Finding)
                .where(Finding.scan_id == self.scan_id)
                .where(Finding.status != FindingStatus.FALSE_POSITIVE)
                .order_by(
                    # Order by severity (critical first)
                    Finding.severity.desc(),
                    # Then by CVSS score
                    Finding.cvss_score.desc(),
                    # Then by category
                    Finding.category
                )
            )
            findings = result.scalars().all()

            # Deduplicate findings by title + affected_component
            seen = set()
            deduplicated = []
            for finding in findings:
                key = (finding.title, finding.affected_component)
                if key not in seen:
                    seen.add(key)
                    deduplicated.append(finding)

            return deduplicated

    async def _calculate_stats(self, findings: List[Finding]) -> Dict[str, Any]:
        """Calculate statistics for findings.

        Args:
            findings: List of findings

        Returns:
            Statistics dictionary
        """
        # Group by severity
        by_severity = defaultdict(int)
        for finding in findings:
            by_severity[finding.severity.value] += 1

        # Group by category
        by_category = defaultdict(int)
        for finding in findings:
            by_category[finding.category] += 1

        # Calculate average CVSS
        cvss_scores = [f.cvss_score for f in findings if f.cvss_score is not None]
        avg_cvss = sum(cvss_scores) / len(cvss_scores) if cvss_scores else 0.0

        # Count exploited findings
        exploited = sum(1 for f in findings if f.poc_code or f.offline_guide)

        # Count by status
        by_status = defaultdict(int)
        for finding in findings:
            by_status[finding.status.value] += 1

        return {
            "total": len(findings),
            "by_severity": dict(by_severity),
            "by_category": dict(by_category),
            "by_status": dict(by_status),
            "average_cvss": round(float(avg_cvss), 1),
            "exploited_count": exploited,
            "exploitation_rate": round(exploited / len(findings) * 100, 1) if findings else 0.0
        }

    async def _load_scan_metadata(self) -> Dict[str, Any]:
        """Load scan metadata for report header.

        Returns:
            Scan metadata dictionary
        """
        async for db in get_db():
            result = await db.execute(
                select(Scan).where(Scan.id == self.scan_id)
            )
            scan = result.scalar_one_or_none()

            if not scan:
                return {}

            return {
                "scan_id": str(scan.id),
                "created_at": scan.started_at.isoformat() if scan.started_at else datetime.utcnow().isoformat(),
                "completed_at": scan.completed_at.isoformat() if scan.completed_at else None,
                "autonomy_level": scan.autonomy_level,
                "categories": scan.categories or [],
                "status": scan.status.value if scan.status else "unknown"
            }

    async def _enrich_findings(self) -> None:
        """Enrich findings with LLM-generated walkthroughs and remediation."""
        for i, finding in enumerate(self.findings):
            await self.events.emit("report_progress", {
                "step": "enriching_finding",
                "message": f"Enriching finding {i+1}/{len(self.findings)}: {finding.title}",
                "progress": (i / len(self.findings)) * 100
            })

            # Generate detection walkthrough if missing
            if not finding.detection_walkthrough:
                finding.detection_walkthrough = await self._generate_detection_walkthrough(finding)

            # Generate exploitation walkthrough for confirmed findings
            if not finding.exploitation_walkthrough and finding.status == FindingStatus.CONFIRMED:
                finding.exploitation_walkthrough = await self._generate_exploitation_walkthrough(finding)

            # Generate remediation if missing
            if not finding.remediation:
                finding.remediation = await self._generate_remediation(finding)

            # Update finding in database
            async for db in get_db():
                await db.commit()

    async def _generate_detection_walkthrough(self, finding: Finding) -> str:
        """Generate detection methodology walkthrough.

        Args:
            finding: Finding to generate walkthrough for

        Returns:
            Detection walkthrough text
        """
        # This would typically be auto-generated during scan, but we can regenerate
        tools_used = ", ".join(finding.tool_sources) if finding.tool_sources else "Manual analysis"

        walkthrough = f"""## Detection Methodology

**Tools Used:** {tools_used}

**Detection Steps:**
1. Analyzed {finding.affected_component or 'application component'}
2. Identified {finding.category} vulnerability pattern
3. Verified finding with confidence score: {finding.confidence}%

**Evidence Location:**
- File: {finding.affected_file or 'N/A'}
- Line: {finding.affected_line or 'N/A'}
- Component: {finding.affected_component or 'N/A'}
"""
        return walkthrough

    async def _generate_exploitation_walkthrough(self, finding: Finding) -> str:
        """Generate exploitation methodology walkthrough.

        Args:
            finding: Finding to generate walkthrough for

        Returns:
            Exploitation walkthrough text
        """
        if finding.poc_code:
            walkthrough = f"""## Exploitation Methodology

**Exploitability:** {finding.exploitability.get('level', 'Unknown') if finding.exploitability else 'Unknown'}

**Exploitation Steps:**
The following proof-of-concept was successfully executed:

```
{finding.poc_code}
```

**Observed Impact:**
{finding.evidence.get('impact', 'See PoC output above') if finding.evidence else 'Vulnerability confirmed via PoC'}
"""
        elif finding.offline_guide:
            walkthrough = f"""## Exploitation Methodology

**Note:** This vulnerability requires offline exploitation (not automated).

**Offline Exploitation Guide:**
{finding.offline_guide}
"""
        else:
            walkthrough = """## Exploitation Methodology

**Status:** Exploitation not performed (user decision: SKIP)
"""

        return walkthrough

    async def _calibrate_severity_with_rag(self, finding: Finding) -> Dict[str, Any]:
        """Calibrate severity using historical bounty data from RAG.

        Args:
            finding: Finding to calibrate

        Returns:
            Calibration data with bounty ranges and severity distribution
        """
        if not self.rag_enabled or not self.rag_initialized:
            return {"calibrated": False}

        try:
            # Query similar vulnerabilities from HackerOne reports
            similar = await self.rag_engine.query_hackerone_reports(
                query=f"{finding.category} {finding.title}",
                top_k=20,
                vulnerability_type=None
            )

            if not similar:
                return {"calibrated": False}

            # Analyze bounty distribution
            bounties = []
            severities = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}

            for report in similar:
                payload = report.get("payload", {})

                # Extract bounty amount
                bounty_str = payload.get("bounty_awarded", "")
                if bounty_str and bounty_str not in ["Unknown", "0", "", "N/A"]:
                    try:
                        # Parse "$1,000" -> 1000
                        bounty_value = float(bounty_str.replace("$", "").replace(",", ""))
                        if bounty_value > 0:
                            bounties.append(bounty_value)
                    except (ValueError, AttributeError):
                        pass

                # Count severity distribution
                sev = payload.get("severity", "").lower()
                if sev in severities:
                    severities[sev] += 1

            # Calculate calibration data
            most_common_sev = max(severities, key=severities.get) if any(severities.values()) else None

            calibration = {
                "calibrated": True,
                "similar_reports_count": len(similar),
                "severity_distribution": severities,
                "most_common_severity": most_common_sev,
                "industry_context": f"Based on {len(similar)} similar bug bounty reports"
            }

            if bounties:
                calibration["bounty_range"] = {
                    "min": min(bounties),
                    "max": max(bounties),
                    "avg": sum(bounties) / len(bounties),
                    "median": sorted(bounties)[len(bounties) // 2]
                }
            else:
                calibration["bounty_range"] = None

            logger.info(f"Calibrated severity for {finding.id} with {len(similar)} similar reports")
            self.rag_calibrated_count += 1

            return calibration

        except Exception as e:
            logger.warning(f"RAG severity calibration failed for {finding.id}: {e}")
            return {"calibrated": False, "error": str(e)}

    async def _get_remediation_guidance_from_rag(self, finding: Finding) -> Dict[str, Any]:
        """Get remediation guidance from RAG knowledge base.

        Args:
            finding: Finding to get remediation for

        Returns:
            Remediation guidance from OWASP and real-world fixes
        """
        if not self.rag_enabled or not self.rag_initialized:
            return {"rag_enhanced": False}

        try:
            # Query OWASP knowledge for remediation
            owasp_results = await self.rag_engine.query_owasp_knowledge(
                query=f"remediation mitigation {finding.category} {finding.title}",
                top_k=3,
                category=finding.category
            )

            # Query HackerOne for real-world fixes
            h1_results = await self.rag_engine.query_hackerone_reports(
                query=f"fix remediation {finding.category}",
                top_k=5,
                vulnerability_type=None
            )

            # Extract OWASP guidance
            owasp_guidance = []
            for result in owasp_results:
                payload = result.get("payload", {})
                remediation = payload.get("remediation", [])

                # Handle both list and string remediation
                if isinstance(remediation, list):
                    remediation_text = "\n".join([f"- {r}" for r in remediation[:5]])
                else:
                    remediation_text = remediation

                if remediation_text:
                    owasp_guidance.append({
                        "test_id": payload.get("id", "N/A"),
                        "title": payload.get("title", ""),
                        "remediation": remediation_text,
                        "references": payload.get("references", [])
                    })

            # Extract industry fixes from HackerOne
            industry_fixes = []
            for result in h1_results:
                payload = result.get("payload", {})
                mitigation = payload.get("mitigation", "")

                if mitigation and mitigation != "Unknown":
                    industry_fixes.append({
                        "program": payload.get("program", "Unknown"),
                        "severity": payload.get("severity", "N/A"),
                        "mitigation": mitigation[:300]  # Limit length
                    })

            logger.info(f"Retrieved {len(owasp_guidance)} OWASP guidance and {len(industry_fixes)} industry fixes for {finding.id}")

            if owasp_guidance or industry_fixes:
                self.rag_remediation_enhanced_count += 1

            return {
                "rag_enhanced": True,
                "owasp_guidance": owasp_guidance,
                "industry_fixes": industry_fixes
            }

        except Exception as e:
            logger.warning(f"RAG remediation query failed for {finding.id}: {e}")
            return {"rag_enhanced": False, "error": str(e)}

    async def _generate_remediation(self, finding: Finding) -> str:
        """Generate remediation guidance using LLM with RAG enhancement.

        Args:
            finding: Finding to generate remediation for

        Returns:
            Remediation guidance text
        """
        # Get RAG remediation guidance
        rag_guidance = await self._get_remediation_guidance_from_rag(finding)

        # Build remediation with RAG context
        remediation_parts = []

        # Add severity calibration if available
        if self.rag_enabled:
            calibration = await self._calibrate_severity_with_rag(finding)
            if calibration.get("calibrated"):
                # Store calibration for later use in report
                if not hasattr(finding, '_rag_calibration'):
                    finding._rag_calibration = calibration

        # Load prompt template
        template_path = self.prompt_dir / "generate_remediation_plan.txt"

        if template_path.exists():
            prompt_template = template_path.read_text()

            # Build enhanced prompt with RAG context
            rag_context = ""
            if rag_guidance.get("rag_enhanced"):
                rag_context = "\n## Knowledge Base Context\n\n"

                # Add OWASP guidance
                owasp_items = rag_guidance.get("owasp_guidance", [])
                if owasp_items:
                    rag_context += "### OWASP MASTG Guidance\n\n"
                    for item in owasp_items[:2]:
                        rag_context += f"**{item['title']}** ({item['test_id']})\n"
                        rag_context += f"{item['remediation']}\n\n"

                # Add industry fixes
                industry_items = rag_guidance.get("industry_fixes", [])
                if industry_items:
                    rag_context += "### Industry Best Practices (Bug Bounty Programs)\n\n"
                    for item in industry_items[:3]:
                        rag_context += f"**{item['program']}** ({item['severity']})\n"
                        rag_context += f"Mitigation: {item['mitigation']}\n\n"

            # Fill template with RAG context
            prompt = prompt_template.format(
                title=finding.title,
                category=finding.category,
                severity=finding.severity.value,
                cwe_id=finding.cwe_id or "N/A",
                owasp_category=finding.owasp_category or "N/A",
                affected_component=finding.affected_component or "N/A",
                description=finding.description or "",
                technical_details=finding.technical_details or ""
            )

            if rag_context:
                prompt += f"\n\n{rag_context}\nUse the above knowledge base context to enhance your remediation recommendations."

            # Generate using LLM
            try:
                remediation = await self.llm.generate(
                    prompt=prompt,
                    response_format="text",
                    temperature=0.3,
                    max_tokens=2048
                )
                return remediation
            except Exception as e:
                logger.warning(f"LLM remediation generation failed: {e}")

        # Fallback remediation with RAG guidance if available
        fallback = f"## Remediation\n\n"
        fallback += f"**{finding.severity.value.upper()} severity {finding.category} vulnerability detected.**\n\n"

        if rag_guidance.get("rag_enhanced"):
            owasp_items = rag_guidance.get("owasp_guidance", [])
            if owasp_items:
                fallback += "### OWASP Recommendations\n\n"
                for item in owasp_items[:2]:
                    fallback += f"{item['remediation']}\n\n"

            industry_items = rag_guidance.get("industry_fixes", [])
            if industry_items:
                fallback += "### Industry Best Practices\n\n"
                for item in industry_items[:2]:
                    fallback += f"- {item['mitigation']}\n"
                fallback += "\n"
        else:
            fallback += f"Refer to OWASP guidelines and CWE-{finding.cwe_id or 'N/A'} for remediation guidance.\n"

        return fallback

    async def _generate_executive_summary(self) -> str:
        """Generate executive summary using LLM with RAG industry context.

        Returns:
            Executive summary text
        """
        # Get RAG context for summary
        rag_context = {}
        if self.rag_enabled and self.rag_initialized:
            await self.events.emit("report_progress", {
                "step": "rag_industry_context",
                "message": "Gathering industry context from knowledge base..."
            })

            # Aggregate severity calibration across top findings
            calibrations = []
            for finding in self.findings[:10]:  # Top 10 for performance
                cal = await self._calibrate_severity_with_rag(finding)
                if cal.get("calibrated"):
                    calibrations.append(cal)

            if calibrations:
                # Calculate aggregate metrics
                total_similar = sum(c["similar_reports_count"] for c in calibrations)
                bounties = [c["bounty_range"]["avg"] for c in calibrations if c.get("bounty_range")]

                rag_context["industry_comparison"] = {
                    "total_similar_reports": total_similar,
                    "avg_bounty": sum(bounties) / len(bounties) if bounties else None,
                    "calibrated_findings": len(calibrations)
                }

                logger.info(f"Gathered industry context from {total_similar} similar reports")

        # Load prompt template
        template_path = self.prompt_dir / "generate_executive_summary.txt"
        if not template_path.exists():
            return self._generate_fallback_summary(rag_context)

        prompt_template = template_path.read_text()

        # Prepare category breakdown
        category_breakdown = "\n".join([
            f"- {cat}: {count} finding(s)"
            for cat, count in sorted(self.stats["by_category"].items(), key=lambda x: -x[1])
        ])

        # Prepare top findings
        top_findings = "\n".join([
            f"{i+1}. [{f.severity.value.upper()}] {f.title}"
            for i, f in enumerate(self.findings[:5])  # Top 5
        ])

        # Fill template
        prompt = prompt_template.format(
            app_name=self.scan_metadata.get("app_name", "Target Application"),
            package_name=self.scan_metadata.get("package_name", "com.example.app"),
            scan_date=self.scan_metadata.get("created_at", datetime.utcnow().isoformat()),
            total_findings=self.stats["total"],
            critical_count=self.stats["by_severity"].get("critical", 0),
            high_count=self.stats["by_severity"].get("high", 0),
            medium_count=self.stats["by_severity"].get("medium", 0),
            low_count=self.stats["by_severity"].get("low", 0),
            info_count=self.stats["by_severity"].get("info", 0),
            category_breakdown=category_breakdown,
            top_findings=top_findings
        )

        # Add RAG industry context
        if rag_context.get("industry_comparison"):
            ic = rag_context["industry_comparison"]
            prompt += f"""

## Industry Context (from Knowledge Base)
- Similar vulnerabilities analyzed: {ic['total_similar_reports']} bug bounty reports
- Calibrated findings: {ic['calibrated_findings']} out of {min(10, len(self.findings))} top findings
"""
            if ic.get("avg_bounty"):
                prompt += f"- Average bounty for similar issues: ${ic['avg_bounty']:.0f}\n"

            prompt += """
Use this industry context to provide a data-driven risk assessment in the executive summary.
"""

        # Generate using LLM
        try:
            summary = await self.llm.generate(
                prompt=prompt,
                response_format="text",
                temperature=0.5,
                max_tokens=1024
            )
            return summary
        except Exception as e:
            logger.warning(f"LLM executive summary generation failed: {e}")
            return self._generate_fallback_summary(rag_context)

    def _generate_fallback_summary(self, rag_context: Optional[Dict] = None) -> str:
        """Generate basic executive summary without LLM.

        Args:
            rag_context: Optional RAG context for industry comparison

        Returns:
            Basic summary text
        """
        critical = self.stats["by_severity"].get("critical", 0)
        high = self.stats["by_severity"].get("high", 0)

        if critical > 0:
            posture = "CRITICAL - Immediate action required"
        elif high > 3:
            posture = "POOR - Multiple high-severity issues identified"
        elif high > 0:
            posture = "FAIR - Security improvements recommended"
        else:
            posture = "GOOD - Minor issues identified"

        summary = f"""# Executive Summary

**Security Posture:** {posture}

The security assessment identified {self.stats['total']} findings across {len(self.stats['by_category'])} categories.
Critical issues: {critical}, High severity: {high}.

Immediate attention is required for critical and high-severity findings to prevent potential security breaches.
"""

        # Add industry context if available
        if rag_context and rag_context.get("industry_comparison"):
            ic = rag_context["industry_comparison"]
            summary += f"""

## Industry Benchmarking
Based on analysis of {ic['total_similar_reports']} similar vulnerabilities in bug bounty programs:
"""
            if ic.get("avg_bounty"):
                summary += f"- Average bounty: ${ic['avg_bounty']:.0f}\n"
            summary += f"- Calibrated {ic['calibrated_findings']} findings against real-world severity data\n"

        return summary

    async def _generate_report(self, report_format: str, executive_summary: str) -> Path:
        """Generate report in specified format.

        Args:
            report_format: Report format (markdown, html, pdf, json)
            executive_summary: Pre-generated executive summary

        Returns:
            Path to generated report file
        """
        # Create scan-specific directory
        scan_dir = self.output_dir / str(self.scan_id)
        scan_dir.mkdir(parents=True, exist_ok=True)

        if report_format == "markdown":
            return await self._generate_markdown_report(scan_dir, executive_summary)
        elif report_format == "html":
            return await self._generate_html_report(scan_dir, executive_summary)
        elif report_format == "pdf":
            return await self._generate_pdf_report(scan_dir, executive_summary)
        elif report_format == "json":
            return await self._generate_json_report(scan_dir)
        else:
            raise ValueError(f"Unsupported format: {report_format}")

    async def _generate_markdown_report(self, output_dir: Path, executive_summary: str) -> Path:
        """Generate Markdown report.

        Args:
            output_dir: Output directory
            executive_summary: Executive summary text

        Returns:
            Path to generated Markdown file
        """
        report_path = output_dir / "report.md"

        # Build report content
        content = []

        # Header
        content.append(f"# Security Assessment Report")
        content.append(f"\n**Scan ID:** {self.scan_id}")
        content.append(f"**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
        content.append(f"**Total Findings:** {self.stats['total']}\n")

        # Executive Summary
        content.append("---\n")
        content.append(executive_summary)
        content.append("\n---\n")

        # Statistics
        content.append("## Findings Summary\n")
        content.append("### By Severity\n")
        for severity in ["critical", "high", "medium", "low", "info"]:
            count = self.stats["by_severity"].get(severity, 0)
            content.append(f"- **{severity.upper()}**: {count}")

        content.append("\n### By Category\n")
        for category, count in sorted(self.stats["by_category"].items(), key=lambda x: -x[1]):
            content.append(f"- **{category}**: {count}")

        content.append(f"\n**Average CVSS Score:** {self.stats['average_cvss']}")
        content.append(f"**Exploitation Rate:** {self.stats['exploitation_rate']}%\n")

        # Detailed Findings
        content.append("---\n")
        content.append("## Detailed Findings\n")

        for i, finding in enumerate(self.findings, 1):
            content.append(f"\n### Finding {i}: {finding.title}\n")
            content.append(f"**Severity:** {finding.severity.value.upper()}\n")
            content.append(f"**Category:** {finding.category}\n")
            content.append(f"**CVSS Score:** {finding.cvss_score or 'N/A'}\n")
            content.append(f"**CWE:** {finding.cwe_id or 'N/A'}\n")
            content.append(f"**Status:** {finding.status.value}\n")

            # Add RAG-enhanced industry context if available
            if hasattr(finding, '_rag_calibration') and finding._rag_calibration.get("calibrated"):
                cal = finding._rag_calibration
                content.append(f"\n#### Industry Benchmarking\n")
                content.append(f"**Similar Reports:** {cal['similar_reports_count']} bug bounty reports analyzed\n")

                if cal.get("severity_distribution"):
                    dist = cal["severity_distribution"]
                    content.append(f"**Severity Distribution:** ")
                    content.append(f"Critical: {dist.get('critical', 0)}, ")
                    content.append(f"High: {dist.get('high', 0)}, ")
                    content.append(f"Medium: {dist.get('medium', 0)}, ")
                    content.append(f"Low: {dist.get('low', 0)}\n")

                if cal.get("bounty_range"):
                    br = cal["bounty_range"]
                    content.append(f"**Bounty Range:** ${br['min']:.0f} - ${br['max']:.0f} (avg: ${br['avg']:.0f})\n")

                content.append(f"**Most Common Severity:** {cal.get('most_common_severity', 'N/A').upper()}\n")

            if finding.description:
                content.append(f"\n#### Description\n{finding.description}\n")

            if finding.technical_details:
                content.append(f"\n#### Technical Details\n{finding.technical_details}\n")

            if finding.detection_walkthrough:
                content.append(f"\n{finding.detection_walkthrough}\n")

            if finding.exploitation_walkthrough:
                content.append(f"\n{finding.exploitation_walkthrough}\n")

            if finding.remediation:
                content.append(f"\n#### Remediation\n{finding.remediation}\n")

            content.append("\n---\n")

        # Write report
        report_path.write_text("\n".join(content))

        return report_path

    async def _generate_html_report(self, output_dir: Path, executive_summary: str) -> Path:
        """Generate HTML report.

        Args:
            output_dir: Output directory
            executive_summary: Executive summary text

        Returns:
            Path to generated HTML file
        """
        report_path = output_dir / "report.html"

        # Convert markdown to HTML (simplified version)
        markdown_path = await self._generate_markdown_report(output_dir, executive_summary)
        markdown_content = markdown_path.read_text()

        # Basic HTML wrapper with styling
        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Security Assessment Report</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px;
            line-height: 1.6;
            color: #333;
        }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; border-bottom: 2px solid #ecf0f1; padding-bottom: 8px; margin-top: 30px; }}
        h3 {{ color: #7f8c8d; }}
        .critical {{ background: #e74c3c; color: white; padding: 2px 8px; border-radius: 3px; }}
        .high {{ background: #e67e22; color: white; padding: 2px 8px; border-radius: 3px; }}
        .medium {{ background: #f39c12; color: white; padding: 2px 8px; border-radius: 3px; }}
        .low {{ background: #3498db; color: white; padding: 2px 8px; border-radius: 3px; }}
        .info {{ background: #95a5a6; color: white; padding: 2px 8px; border-radius: 3px; }}
        pre {{ background: #f8f9fa; padding: 15px; border-left: 3px solid #3498db; overflow-x: auto; }}
        code {{ background: #f8f9fa; padding: 2px 6px; border-radius: 3px; }}
        hr {{ border: none; border-top: 1px solid #ecf0f1; margin: 30px 0; }}
    </style>
</head>
<body>
    <pre style="white-space: pre-wrap;">{markdown_content}</pre>
</body>
</html>
"""

        report_path.write_text(html)
        return report_path

    async def _generate_pdf_report(self, output_dir: Path, executive_summary: str) -> Path:
        """Generate PDF report (requires weasyprint).

        Args:
            output_dir: Output directory
            executive_summary: Executive summary text

        Returns:
            Path to generated PDF file
        """
        try:
            from weasyprint import HTML

            # Generate HTML first
            html_path = await self._generate_html_report(output_dir, executive_summary)
            pdf_path = output_dir / "report.pdf"

            # Convert HTML to PDF
            HTML(filename=str(html_path)).write_pdf(str(pdf_path))

            return pdf_path
        except ImportError:
            # Fallback: just return HTML if weasyprint not installed
            await self.events.emit("report_warning", {
                "message": "weasyprint not installed, PDF generation skipped. Install with: pip install weasyprint"
            })
            return await self._generate_html_report(output_dir, executive_summary)

    async def _generate_json_report(self, output_dir: Path) -> Path:
        """Generate machine-readable JSON report.

        Args:
            output_dir: Output directory

        Returns:
            Path to generated JSON file
        """
        report_path = output_dir / "report.json"

        # Build JSON structure
        report_data = {
            "scan_id": str(self.scan_id),
            "generated_at": datetime.utcnow().isoformat(),
            "metadata": self.scan_metadata,
            "statistics": self.stats,
            "rag_enabled": self.rag_enabled,
            "rag_metrics": {
                "calibrated_findings": self.rag_calibrated_count,
                "remediation_enhanced": self.rag_remediation_enhanced_count
            },
            "findings": [
                {
                    "id": str(f.id),
                    "title": f.title,
                    "severity": f.severity.value,
                    "category": f.category,
                    "cvss_score": float(f.cvss_score) if f.cvss_score else None,
                    "cvss_vector": f.cvss_vector,
                    "cwe_id": f.cwe_id,
                    "owasp_category": f.owasp_category,
                    "status": f.status.value,
                    "description": f.description,
                    "technical_details": f.technical_details,
                    "affected_component": f.affected_component,
                    "affected_file": f.affected_file,
                    "affected_line": f.affected_line,
                    "detection_walkthrough": f.detection_walkthrough,
                    "exploitation_walkthrough": f.exploitation_walkthrough,
                    "remediation": f.remediation,
                    "poc_code": f.poc_code,
                    "offline_guide": f.offline_guide,
                    "evidence": f.evidence,
                    "tool_sources": f.tool_sources,
                    "confidence": f.confidence,
                    "references": f.references,
                    "rag_calibration": getattr(f, '_rag_calibration', None)
                }
                for f in self.findings
            ]
        }

        # Write JSON
        report_path.write_text(json.dumps(report_data, indent=2))

        return report_path
