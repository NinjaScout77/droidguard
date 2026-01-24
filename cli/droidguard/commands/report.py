"""Report generation commands."""

from pathlib import Path
from typing import Optional

import click
import httpx

from ..api_client import APIClient
from ..config import load_config
from ..formatters import print_success, print_error, print_info


@click.group()
def report() -> None:
    """Generate and download reports."""
    pass


@report.command("generate")
@click.argument("scan_id")
@click.option(
    "--format",
    "report_format",
    type=click.Choice(["markdown", "html", "pdf", "json"]),
    default="markdown",
    help="Report format",
)
@click.option("--output", "output_file", type=click.Path(), help="Output file path")
def generate_report(
    scan_id: str,
    report_format: str,
    output_file: Optional[str],
) -> None:
    """Generate and download scan report.

    Examples:
        droidguard report generate <scan_id>
        droidguard report generate <scan_id> --format pdf
        droidguard report generate <scan_id> --format html --output report.html
    """
    config = load_config()

    try:
        with APIClient(config) as client:
            print_info(f"Downloading {report_format} report for scan {scan_id[:8]}...")

            # Download report
            report_content = client.download_report(scan_id, report_format)

            # Determine output file
            if output_file:
                output_path = Path(output_file)
            else:
                config.output_dir.mkdir(parents=True, exist_ok=True)
                extension = {
                    "markdown": "md",
                    "html": "html",
                    "pdf": "pdf",
                    "json": "json",
                }.get(report_format, "txt")
                output_path = config.output_dir / f"report_{scan_id[:8]}.{extension}"

            # Write to file
            with open(output_path, "wb") as f:
                f.write(report_content)

            print_success(f"Report saved to {output_path}")

    except httpx.HTTPError as e:
        print_error(f"Failed to download report: {e}")
        raise click.Abort()
    except IOError as e:
        print_error(f"Failed to write file: {e}")
        raise click.Abort()


@report.command("download")
@click.argument("scan_id")
@click.option(
    "--format",
    "report_format",
    type=click.Choice(["markdown", "html", "pdf", "json"]),
    default="markdown",
    help="Report format",
)
@click.option("--output", "output_file", type=click.Path(), help="Output file path")
def download_report(
    scan_id: str,
    report_format: str,
    output_file: Optional[str],
) -> None:
    """Download scan report (alias for generate).

    Examples:
        droidguard report download <scan_id>
        droidguard report download <scan_id> --format pdf
    """
    # Call generate_report
    ctx = click.get_current_context()
    ctx.invoke(generate_report, scan_id=scan_id, report_format=report_format, output_file=output_file)
