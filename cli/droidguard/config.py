"""Configuration management for DroidGuard CLI."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field


class CLIConfig(BaseModel):
    """CLI configuration."""

    api_url: str = Field(default="http://localhost:8000")
    ws_url: str = Field(default="ws://localhost:8000")
    output_dir: Path = Field(default=Path.cwd() / "droidguard_reports")
    timeout: int = Field(default=30)

    class Config:
        arbitrary_types_allowed = True


def load_config() -> CLIConfig:
    """Load configuration from environment and .env file.

    Returns:
        CLIConfig instance with loaded configuration.
    """
    # Load from .env file if exists
    env_file = Path.home() / ".droidguard" / ".env"
    if env_file.exists():
        load_dotenv(env_file)

    # Load from environment with defaults
    return CLIConfig(
        api_url=os.getenv("DROIDGUARD_API_URL", "http://localhost:8000"),
        ws_url=os.getenv("DROIDGUARD_WS_URL", "ws://localhost:8000"),
        output_dir=Path(os.getenv("DROIDGUARD_OUTPUT_DIR", Path.cwd() / "droidguard_reports")),
        timeout=int(os.getenv("DROIDGUARD_TIMEOUT", "30")),
    )


def save_config(config: CLIConfig) -> None:
    """Save configuration to .env file.

    Args:
        config: Configuration to save.
    """
    env_dir = Path.home() / ".droidguard"
    env_dir.mkdir(parents=True, exist_ok=True)

    env_file = env_dir / ".env"
    with open(env_file, "w") as f:
        f.write(f"DROIDGUARD_API_URL={config.api_url}\n")
        f.write(f"DROIDGUARD_WS_URL={config.ws_url}\n")
        f.write(f"DROIDGUARD_OUTPUT_DIR={config.output_dir}\n")
        f.write(f"DROIDGUARD_TIMEOUT={config.timeout}\n")
