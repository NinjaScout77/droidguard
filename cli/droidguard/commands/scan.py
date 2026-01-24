"""Scan management commands."""

from typing import Optional

import click
import httpx

from ..api_client import APIClient
from ..config import load_config
from ..formatters import (
    format_scan_list,
    format_scan_details,
    print_success,
    print_error,
    print_info,
)
from ..progress import track_scan_progress


@click.group()
def scan() -> None:
    """Manage scans."""
    pass


@scan.command("list")
@click.option("--format", "output_format", type=click.Choice(["table", "json"]), default="table")
def list_scans(output_format: str) -> None:
    """List all scans."""
    config = load_config()

    try:
        with APIClient(config) as client:
            scans = client.list_scans()
            format_scan_list(scans, output_format)
    except httpx.HTTPError as e:
        print_error(f"Failed to list scans: {e}")
        raise click.Abort()


@scan.command("status")
@click.argument("scan_id")
@click.option("--format", "output_format", type=click.Choice(["table", "json"]), default="table")
def scan_status(scan_id: str, output_format: str) -> None:
    """Get scan status."""
    config = load_config()

    try:
        with APIClient(config) as client:
            scan_data = client.get_scan(scan_id)
            format_scan_details(scan_data, output_format)
    except httpx.HTTPError as e:
        print_error(f"Failed to get scan status: {e}")
        raise click.Abort()


@scan.command("start")
@click.argument("apk_id")
@click.argument("device_id")
@click.option("--autonomy", type=click.Choice(["manual", "semi-auto", "full-auto"]), default="semi-auto")
@click.option("--category", "categories", multiple=True, help="Vulnerability categories to test")
@click.option("--watch", is_flag=True, help="Watch scan progress in real-time")
def start_scan(
    apk_id: str,
    device_id: str,
    autonomy: str,
    categories: tuple,
    watch: bool,
) -> None:
    """Start a new scan.

    Examples:
        droidguard scan start <apk_id> <device_id>
        droidguard scan start <apk_id> <device_id> --autonomy full-auto
        droidguard scan start <apk_id> <device_id> --category injection --category crypto
        droidguard scan start <apk_id> <device_id> --watch
    """
    config = load_config()

    try:
        with APIClient(config) as client:
            # Create scan
            print_info(f"Creating scan with autonomy level: {autonomy}")
            scan_data = client.create_scan(
                apk_id=apk_id,
                device_id=device_id,
                autonomy_level=autonomy,
                categories=list(categories) if categories else None,
            )
            scan_id = scan_data["id"]
            print_success(f"Created scan: {scan_id[:8]}")

            # Start scan
            print_info("Starting scan...")
            scan_data = client.start_scan(scan_id)
            print_success("Scan started")

            if watch:
                # Watch progress
                print_info("Watching scan progress (Ctrl+C to detach)...")
                track_scan_progress(config, scan_id)
            else:
                print_info(f"Use 'droidguard scan status {scan_id}' to check progress")
                print_info(f"Use 'droidguard scan watch {scan_id}' to watch real-time progress")

    except httpx.HTTPError as e:
        print_error(f"Failed to start scan: {e}")
        raise click.Abort()
    except KeyboardInterrupt:
        print_info("\nDetached from scan (scan continues in background)")


@scan.command("watch")
@click.argument("scan_id")
def watch_scan(scan_id: str) -> None:
    """Watch scan progress in real-time."""
    config = load_config()

    try:
        print_info(f"Watching scan progress (Ctrl+C to detach)...")
        track_scan_progress(config, scan_id)
    except KeyboardInterrupt:
        print_info("\nDetached from scan (scan continues in background)")


@scan.command("pause")
@click.argument("scan_id")
def pause_scan(scan_id: str) -> None:
    """Pause a running scan."""
    config = load_config()

    try:
        with APIClient(config) as client:
            scan_data = client.pause_scan(scan_id)
            print_success(f"Scan {scan_id[:8]} paused")
    except httpx.HTTPError as e:
        print_error(f"Failed to pause scan: {e}")
        raise click.Abort()


@scan.command("resume")
@click.argument("scan_id")
@click.option("--watch", is_flag=True, help="Watch scan progress in real-time")
def resume_scan(scan_id: str, watch: bool) -> None:
    """Resume a paused scan."""
    config = load_config()

    try:
        with APIClient(config) as client:
            scan_data = client.resume_scan(scan_id)
            print_success(f"Scan {scan_id[:8]} resumed")

            if watch:
                print_info("Watching scan progress (Ctrl+C to detach)...")
                track_scan_progress(config, scan_id)

    except httpx.HTTPError as e:
        print_error(f"Failed to resume scan: {e}")
        raise click.Abort()
    except KeyboardInterrupt:
        print_info("\nDetached from scan (scan continues in background)")


@scan.command("cancel")
@click.argument("scan_id")
@click.confirmation_option(prompt="Are you sure you want to cancel this scan?")
def cancel_scan(scan_id: str) -> None:
    """Cancel a scan."""
    config = load_config()

    try:
        with APIClient(config) as client:
            scan_data = client.cancel_scan(scan_id)
            print_success(f"Scan {scan_id[:8]} cancelled")
    except httpx.HTTPError as e:
        print_error(f"Failed to cancel scan: {e}")
        raise click.Abort()
