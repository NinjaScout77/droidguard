"""JADX CLI wrapper for Java/Kotlin decompilation."""

import asyncio
import os
from typing import Dict, Any, List, Optional

from ..base import MCPAdapter, ToolCapability
from ...core.config import settings


class JADXWrapper(MCPAdapter):
    """Wrapper for JADX command-line tool."""

    def __init__(self):
        """Initialize JADX wrapper."""
        super().__init__("jadx", [
            ToolCapability.CODE_ANALYSIS,
            ToolCapability.APK_DECOMPILE
        ])
        self.jadx_path = settings.JADX_PATH

    async def health_check(self) -> bool:
        """Check if JADX is available.

        Returns:
            True if JADX is installed and accessible
        """
        try:
            process = await asyncio.create_subprocess_exec(
                self.jadx_path,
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
        """Execute JADX operation.

        Args:
            method: Method name (decompile, search, list_classes, etc.)
            params: Method parameters

        Returns:
            Operation result

        Raises:
            Exception: If operation fails
        """
        if method == "decompile":
            return await self._decompile(
                apk_path=params.get("apk_path"),
                output_dir=params.get("output_dir")
            )
        elif method == "search":
            return await self._search(
                apk_path=params.get("apk_path"),
                pattern=params.get("pattern"),
                output_dir=params.get("output_dir")
            )
        elif method == "list_classes":
            return await self._list_classes(
                output_dir=params.get("output_dir")
            )
        elif method == "list_smali_files":
            # Alias for compatibility with attack agent
            return await self._list_classes(
                output_dir=params.get("project_dir")
            )
        else:
            raise ValueError(f"Unknown method: {method}")

    async def _decompile(
        self,
        apk_path: str,
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """Decompile APK to Java source code.

        Args:
            apk_path: Path to APK file
            output_dir: Output directory (default: apk_path + "_jadx")

        Returns:
            Decompilation result
        """
        if not output_dir:
            output_dir = f"{apk_path}_jadx"

        cmd = [
            self.jadx_path,
            "-d", output_dir,
            "--no-res",           # Skip resources
            "--no-debug-info",    # Remove debug info
            apk_path
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=300.0  # 5 minutes for large APKs
            )

            return {
                "success": process.returncode == 0,
                "output_dir": output_dir,
                "stdout": stdout.decode('utf-8', errors='ignore'),
                "stderr": stderr.decode('utf-8', errors='ignore'),
                "returncode": process.returncode
            }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "success": False,
                "error": "Decompilation timed out after 5 minutes"
            }

    async def _search(
        self,
        apk_path: str,
        pattern: str,
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """Search for pattern in decompiled code.

        Args:
            apk_path: Path to APK file
            pattern: Search pattern (regex)
            output_dir: Decompiled code directory

        Returns:
            Search results
        """
        # First decompile if output_dir not provided
        if not output_dir:
            decompile_result = await self._decompile(apk_path)
            if not decompile_result["success"]:
                return decompile_result
            output_dir = decompile_result["output_dir"]

        # Use grep to search in decompiled Java files
        cmd = [
            "grep",
            "-r",
            "-n",
            "-i",  # Case insensitive
            pattern,
            output_dir
        ]

        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=30.0
            )

            # Parse grep output
            matches = []
            for line in stdout.decode('utf-8', errors='ignore').split('\n'):
                if line.strip():
                    parts = line.split(':', 2)
                    if len(parts) >= 3:
                        matches.append({
                            "file": parts[0],
                            "line": parts[1],
                            "content": parts[2]
                        })

            return {
                "success": True,
                "matches": matches,
                "count": len(matches)
            }
        except asyncio.TimeoutError:
            process.kill()
            return {
                "success": False,
                "error": "Search timed out after 30 seconds"
            }

    async def _list_classes(self, output_dir: str) -> Dict[str, Any]:
        """List all Java class files in decompiled output.

        Args:
            output_dir: Decompiled code directory

        Returns:
            List of class files
        """
        classes = []

        if not os.path.exists(output_dir):
            return {
                "success": False,
                "error": f"Output directory not found: {output_dir}"
            }

        # Walk through directory and find all .java files
        for root, dirs, files in os.walk(output_dir):
            for file in files:
                if file.endswith('.java'):
                    full_path = os.path.join(root, file)
                    # Get relative path
                    rel_path = os.path.relpath(full_path, output_dir)
                    # Convert to class name
                    class_name = rel_path.replace(os.sep, '.').replace('.java', '')
                    classes.append({
                        "class_name": class_name,
                        "file_path": full_path,
                        "file_name": file
                    })

        return {
            "success": True,
            "classes": classes,
            "files": [c["class_name"] for c in classes],  # For compatibility
            "count": len(classes)
        }
