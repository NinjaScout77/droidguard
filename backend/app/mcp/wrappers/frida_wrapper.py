"""Frida CLI wrapper for dynamic instrumentation.

INTEGRATION: This wrapper integrates with the android-pentest skill installed at:
/Users/pradeepsuvarna/.claude/skills/android-pentest

The skill provides:
- Pre-built Frida scripts (ssl_pinning_bypass.js, root_bypass.js, crypto_hooks.js, etc.)
- Battle-tested hooking capabilities
- Comprehensive security testing scripts

We delegate to the skill's capabilities while maintaining our MCP adapter interface.
"""

import asyncio
import os
from typing import Dict, Any, List, Optional
from pathlib import Path

from ..base import MCPAdapter, ToolCapability
from ...core.config import settings


class FridaWrapper(MCPAdapter):
    """Wrapper for Frida command-line tool with android-pentest skill integration."""

    # Path to android-pentest skill's Frida scripts
    SKILL_SCRIPTS_PATH = Path("/Users/pradeepsuvarna/.claude/skills/android-pentest/scripts")

    def __init__(self):
        """Initialize Frida wrapper."""
        super().__init__("frida", [
            ToolCapability.RUNTIME_HOOK,
            ToolCapability.PROCESS_MONITOR
        ])
        self.frida_path = settings.FRIDA_PATH
        self._verify_skill_scripts()

    def _verify_skill_scripts(self) -> None:
        """Verify android-pentest skill scripts are available."""
        if not self.SKILL_SCRIPTS_PATH.exists():
            import logging
            logging.warning(
                f"android-pentest skill scripts not found at {self.SKILL_SCRIPTS_PATH}. "
                "Pre-built scripts will not be available."
            )

    def get_skill_script_path(self, script_name: str) -> Optional[str]:
        """Get path to android-pentest skill's pre-built script.

        Args:
            script_name: Name of the script (e.g., "ssl_pinning_bypass.js")

        Returns:
            Full path to script if it exists, None otherwise
        """
        script_path = self.SKILL_SCRIPTS_PATH / script_name
        return str(script_path) if script_path.exists() else None

    async def health_check(self) -> bool:
        """Check if Frida is available.

        Returns:
            True if Frida is installed and accessible
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self.frida_path,
                "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=5.0
            )
            return process.returncode == 0
        except Exception:
            return False

    async def call(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Frida operation.

        Args:
            method: Method name (inject_script, list_processes, spawn, bypass_ssl,
                    bypass_root, hook_crypto, etc.)
            params: Method parameters

        Returns:
            Operation result

        Raises:
            Exception: If operation fails
        """
        if method == "inject_script":
            return await self._inject_script(
                package=params.get("package"),
                script_path=params.get("script_path"),
                script_code=params.get("script_code"),
                device=params.get("device", "usb")
            )
        elif method == "list_processes":
            return await self._list_processes(
                device=params.get("device", "usb")
            )
        elif method == "spawn":
            return await self._spawn(
                package=params.get("package"),
                device=params.get("device", "usb")
            )
        elif method == "bypass_ssl":
            return await self.bypass_ssl_pinning(
                package=params.get("package"),
                device=params.get("device", "usb")
            )
        elif method == "bypass_root":
            return await self.bypass_root_detection(
                package=params.get("package"),
                device=params.get("device", "usb")
            )
        elif method == "hook_crypto":
            return await self.hook_crypto_operations(
                package=params.get("package"),
                device=params.get("device", "usb")
            )
        elif method == "hook_keystore":
            return await self.hook_keystore(
                package=params.get("package"),
                device=params.get("device", "usb")
            )
        else:
            raise ValueError(f"Unknown method: {method}")

    async def _inject_script(
        self,
        package: str,
        script_path: Optional[str] = None,
        script_code: Optional[str] = None,
        device: str = "usb"
    ) -> Dict[str, Any]:
        """Inject Frida script into running process.

        Args:
            package: Package name to attach to
            script_path: Path to Frida script file
            script_code: Inline Frida script code
            device: Device ID or 'usb'

        Returns:
            Script execution output
        """
        if not script_path and not script_code:
            raise ValueError("Either script_path or script_code must be provided")

        cmd = [
            self.frida_path,
            "-D", device,
            "-n", package,
            "--no-pause"
        ]

        if script_path:
            cmd.extend(["-l", script_path])
        elif script_code:
            # Write script to temp file
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                f.write(script_code)
                temp_path = f.name
            cmd.extend(["-l", temp_path])

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            # Wait for script to execute (timeout after 30 seconds)
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=30.0
            )

            return {
                "success": process.returncode == 0,
                "stdout": stdout.decode('utf-8', errors='ignore'),
                "stderr": stderr.decode('utf-8', errors='ignore'),
                "returncode": process.returncode
            }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "success": False,
                "error": "Script execution timed out after 30 seconds"
            }
        finally:
            # Clean up temp file if used
            if script_code:
                import os
                try:
                    os.unlink(temp_path)
                except:
                    pass

    async def _list_processes(self, device: str = "usb") -> Dict[str, Any]:
        """List running processes on device.

        Args:
            device: Device ID or 'usb'

        Returns:
            List of processes
        """
        cmd = [
            self.frida_path,
            "-D", device,
            "ps"
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=10.0
        )

        return {
            "success": process.returncode == 0,
            "processes": stdout.decode('utf-8', errors='ignore'),
            "error": stderr.decode('utf-8', errors='ignore') if stderr else None
        }

    async def _spawn(self, package: str, device: str = "usb") -> Dict[str, Any]:
        """Spawn application with Frida attached.

        Args:
            package: Package name to spawn
            device: Device ID or 'usb'

        Returns:
            Spawn result
        """
        cmd = [
            self.frida_path,
            "-D", device,
            "-f", package,
            "--no-pause"
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=15.0
        )

        return {
            "success": process.returncode == 0,
            "stdout": stdout.decode('utf-8', errors='ignore'),
            "stderr": stderr.decode('utf-8', errors='ignore')
        }

    # ============================================================================
    # ANDROID-PENTEST SKILL INTEGRATION
    # Methods below leverage pre-built scripts from the android-pentest skill
    # ============================================================================

    async def bypass_ssl_pinning(
        self,
        package: str,
        device: str = "usb"
    ) -> Dict[str, Any]:
        """Bypass SSL pinning using android-pentest skill's script.

        Uses the skill's universal SSL pinning bypass script that hooks:
        - SSLContext
        - TrustManager
        - OkHttp CertificatePinner
        - Network Security Config

        Args:
            package: Package name to target
            device: Device ID or 'usb'

        Returns:
            Bypass result with hooked methods
        """
        script_path = self.get_skill_script_path("ssl_pinning_bypass.js")
        if not script_path:
            return {
                "success": False,
                "error": "ssl_pinning_bypass.js not found in android-pentest skill"
            }

        return await self._inject_script(
            package=package,
            script_path=script_path,
            device=device
        )

    async def bypass_root_detection(
        self,
        package: str,
        device: str = "usb"
    ) -> Dict[str, Any]:
        """Bypass root detection using android-pentest skill's script.

        Uses the skill's comprehensive root detection bypass that handles:
        - File checks (/system/bin/su, etc.)
        - Build.TAGS checks
        - RootBeer library
        - SafetyNet detection
        - Process checks

        Args:
            package: Package name to target
            device: Device ID or 'usb'

        Returns:
            Bypass result
        """
        script_path = self.get_skill_script_path("root_bypass.js")
        if not script_path:
            return {
                "success": False,
                "error": "root_bypass.js not found in android-pentest skill"
            }

        return await self._inject_script(
            package=package,
            script_path=script_path,
            device=device
        )

    async def hook_crypto_operations(
        self,
        package: str,
        device: str = "usb"
    ) -> Dict[str, Any]:
        """Hook cryptographic operations using android-pentest skill's script.

        Monitors:
        - Cipher operations (algorithms, modes, keys)
        - KeyGenerator usage
        - SecretKeySpec creation
        - MessageDigest operations
        - Signature operations

        Args:
            package: Package name to target
            device: Device ID or 'usb'

        Returns:
            Hooking result with crypto operation logs
        """
        script_path = self.get_skill_script_path("crypto_hooks.js")
        if not script_path:
            return {
                "success": False,
                "error": "crypto_hooks.js not found in android-pentest skill"
            }

        return await self._inject_script(
            package=package,
            script_path=script_path,
            device=device
        )

    async def hook_keystore(
        self,
        package: str,
        device: str = "usb"
    ) -> Dict[str, Any]:
        """Hook Android Keystore operations using android-pentest skill's script.

        Monitors:
        - Key generation
        - Key usage
        - Keystore entries
        - Biometric authentication

        Args:
            package: Package name to target
            device: Device ID or 'usb'

        Returns:
            Hooking result with keystore operation logs
        """
        script_path = self.get_skill_script_path("keystore_hooks.js")
        if not script_path:
            return {
                "success": False,
                "error": "keystore_hooks.js not found in android-pentest skill"
            }

        return await self._inject_script(
            package=package,
            script_path=script_path,
            device=device
        )

    async def trace_methods(
        self,
        package: str,
        class_pattern: str = "*",
        method_pattern: str = "*",
        device: str = "usb"
    ) -> Dict[str, Any]:
        """Trace method calls using android-pentest skill's script.

        Args:
            package: Package name to target
            class_pattern: Class name pattern (wildcards supported)
            method_pattern: Method name pattern (wildcards supported)
            device: Device ID or 'usb'

        Returns:
            Tracing result
        """
        script_path = self.get_skill_script_path("method_tracer.js")
        if not script_path:
            return {
                "success": False,
                "error": "method_tracer.js not found in android-pentest skill"
            }

        # Modify script to use provided patterns
        # For now, use script as-is
        return await self._inject_script(
            package=package,
            script_path=script_path,
            device=device
        )
