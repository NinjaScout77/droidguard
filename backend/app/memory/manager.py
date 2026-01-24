"""Memory manager for agent context and prompt management."""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
from uuid import UUID
import json

from ..core.config import settings


class MemoryManager:
    """Manages agent memory, context, and prompts."""

    def __init__(self, scan_id: UUID, prompts_dir: Optional[Path] = None):
        """Initialize memory manager.

        Args:
            scan_id: Scan identifier
            prompts_dir: Directory containing prompt templates
        """
        self.scan_id = scan_id
        self.prompts_dir = prompts_dir or Path(__file__).parent.parent.parent / "prompts"

        # In-memory storage (Phase 3 simple implementation)
        # Phase 8 will add Redis integration
        self.context: Dict[str, Any] = {}
        self.findings: List[Any] = []
        self.handoffs: List[Any] = []
        self.checkpoints: List[Dict] = []

    async def get_prompt(self, template_name: str) -> str:
        """Load prompt template from file.

        Args:
            template_name: Prompt template path (e.g., "recon/analyze_manifest")

        Returns:
            Prompt template content

        Raises:
            FileNotFoundError: If template doesn't exist
        """
        # Build full path
        template_path = self.prompts_dir / "agents" / f"{template_name}.txt"

        if not template_path.exists():
            raise FileNotFoundError(f"Prompt template not found: {template_path}")

        return template_path.read_text()

    async def store_context(self, key: str, value: Any) -> None:
        """Store context for later retrieval.

        Args:
            key: Context key
            value: Context value
        """
        self.context[key] = value

    async def get_context(self, key: str, default: Any = None) -> Any:
        """Retrieve stored context.

        Args:
            key: Context key
            default: Default value if key not found

        Returns:
            Context value or default
        """
        return self.context.get(key, default)

    async def store_findings(self, findings: List[Any]) -> None:
        """Store findings from agent execution.

        Args:
            findings: List of Finding objects
        """
        self.findings.extend(findings)

    async def get_findings(self) -> List[Any]:
        """Retrieve all stored findings.

        Returns:
            List of findings
        """
        return self.findings

    async def store_handoff(self, handoff: Any) -> None:
        """Store handoff from another agent.

        Args:
            handoff: Handoff object
        """
        self.handoffs.append(handoff)

    async def get_latest_handoff(self) -> Optional[Any]:
        """Get most recent handoff.

        Returns:
            Latest Handoff object or None
        """
        return self.handoffs[-1] if self.handoffs else None

    async def checkpoint(self) -> None:
        """Create checkpoint of current state.

        Saves current context, findings, and metadata for resumption.
        """
        checkpoint = {
            "timestamp": datetime.utcnow().isoformat(),
            "scan_id": str(self.scan_id),
            "context": self.context.copy(),
            "findings_count": len(self.findings),
            "handoffs_count": len(self.handoffs)
        }
        self.checkpoints.append(checkpoint)

    async def compress(self, data: Dict[str, Any], max_tokens: int = 500) -> str:
        """Compress data for context efficiency.

        Simple implementation for Phase 3.
        Phase 8 will add LLM-based compression.

        Args:
            data: Data to compress
            max_tokens: Maximum tokens in compressed output

        Returns:
            Compressed string representation
        """
        # Simple truncation for now
        json_str = json.dumps(data, indent=None, default=str)

        # Rough token estimate (1 token ~= 4 chars)
        max_chars = max_tokens * 4

        if len(json_str) > max_chars:
            return json_str[:max_chars] + "...[truncated]"

        return json_str

    async def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory usage statistics.

        Returns:
            Memory statistics
        """
        return {
            "scan_id": str(self.scan_id),
            "context_keys": len(self.context),
            "findings_stored": len(self.findings),
            "handoffs_stored": len(self.handoffs),
            "checkpoints_created": len(self.checkpoints)
        }


class PromptFormatter:
    """Helper class for formatting prompts with data."""

    @staticmethod
    def format(template: str, **kwargs) -> str:
        """Format prompt template with provided data.

        Args:
            template: Prompt template string
            **kwargs: Data to inject into template

        Returns:
            Formatted prompt
        """
        # Simple string formatting
        # Can be enhanced with Jinja2 in Phase 8 if needed
        try:
            return template.format(**kwargs)
        except KeyError as e:
            raise ValueError(f"Missing template variable: {e}")
