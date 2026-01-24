"""DroidGuard AI CLI - Main entry point."""

import click

from .commands import scan, findings, report, devices
from .config import load_config, save_config, CLIConfig
from .formatters import print_success, print_info


@click.group()
@click.version_option(version="2.0.0", prog_name="DroidGuard AI")
def cli() -> None:
    """DroidGuard AI - Autonomous Android Security Testing Platform.

    Examples:
        # Start a new scan
        droidguard scan start <apk_id> <device_id> --watch

        # List all scans
        droidguard scan list

        # View scan status
        droidguard scan status <scan_id>

        # List findings
        droidguard findings list <scan_id> --severity critical

        # Generate report
        droidguard report generate <scan_id> --format pdf

        # List devices
        droidguard devices list
    """
    pass


@cli.command()
@click.option("--api-url", help="Backend API URL")
@click.option("--ws-url", help="WebSocket URL")
@click.option("--output-dir", help="Output directory for reports")
@click.option("--timeout", type=int, help="HTTP timeout in seconds")
def config(
    api_url: str,
    ws_url: str,
    output_dir: str,
    timeout: int,
) -> None:
    """Configure CLI settings.

    Examples:
        droidguard config --api-url http://localhost:8000
        droidguard config --output-dir ~/droidguard_reports
        droidguard config --timeout 60
    """
    current_config = load_config()

    # Update only provided values
    if api_url:
        current_config.api_url = api_url
    if ws_url:
        current_config.ws_url = ws_url
    if output_dir:
        from pathlib import Path
        current_config.output_dir = Path(output_dir)
    if timeout:
        current_config.timeout = timeout

    # Save configuration
    save_config(current_config)
    print_success("Configuration saved")

    # Display current config
    print_info(f"API URL: {current_config.api_url}")
    print_info(f"WebSocket URL: {current_config.ws_url}")
    print_info(f"Output Directory: {current_config.output_dir}")
    print_info(f"Timeout: {current_config.timeout}s")


# Add command groups
cli.add_command(scan)
cli.add_command(findings)
cli.add_command(report)
cli.add_command(devices)


def main() -> None:
    """Main entry point for CLI."""
    cli()


if __name__ == "__main__":
    main()
