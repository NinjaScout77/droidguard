"""Frida CLI wrapper for dynamic instrumentation."""

import asyncio
from typing import Dict, Any, List, Optional

from ..base import MCPAdapter, ToolCapability
from ...core.config import settings


class FridaWrapper(MCPAdapter):
    """Wrapper for Frida command-line tool."""

    def __init__(self):
        """Initialize Frida wrapper."""
        super().__init__("frida", [
            ToolCapability.RUNTIME_HOOK,
            ToolCapability.PROCESS_MONITOR
        ])
        self.frida_path = settings.FRIDA_PATH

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
            method: Method name (inject_script, list_processes, etc.)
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
