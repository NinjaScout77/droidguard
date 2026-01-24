"""Rich output formatters for CLI."""

import json
from typing import Any, Dict, List

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from rich.tree import Tree

console = Console()


def format_scan_list(scans: List[Dict[str, Any]], output_format: str = "table") -> None:
    """Format and print scan list.

    Args:
        scans: List of scan dictionaries.
        output_format: Output format (table or json).
    """
    if output_format == "json":
        console.print_json(json.dumps(scans, indent=2))
        return

    if not scans:
        console.print("[yellow]No scans found[/yellow]")
        return

    table = Table(title="Scans")
    table.add_column("ID", style="cyan")
    table.add_column("APK Name", style="green")
    table.add_column("Status", style="magenta")
    table.add_column("Progress", style="blue")
    table.add_column("Findings", style="red")
    table.add_column("Created", style="white")

    for scan in scans:
        status_color = {
            "pending": "yellow",
            "running": "blue",
            "paused": "orange",
            "completed": "green",
            "failed": "red",
            "cancelled": "gray",
        }.get(scan.get("status", ""), "white")

        table.add_row(
            scan.get("id", "")[:8],
            scan.get("apk_name") or scan.get("package_name", "N/A"),
            f"[{status_color}]{scan.get('status', 'N/A')}[/{status_color}]",
            f"{scan.get('progress', 0)}%",
            str(scan.get("findings_count", 0)),
            scan.get("created_at", "N/A")[:19],
        )

    console.print(table)


def format_scan_details(scan: Dict[str, Any], output_format: str = "table") -> None:
    """Format and print scan details.

    Args:
        scan: Scan dictionary.
        output_format: Output format (table or json).
    """
    if output_format == "json":
        console.print_json(json.dumps(scan, indent=2))
        return

    # Basic info
    info_table = Table(title=f"Scan: {scan.get('id', 'N/A')[:8]}", show_header=False)
    info_table.add_column("Field", style="cyan")
    info_table.add_column("Value", style="white")

    info_table.add_row("APK Name", scan.get("apk_name") or scan.get("package_name", "N/A"))
    info_table.add_row("Status", scan.get("status", "N/A"))
    info_table.add_row("Current Phase", scan.get("current_phase", "N/A"))
    info_table.add_row("Progress", f"{scan.get('progress', 0)}%")
    info_table.add_row("Autonomy Level", scan.get("autonomy_level", "N/A"))
    info_table.add_row("Device ID", scan.get("device_id", "N/A")[:8])
    info_table.add_row("Created", scan.get("created_at", "N/A")[:19])

    if scan.get("started_at"):
        info_table.add_row("Started", scan["started_at"][:19])
    if scan.get("completed_at"):
        info_table.add_row("Completed", scan["completed_at"][:19])
    if scan.get("error_message"):
        info_table.add_row("Error", f"[red]{scan['error_message']}[/red]")

    console.print(info_table)

    # Findings summary
    if scan.get("findings_count", 0) > 0:
        findings_table = Table(title="Findings Summary")
        findings_table.add_column("Severity", style="cyan")
        findings_table.add_column("Count", style="white")

        findings_table.add_row("Critical", str(scan.get("critical_count", 0)))
        findings_table.add_row("High", str(scan.get("high_count", 0)))
        findings_table.add_row("Total", str(scan.get("findings_count", 0)))

        console.print(findings_table)


def format_finding_list(findings: List[Dict[str, Any]], output_format: str = "table") -> None:
    """Format and print finding list.

    Args:
        findings: List of finding dictionaries.
        output_format: Output format (table or json).
    """
    if output_format == "json":
        console.print_json(json.dumps(findings, indent=2))
        return

    if not findings:
        console.print("[yellow]No findings found[/yellow]")
        return

    table = Table(title="Findings")
    table.add_column("ID", style="cyan")
    table.add_column("Title", style="green")
    table.add_column("Severity", style="magenta")
    table.add_column("Category", style="blue")
    table.add_column("Agent", style="yellow")

    for finding in findings:
        severity_color = {
            "critical": "red bold",
            "high": "red",
            "medium": "yellow",
            "low": "blue",
            "info": "white",
        }.get(finding.get("severity", ""), "white")

        table.add_row(
            finding.get("id", "")[:8],
            finding.get("title", "N/A")[:50],
            f"[{severity_color}]{finding.get('severity', 'N/A').upper()}[/{severity_color}]",
            finding.get("category", "N/A"),
            finding.get("agent", "N/A"),
        )

    console.print(table)


def format_finding_details(finding: Dict[str, Any], output_format: str = "table") -> None:
    """Format and print finding details.

    Args:
        finding: Finding dictionary.
        output_format: Output format (table or json).
    """
    if output_format == "json":
        console.print_json(json.dumps(finding, indent=2))
        return

    severity_color = {
        "critical": "red bold",
        "high": "red",
        "medium": "yellow",
        "low": "blue",
        "info": "white",
    }.get(finding.get("severity", ""), "white")

    # Header panel
    header = f"[{severity_color}]{finding.get('severity', 'N/A').upper()}[/{severity_color}] - {finding.get('title', 'N/A')}"
    console.print(Panel(header, title=f"Finding: {finding.get('id', 'N/A')[:8]}"))

    # Details table
    details_table = Table(show_header=False)
    details_table.add_column("Field", style="cyan")
    details_table.add_column("Value", style="white")

    details_table.add_row("Category", finding.get("category", "N/A"))
    details_table.add_row("Agent", finding.get("agent", "N/A"))
    details_table.add_row("Confidence", f"{finding.get('confidence', 0)}%")
    details_table.add_row("CVSS Score", str(finding.get("cvss_score", "N/A")))

    console.print(details_table)

    # Description
    if finding.get("description"):
        console.print("\n[bold]Description:[/bold]")
        console.print(finding["description"])

    # Evidence
    if finding.get("evidence"):
        console.print("\n[bold]Evidence:[/bold]")
        console.print_json(json.dumps(finding["evidence"], indent=2))

    # Remediation
    if finding.get("remediation"):
        console.print("\n[bold]Remediation:[/bold]")
        console.print(finding["remediation"])

    # PoC
    if finding.get("poc_script"):
        console.print("\n[bold]Proof of Concept:[/bold]")
        syntax = Syntax(finding["poc_script"], "python", theme="monokai", line_numbers=True)
        console.print(syntax)


def format_device_list(devices: List[Dict[str, Any]], output_format: str = "table") -> None:
    """Format and print device list.

    Args:
        devices: List of device dictionaries.
        output_format: Output format (table or json).
    """
    if output_format == "json":
        console.print_json(json.dumps(devices, indent=2))
        return

    if not devices:
        console.print("[yellow]No devices found[/yellow]")
        return

    table = Table(title="Devices")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Type", style="blue")
    table.add_column("Status", style="magenta")
    table.add_column("OS Version", style="yellow")

    for device in devices:
        status_color = {
            "online": "green",
            "offline": "red",
            "busy": "yellow",
        }.get(device.get("status", ""), "white")

        table.add_row(
            device.get("id", "")[:8],
            device.get("name", "N/A"),
            device.get("type", "N/A"),
            f"[{status_color}]{device.get('status', 'N/A')}[/{status_color}]",
            device.get("os_version", "N/A"),
        )

    console.print(table)


def format_device_details(device: Dict[str, Any], output_format: str = "table") -> None:
    """Format and print device details.

    Args:
        device: Device dictionary.
        output_format: Output format (table or json).
    """
    if output_format == "json":
        console.print_json(json.dumps(device, indent=2))
        return

    # Basic info
    info_table = Table(title=f"Device: {device.get('name', 'N/A')}", show_header=False)
    info_table.add_column("Field", style="cyan")
    info_table.add_column("Value", style="white")

    info_table.add_row("ID", device.get("id", "N/A"))
    info_table.add_row("Name", device.get("name", "N/A"))
    info_table.add_row("Type", device.get("type", "N/A"))
    info_table.add_row("Status", device.get("status", "N/A"))
    info_table.add_row("OS Version", device.get("os_version", "N/A"))
    info_table.add_row("API Level", str(device.get("api_level", "N/A")))
    info_table.add_row("Architecture", device.get("architecture", "N/A"))
    info_table.add_row("Rooted", str(device.get("is_rooted", False)))

    console.print(info_table)

    # Capabilities
    if device.get("capabilities"):
        console.print("\n[bold]Capabilities:[/bold]")
        tree = Tree("Capabilities")
        for capability in device["capabilities"]:
            tree.add(capability)
        console.print(tree)


def print_success(message: str) -> None:
    """Print success message.

    Args:
        message: Success message.
    """
    console.print(f"[green]✓[/green] {message}")


def print_error(message: str) -> None:
    """Print error message.

    Args:
        message: Error message.
    """
    console.print(f"[red]✗[/red] {message}")


def print_info(message: str) -> None:
    """Print info message.

    Args:
        message: Info message.
    """
    console.print(f"[blue]ℹ[/blue] {message}")


def print_warning(message: str) -> None:
    """Print warning message.

    Args:
        message: Warning message.
    """
    console.print(f"[yellow]⚠[/yellow] {message}")
