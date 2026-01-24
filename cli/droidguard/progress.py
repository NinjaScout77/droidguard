"""WebSocket progress tracking for CLI."""

import asyncio
import json
from typing import Optional

import websockets
from rich.console import Console
from rich.live import Live
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from .config import CLIConfig

console = Console()


class ScanProgressTracker:
    """Track scan progress via WebSocket."""

    def __init__(self, config: CLIConfig, scan_id: str):
        """Initialize progress tracker.

        Args:
            config: CLI configuration.
            scan_id: Scan ID to track.
        """
        self.config = config
        self.scan_id = scan_id
        self.ws_url = f"{config.ws_url}/ws?scan_id={scan_id}"
        self.progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
        )
        self.task_id: Optional[int] = None

    async def connect_and_track(self) -> None:
        """Connect to WebSocket and track progress."""
        try:
            async with websockets.connect(self.ws_url) as websocket:
                console.print(f"[green]Connected to scan {self.scan_id[:8]}...[/green]")

                with Live(self.progress, console=console, refresh_per_second=4):
                    self.task_id = self.progress.add_task(
                        "Initializing...", total=100
                    )

                    async for message in websocket:
                        await self._handle_message(message)

        except websockets.exceptions.WebSocketException as e:
            console.print(f"[red]WebSocket error: {e}[/red]")
        except Exception as e:
            console.print(f"[red]Unexpected error: {e}[/red]")

    async def _handle_message(self, message: str) -> None:
        """Handle WebSocket message.

        Args:
            message: WebSocket message as JSON string.
        """
        try:
            data = json.loads(message)
            event_type = data.get("type")

            if event_type == "scan.progress":
                # Update progress bar
                progress_value = data.get("data", {}).get("progress", 0)
                state = data.get("data", {}).get("state", "unknown")
                description = f"[cyan]{state}[/cyan]"

                if self.task_id is not None:
                    self.progress.update(
                        self.task_id,
                        completed=progress_value,
                        description=description,
                    )

            elif event_type == "state_changed":
                # State transition
                new_state = data.get("data", {}).get("state", "unknown")
                console.print(f"[blue]→[/blue] Phase: {new_state}")

            elif event_type == "finding.discovered":
                # New finding
                finding = data.get("data", {})
                severity = finding.get("severity", "unknown")
                title = finding.get("title", "Unknown finding")
                console.print(
                    f"[red]🔍 Finding:[/red] [{severity.upper()}] {title}"
                )

            elif event_type == "decision_gate_entered":
                # Decision gate
                console.print(
                    "[yellow]⏸ Decision Gate:[/yellow] User approval required"
                )
                console.print(
                    "Use 'droidguard findings list <scan_id>' to review findings"
                )
                console.print(
                    "Use 'droidguard scan approve <scan_id>' to submit decisions"
                )

            elif event_type == "scan_completed":
                # Scan completed
                if self.task_id is not None:
                    self.progress.update(
                        self.task_id,
                        completed=100,
                        description="[green]Completed[/green]",
                    )
                console.print("[green]✓ Scan completed successfully[/green]")

            elif event_type == "scan_failed":
                # Scan failed
                error = data.get("data", {}).get("error", "Unknown error")
                console.print(f"[red]✗ Scan failed: {error}[/red]")

        except json.JSONDecodeError:
            console.print(f"[yellow]Invalid message received: {message}[/yellow]")


def track_scan_progress(config: CLIConfig, scan_id: str) -> None:
    """Track scan progress synchronously.

    Args:
        config: CLI configuration.
        scan_id: Scan ID to track.
    """
    tracker = ScanProgressTracker(config, scan_id)
    asyncio.run(tracker.connect_and_track())
