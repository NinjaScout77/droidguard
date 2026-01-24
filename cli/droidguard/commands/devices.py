"""Device management commands."""

import click
import httpx

from ..api_client import APIClient
from ..config import load_config
from ..formatters import (
    format_device_list,
    format_device_details,
    print_error,
)


@click.group()
def devices() -> None:
    """Manage devices."""
    pass


@devices.command("list")
@click.option("--format", "output_format", type=click.Choice(["table", "json"]), default="table")
def list_devices(output_format: str) -> None:
    """List all devices.

    Examples:
        droidguard devices list
        droidguard devices list --format json
    """
    config = load_config()

    try:
        with APIClient(config) as client:
            devices_list = client.list_devices()
            format_device_list(devices_list, output_format)
    except httpx.HTTPError as e:
        print_error(f"Failed to list devices: {e}")
        raise click.Abort()


@devices.command("info")
@click.argument("device_id")
@click.option("--format", "output_format", type=click.Choice(["table", "json"]), default="table")
def device_info(device_id: str, output_format: str) -> None:
    """Show device details.

    Examples:
        droidguard devices info <device_id>
        droidguard devices info <device_id> --format json
    """
    config = load_config()

    try:
        with APIClient(config) as client:
            device = client.get_device(device_id)
            format_device_details(device, output_format)
    except httpx.HTTPError as e:
        print_error(f"Failed to get device info: {e}")
        raise click.Abort()
