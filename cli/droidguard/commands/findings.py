"""Finding management commands."""

import json
from pathlib import Path
from typing import Optional

import click
import httpx

from ..api_client import APIClient
from ..config import load_config
from ..formatters import (
    format_finding_list,
    format_finding_details,
    print_success,
    print_error,
    print_info,
)


@click.group()
def findings() -> None:
    """Manage findings."""
    pass


@findings.command("list")
@click.argument("scan_id")
@click.option("--severity", type=click.Choice(["critical", "high", "medium", "low", "info"]))
@click.option("--category", help="Filter by category (e.g., injection, crypto)")
@click.option("--format", "output_format", type=click.Choice(["table", "json"]), default="table")
def list_findings(
    scan_id: str,
    severity: Optional[str],
    category: Optional[str],
    output_format: str,
) -> None:
    """List findings for a scan.

    Examples:
        droidguard findings list <scan_id>
        droidguard findings list <scan_id> --severity critical
        droidguard findings list <scan_id> --category injection
        droidguard findings list <scan_id> --format json
    """
    config = load_config()

    try:
        with APIClient(config) as client:
            findings_list = client.list_findings(
                scan_id=scan_id,
                severity=severity,
                category=category,
            )
            format_finding_list(findings_list, output_format)
    except httpx.HTTPError as e:
        print_error(f"Failed to list findings: {e}")
        raise click.Abort()


@findings.command("show")
@click.argument("scan_id")
@click.argument("finding_id")
@click.option("--format", "output_format", type=click.Choice(["table", "json"]), default="table")
def show_finding(scan_id: str, finding_id: str, output_format: str) -> None:
    """Show finding details.

    Examples:
        droidguard findings show <scan_id> <finding_id>
        droidguard findings show <scan_id> <finding_id> --format json
    """
    config = load_config()

    try:
        with APIClient(config) as client:
            finding = client.get_finding(scan_id, finding_id)
            format_finding_details(finding, output_format)
    except httpx.HTTPError as e:
        print_error(f"Failed to get finding: {e}")
        raise click.Abort()


@findings.command("export")
@click.argument("scan_id")
@click.option("--severity", type=click.Choice(["critical", "high", "medium", "low", "info"]))
@click.option("--category", help="Filter by category")
@click.option("--output", "output_file", type=click.Path(), help="Output file path")
def export_findings(
    scan_id: str,
    severity: Optional[str],
    category: Optional[str],
    output_file: Optional[str],
) -> None:
    """Export findings to JSON file.

    Examples:
        droidguard findings export <scan_id>
        droidguard findings export <scan_id> --severity critical
        droidguard findings export <scan_id> --output findings.json
    """
    config = load_config()

    try:
        with APIClient(config) as client:
            findings_list = client.list_findings(
                scan_id=scan_id,
                severity=severity,
                category=category,
            )

            # Determine output file
            if output_file:
                output_path = Path(output_file)
            else:
                config.output_dir.mkdir(parents=True, exist_ok=True)
                output_path = config.output_dir / f"findings_{scan_id[:8]}.json"

            # Write to file
            with open(output_path, "w") as f:
                json.dump(findings_list, f, indent=2)

            print_success(f"Exported {len(findings_list)} findings to {output_path}")

    except httpx.HTTPError as e:
        print_error(f"Failed to export findings: {e}")
        raise click.Abort()
    except IOError as e:
        print_error(f"Failed to write file: {e}")
        raise click.Abort()
