# DroidGuard AI v2.0 - MCP Server Registry

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: ARCHITECTURE.md
```

---

## 1. MCP ARCHITECTURE OVERVIEW

### Tool Router Pattern

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              TOOL ROUTER                                     │
│                                                                              │
│  Agent Request: "I need to hook a method at runtime"                        │
│         │                                                                    │
│         ▼                                                                    │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  CAPABILITY LOOKUP                                                   │   │
│  │  Required: ["hook_method", "runtime_interaction"]                    │   │
│  │  Match: frida-mcp (score: 1.0)                                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│         │                                                                    │
│         ▼                                                                    │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │  FRIDA-MCP                                                           │   │
│  │  Transport: stdio                                                    │   │
│  │  Command: frida-mcp --package {package_name}                         │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Base MCP Adapter

```python
# File: backend/app/mcp/base.py

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
import asyncio
import json


@dataclass
class MCPCapability:
    """Describes a capability provided by an MCP server."""
    name: str
    description: str
    parameters: Dict[str, Any]
    returns: str


@dataclass
class MCPServerConfig:
    """Configuration for an MCP server."""
    name: str
    command: str
    args: List[str]
    transport: str  # "stdio" | "http"
    capabilities: List[MCPCapability]
    timeout: int = 60
    env: Dict[str, str] = None


class BaseMCPAdapter(ABC):
    """Base adapter for MCP communication."""
    
    def __init__(self, config: MCPServerConfig):
        self.config = config
        self.process: Optional[asyncio.subprocess.Process] = None
        self._request_id = 0
    
    async def start(self) -> None:
        """Start the MCP server process."""
        self.process = await asyncio.create_subprocess_exec(
            self.config.command,
            *self.config.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=self.config.env
        )
    
    async def stop(self) -> None:
        """Stop the MCP server process."""
        if self.process:
            self.process.terminate()
            await self.process.wait()
    
    async def call(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make a JSON-RPC 2.0 call to the MCP server."""
        self._request_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self._request_id,
            "method": method,
            "params": params
        }
        
        # Send request
        request_bytes = (json.dumps(request) + "\n").encode()
        self.process.stdin.write(request_bytes)
        await self.process.stdin.drain()
        
        # Read response
        response_line = await asyncio.wait_for(
            self.process.stdout.readline(),
            timeout=self.config.timeout
        )
        response = json.loads(response_line.decode())
        
        if "error" in response:
            raise MCPError(response["error"])
        
        return response.get("result", {})
    
    def get_capabilities(self) -> List[str]:
        """Get list of capability names."""
        return [cap.name for cap in self.config.capabilities]


class MCPError(Exception):
    """Error from MCP server."""
    pass
```

---

## 2. MCP SERVER REGISTRY

### Phase 1: Core Tools

#### android-mcp
```yaml
Name: android-mcp
Repository: anthropics/android-mcp-server
Stars: 608
Transport: stdio
Command: android-mcp

Capabilities:
  - name: execute_adb_command
    description: Execute arbitrary ADB command
    parameters:
      command: string
    returns: command output
    
  - name: get_screenshot
    description: Capture device screenshot
    parameters: {}
    returns: base64 PNG image
    
  - name: list_packages
    description: List installed packages
    parameters:
      filter: string (optional)
    returns: list of package names
    
  - name: get_device_info
    description: Get device properties
    parameters: {}
    returns: device info dict
    
  - name: pull_file
    description: Pull file from device
    parameters:
      remote_path: string
      local_path: string
    returns: success boolean
    
  - name: push_file
    description: Push file to device
    parameters:
      local_path: string
      remote_path: string
    returns: success boolean
    
  - name: install_apk
    description: Install APK on device
    parameters:
      apk_path: string
    returns: success boolean
    
  - name: uninstall_package
    description: Uninstall a package
    parameters:
      package_name: string
    returns: success boolean
    
  - name: start_activity
    description: Start an activity
    parameters:
      component: string
      intent_extras: dict (optional)
    returns: success boolean
    
  - name: get_logcat
    description: Get logcat output
    parameters:
      filter: string (optional)
      lines: int (default 100)
    returns: logcat lines
```

#### mobsf-mcp
```yaml
Name: mobsf-mcp
Repository: anthropics/mobsf-mcp
Stars: 17
Transport: http
Base URL: http://localhost:8001/api/v1

Capabilities:
  - name: upload
    description: Upload APK/IPA for analysis
    parameters:
      file_path: string
    returns: {hash: string, scan_type: string}
    
  - name: scan
    description: Perform static analysis
    parameters:
      hash: string
    returns: scan results
    
  - name: report_json
    description: Get JSON report
    parameters:
      hash: string
    returns: full analysis report
    
  - name: get_source
    description: Get decompiled source
    parameters:
      hash: string
      file_path: string
    returns: source code
    
  - name: search_source
    description: Search in source code
    parameters:
      hash: string
      query: string
    returns: search results
```

#### apktool-mcp
```yaml
Name: apktool-mcp
Repository: anthropics/apktool-mcp-server
Stars: 268
Transport: stdio
Command: apktool-mcp

Capabilities:
  - name: decode_apk
    description: Decode APK to smali/resources
    parameters:
      apk_path: string
      output_dir: string
    returns: {output_dir: string}
    
  - name: build_apk
    description: Build APK from decoded directory
    parameters:
      source_dir: string
      output_path: string
    returns: {apk_path: string}
    
  - name: get_manifest
    description: Get AndroidManifest.xml
    parameters:
      decoded_dir: string
    returns: {xml: string}
    
  - name: get_strings
    description: Get strings.xml values
    parameters:
      decoded_dir: string
    returns: {strings: dict}
    
  - name: modify_smali
    description: Modify smali file
    parameters:
      file_path: string
      modifications: list
    returns: success boolean
```

#### jadx-mcp
```yaml
Name: jadx-mcp
Repository: anthropics/jadx-mcp
Stars: ~100
Transport: stdio
Command: jadx-mcp

Capabilities:
  - name: decompile
    description: Decompile APK to Java
    parameters:
      apk_path: string
      output_dir: string
    returns: {output_dir: string}
    
  - name: list_all_classes
    description: List all classes in APK
    parameters:
      apk_path: string
    returns: list of class names
    
  - name: get_class_source
    description: Get decompiled class source
    parameters:
      apk_path: string
      class_name: string
    returns: {source: string}
    
  - name: search
    description: Search in decompiled code
    parameters:
      apk_path: string
      pattern: string (regex)
    returns: list of matches with context
    
  - name: find_method_calls
    description: Find all calls to a method
    parameters:
      apk_path: string
      method_signature: string
    returns: list of call sites
    
  - name: get_class_hierarchy
    description: Get inheritance hierarchy
    parameters:
      apk_path: string
      class_name: string
    returns: hierarchy tree
```

### Phase 2: Dynamic Analysis Tools

#### frida-mcp
```yaml
Name: frida-mcp
Repository: anthropics/frida-mcp
Stars: 37
Transport: stdio
Command: frida-mcp

Capabilities:
  - name: attach
    description: Attach to running process
    parameters:
      package_name: string
    returns: session info
    
  - name: spawn
    description: Spawn and attach to app
    parameters:
      package_name: string
    returns: session info
    
  - name: inject_script
    description: Inject Frida script
    parameters:
      package_name: string
      script: string
    returns: script output
    
  - name: hook_method
    description: Hook a Java method
    parameters:
      class_name: string
      method_name: string
      on_enter: string (optional)
      on_leave: string (optional)
    returns: hook results
    
  - name: call_method
    description: Call a method
    parameters:
      class_name: string
      method_name: string
      args: list
    returns: return value
    
  - name: get_field_value
    description: Read field value
    parameters:
      class_name: string
      field_name: string
      instance: string (optional)
    returns: field value
    
  - name: set_field_value
    description: Write field value
    parameters:
      class_name: string
      field_name: string
      value: any
      instance: string (optional)
    returns: success boolean
    
  - name: trace_calls
    description: Trace method calls
    parameters:
      pattern: string (glob)
    returns: call trace
    
  - name: dump_memory
    description: Dump memory region
    parameters:
      address: string
      size: int
    returns: base64 memory dump
    
  - name: enumerate_modules
    description: List loaded modules
    parameters: {}
    returns: list of modules
    
  - name: enumerate_exports
    description: List module exports
    parameters:
      module_name: string
    returns: list of exports
```

#### burp-mcp
```yaml
Name: burp-mcp
Repository: anthropics/burp-mcp
Stars: 364
Transport: http
Base URL: http://localhost:8080/burp-mcp

Capabilities:
  - name: start_proxy
    description: Start Burp proxy
    parameters:
      port: int (default 8080)
    returns: proxy status
    
  - name: get_proxy_history
    description: Get request/response history
    parameters:
      filter: dict (optional)
    returns: list of HTTP exchanges
    
  - name: send_request
    description: Send HTTP request through proxy
    parameters:
      request: string (raw HTTP)
      host: string
      port: int
      use_ssl: boolean
    returns: response
    
  - name: scan_url
    description: Active scan a URL
    parameters:
      url: string
    returns: scan task ID
    
  - name: get_scan_issues
    description: Get issues from scan
    parameters:
      task_id: string
    returns: list of issues
    
  - name: replay_request
    description: Replay a request with modifications
    parameters:
      request_id: string
      modifications: dict
    returns: response
    
  - name: fuzz_parameter
    description: Fuzz a parameter
    parameters:
      request_id: string
      parameter: string
      payloads: list
    returns: fuzz results
```

#### ghidra-mcp
```yaml
Name: ghidra-mcp
Repository: anthropics/ghidra-mcp
Stars: 5400
Transport: stdio
Command: ghidra-mcp

Capabilities:
  - name: analyze_binary
    description: Analyze binary file
    parameters:
      binary_path: string
    returns: analysis summary
    
  - name: list_functions
    description: List all functions
    parameters:
      binary_path: string
    returns: list of functions
    
  - name: decompile_function
    description: Decompile a function
    parameters:
      binary_path: string
      function_name: string
    returns: C pseudocode
    
  - name: get_xrefs
    description: Get cross-references
    parameters:
      binary_path: string
      address: string
    returns: list of xrefs
    
  - name: find_strings
    description: Find strings in binary
    parameters:
      binary_path: string
      min_length: int (default 4)
    returns: list of strings
    
  - name: get_imports
    description: Get imported functions
    parameters:
      binary_path: string
    returns: list of imports
    
  - name: get_exports
    description: Get exported functions
    parameters:
      binary_path: string
    returns: list of exports
    
  - name: search_bytes
    description: Search for byte pattern
    parameters:
      binary_path: string
      pattern: string (hex)
    returns: list of addresses
```

### Phase 3: Additional Analysis Tools

#### semgrep-mcp
```yaml
Name: semgrep-mcp
Repository: anthropics/semgrep-mcp
Stars: ~50
Transport: stdio
Command: semgrep-mcp

Capabilities:
  - name: scan_directory
    description: Run Semgrep rules on directory
    parameters:
      path: string
      rules: list (optional, default android security rules)
    returns: list of findings
    
  - name: scan_file
    description: Run Semgrep on single file
    parameters:
      path: string
      rules: list
    returns: list of findings
    
  - name: run_custom_rule
    description: Run custom Semgrep rule
    parameters:
      rule_yaml: string
      target: string
    returns: list of matches
```

#### nuclei-mcp
```yaml
Name: nuclei-mcp
Repository: anthropics/nuclei-mcp
Stars: ~100
Transport: stdio
Command: nuclei-mcp

Capabilities:
  - name: scan_url
    description: Scan URL with Nuclei templates
    parameters:
      url: string
      templates: list (optional)
      severity: list (optional)
    returns: list of findings
    
  - name: scan_api
    description: Scan API endpoints
    parameters:
      base_url: string
      endpoints: list
    returns: list of findings
    
  - name: run_template
    description: Run specific template
    parameters:
      template_id: string
      target: string
    returns: findings
```

---

## 3. TOOL ROUTER IMPLEMENTATION

```python
# File: backend/app/mcp/router.py

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
import asyncio

from .base import BaseMCPAdapter, MCPServerConfig


@dataclass
class ToolRequest:
    """Request for a tool capability."""
    capability: str
    params: Dict[str, Any]
    priority: int = 0
    timeout: int = 60


@dataclass
class ToolResponse:
    """Response from a tool."""
    success: bool
    data: Any
    tool_used: str
    execution_time_ms: int
    error: Optional[str] = None


class ToolRouter:
    """Routes capability requests to appropriate MCP servers."""
    
    # Capability to tool mapping
    CAPABILITY_MAP = {
        # ADB/Device
        "execute_adb_command": ["android-mcp"],
        "get_screenshot": ["android-mcp"],
        "list_packages": ["android-mcp"],
        "install_apk": ["android-mcp"],
        "start_activity": ["android-mcp"],
        "get_logcat": ["android-mcp"],
        
        # Static Analysis
        "decode_apk": ["apktool-mcp"],
        "get_manifest": ["apktool-mcp"],
        "decompile": ["jadx-mcp"],
        "search_code": ["jadx-mcp", "semgrep-mcp"],
        "static_analysis": ["mobsf-mcp"],
        
        # Runtime/Dynamic
        "hook_method": ["frida-mcp"],
        "inject_script": ["frida-mcp"],
        "trace_calls": ["frida-mcp"],
        "dump_memory": ["frida-mcp"],
        
        # Network
        "intercept_traffic": ["burp-mcp"],
        "fuzz_parameter": ["burp-mcp"],
        "scan_api": ["nuclei-mcp", "burp-mcp"],
        
        # Binary
        "analyze_binary": ["ghidra-mcp"],
        "decompile_native": ["ghidra-mcp"],
    }
    
    def __init__(self):
        self.adapters: Dict[str, BaseMCPAdapter] = {}
        self._initialized = False
    
    async def initialize(self, configs: List[MCPServerConfig]) -> None:
        """Initialize all MCP adapters."""
        for config in configs:
            adapter = BaseMCPAdapter(config)
            await adapter.start()
            self.adapters[config.name] = adapter
        self._initialized = True
    
    async def shutdown(self) -> None:
        """Shutdown all MCP adapters."""
        for adapter in self.adapters.values():
            await adapter.stop()
        self._initialized = False
    
    def get_tool_for_capability(self, capability: str) -> Optional[str]:
        """Get best tool for a capability."""
        tools = self.CAPABILITY_MAP.get(capability, [])
        
        # Return first available tool
        for tool in tools:
            if tool in self.adapters:
                return tool
        
        return None
    
    async def call(
        self, 
        capability: str, 
        params: Dict[str, Any],
        preferred_tool: Optional[str] = None,
        timeout: int = 60
    ) -> ToolResponse:
        """Call a capability on the best available tool."""
        import time
        start = time.time()
        
        # Select tool
        if preferred_tool and preferred_tool in self.adapters:
            tool = preferred_tool
        else:
            tool = self.get_tool_for_capability(capability)
        
        if not tool:
            return ToolResponse(
                success=False,
                data=None,
                tool_used="none",
                execution_time_ms=0,
                error=f"No tool available for capability: {capability}"
            )
        
        # Call tool
        try:
            adapter = self.adapters[tool]
            result = await asyncio.wait_for(
                adapter.call(capability, params),
                timeout=timeout
            )
            
            execution_time = int((time.time() - start) * 1000)
            
            return ToolResponse(
                success=True,
                data=result,
                tool_used=tool,
                execution_time_ms=execution_time
            )
            
        except asyncio.TimeoutError:
            return ToolResponse(
                success=False,
                data=None,
                tool_used=tool,
                execution_time_ms=timeout * 1000,
                error="Tool call timed out"
            )
        except Exception as e:
            execution_time = int((time.time() - start) * 1000)
            return ToolResponse(
                success=False,
                data=None,
                tool_used=tool,
                execution_time_ms=execution_time,
                error=str(e)
            )
    
    async def call_tool(
        self,
        tool: str,
        method: str,
        params: Dict[str, Any]
    ) -> ToolResponse:
        """Call a specific tool directly."""
        if tool not in self.adapters:
            return ToolResponse(
                success=False,
                data=None,
                tool_used=tool,
                execution_time_ms=0,
                error=f"Tool not found: {tool}"
            )
        
        return await self.call(method, params, preferred_tool=tool)
```

---

## 4. PRE-BUILT FRIDA SCRIPTS

### ssl_bypass.js
```javascript
// Universal SSL Pinning Bypass
// Supports: OkHttp, HttpURLConnection, TrustManager, Conscrypt

Java.perform(function() {
    
    // OkHttp3 CertificatePinner
    try {
        var CertificatePinner = Java.use('okhttp3.CertificatePinner');
        CertificatePinner.check.overload('java.lang.String', 'java.util.List').implementation = function(hostname, peerCertificates) {
            console.log('[+] OkHttp3 CertificatePinner.check bypassed for: ' + hostname);
            return;
        };
    } catch(e) {}
    
    // TrustManagerImpl
    try {
        var TrustManagerImpl = Java.use('com.android.org.conscrypt.TrustManagerImpl');
        TrustManagerImpl.verifyChain.implementation = function(untrustedChain, trustAnchorChain, host, clientAuth, ocspData, tlsSctData) {
            console.log('[+] TrustManagerImpl.verifyChain bypassed for: ' + host);
            return untrustedChain;
        };
    } catch(e) {}
    
    // X509TrustManager
    try {
        var X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');
        var TrustManager = Java.registerClass({
            name: 'com.bypass.TrustManager',
            implements: [X509TrustManager],
            methods: {
                checkClientTrusted: function(chain, authType) {},
                checkServerTrusted: function(chain, authType) {},
                getAcceptedIssuers: function() { return []; }
            }
        });
    } catch(e) {}
    
    console.log('[*] SSL Pinning Bypass loaded');
});
```

### root_bypass.js
```javascript
// Root Detection Bypass
// Supports: RootBeer, common file checks

Java.perform(function() {
    
    // RootBeer
    try {
        var RootBeer = Java.use('com.scottyab.rootbeer.RootBeer');
        RootBeer.isRooted.implementation = function() {
            console.log('[+] RootBeer.isRooted bypassed');
            return false;
        };
        RootBeer.isRootedWithoutBusyBoxCheck.implementation = function() {
            return false;
        };
    } catch(e) {}
    
    // File.exists() for root paths
    var File = Java.use('java.io.File');
    var rootPaths = ['/system/app/Superuser.apk', '/sbin/su', '/system/bin/su', 
                     '/system/xbin/su', '/data/local/xbin/su', '/data/local/bin/su',
                     '/system/sd/xbin/su', '/system/bin/failsafe/su', '/data/local/su',
                     '/su/bin/su', '/magisk'];
    
    File.exists.implementation = function() {
        var path = this.getAbsolutePath();
        for (var i = 0; i < rootPaths.length; i++) {
            if (path.indexOf(rootPaths[i]) !== -1) {
                console.log('[+] File.exists bypassed for: ' + path);
                return false;
            }
        }
        return this.exists.call(this);
    };
    
    console.log('[*] Root Detection Bypass loaded');
});
```

### biometric_bypass.js
```javascript
// Biometric Authentication Bypass

Java.perform(function() {
    
    // BiometricPrompt
    try {
        var BiometricPrompt = Java.use('android.hardware.biometrics.BiometricPrompt');
        BiometricPrompt.authenticate.overload('android.os.CancellationSignal', 'java.util.concurrent.Executor', 'android.hardware.biometrics.BiometricPrompt$AuthenticationCallback').implementation = function(cancel, executor, callback) {
            console.log('[+] BiometricPrompt.authenticate intercepted');
            
            // Create fake success result
            var AuthenticationResult = Java.use('android.hardware.biometrics.BiometricPrompt$AuthenticationResult');
            var result = AuthenticationResult.$new(null);
            callback.onAuthenticationSucceeded(result);
        };
    } catch(e) {}
    
    // FingerprintManager (legacy)
    try {
        var FingerprintManager = Java.use('android.hardware.fingerprint.FingerprintManager');
        FingerprintManager.authenticate.implementation = function(crypto, cancel, flags, callback, handler) {
            console.log('[+] FingerprintManager.authenticate intercepted');
            
            var AuthenticationResult = Java.use('android.hardware.fingerprint.FingerprintManager$AuthenticationResult');
            var result = AuthenticationResult.$new(crypto, null, 0);
            callback.onAuthenticationSucceeded(result);
        };
    } catch(e) {}
    
    console.log('[*] Biometric Bypass loaded');
});
```

---

## 5. DOCKER CONFIGURATION

```yaml
# MCP servers in docker-compose.yml

services:
  mobsf:
    image: opensecurity/mobile-security-framework-mobsf:latest
    container_name: droidguard-mobsf
    ports:
      - "8001:8000"
    volumes:
      - mobsf_data:/home/mobsf/.MobSF
    environment:
      - MOBSF_API_KEY=${MOBSF_API_KEY}

  burp:
    image: portswigger/burp-suite-community:latest
    container_name: droidguard-burp
    ports:
      - "8080:8080"
    volumes:
      - burp_data:/root/.BurpSuite

volumes:
  mobsf_data:
  burp_data:
```

---

## 6. INSTALLATION REQUIREMENTS

### Required Tools (Local Installation)

```bash
# Frida
pip install frida-tools

# apktool
brew install apktool  # macOS
# or download from https://ibotpeaches.github.io/Apktool/

# jadx
brew install jadx  # macOS
# or download from https://github.com/skylot/jadx

# Ghidra (optional, for binary analysis)
# Download from https://ghidra-sre.org/

# Semgrep
pip install semgrep

# Nuclei
brew install nuclei  # macOS
# or go install -v github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest
```

---

## 13. ANDROID-PENTEST SKILL INTEGRATION

### Overview

DroidGuard AI v2.0 integrates with the **android-pentest skill** to leverage battle-tested Android security testing capabilities instead of creating scripts from scratch.

**Skill Location:** `/Users/pradeepsuvarna/.claude/skills/android-pentest/`
**Source:** https://github.com/hardw00t/ai-security-arsenal

### Pre-built Frida Scripts

The skill provides production-ready Frida scripts located in `/scripts/`:

| Script | Purpose | Used By |
|--------|---------|---------|
| `ssl_pinning_bypass.js` | Universal SSL/TLS pinning bypass (SSLContext, TrustManager, OkHttp) | NETWORK exploitation |
| `root_bypass.js` | Root detection bypass (file checks, Build.TAGS, RootBeer, SafetyNet) | General security |
| `crypto_hooks.js` | Crypto operation monitoring (Cipher, KeyGenerator, MessageDigest) | CRYPTO exploitation |
| `keystore_hooks.js` | Android Keystore monitoring (keys, biometric auth) | AUTH exploitation |
| `method_tracer.js` | Generic method call tracing | CODE debugging |

### Integration Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    DroidGuard Exploit Agent                      │
│                                                                  │
│  Category: NETWORK                                              │
│       │                                                          │
│       ▼                                                          │
│  frida_wrapper.bypass_ssl_pinning()                             │
│       │                                                          │
│       ▼                                                          │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  FridaWrapper                                            │  │
│  │  - Locates: /Users/.../android-pentest/scripts/         │  │
│  │  - Injects: ssl_pinning_bypass.js                        │  │
│  │  - Returns: Bypass result + hooked methods               │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Integration Code Examples

#### FridaWrapper Integration (backend/app/mcp/wrappers/frida_wrapper.py)

```python
class FridaWrapper(MCPAdapter):
    """Frida wrapper with android-pentest skill integration."""

    SKILL_SCRIPTS_PATH = Path("/Users/pradeepsuvarna/.claude/skills/android-pentest/scripts")

    def get_skill_script_path(self, script_name: str) -> Optional[str]:
        """Get path to android-pentest skill's pre-built script."""
        script_path = self.SKILL_SCRIPTS_PATH / script_name
        return str(script_path) if script_path.exists() else None

    async def bypass_ssl_pinning(self, package: str, device: str = "usb") -> Dict[str, Any]:
        """Bypass SSL pinning using skill's universal bypass script."""
        script_path = self.get_skill_script_path("ssl_pinning_bypass.js")
        if not script_path:
            return {"success": False, "error": "Script not found"}

        return await self._inject_script(
            package=package,
            script_path=script_path,
            device=device
        )

    async def hook_crypto_operations(self, package: str, device: str = "usb") -> Dict[str, Any]:
        """Hook crypto operations using skill's crypto_hooks.js."""
        script_path = self.get_skill_script_path("crypto_hooks.js")
        return await self._inject_script(package=package, script_path=script_path, device=device)
```

#### Exploit Agent Integration (backend/app/agents/exploit.py)

```python
async def _exploit_network(self, finding: Dict, poc_code: str) -> ExploitResult:
    """Exploit network vulnerability using android-pentest skill."""
    package_name = finding.get("affected_component", "").split("/")[0]

    # Use skill's SSL pinning bypass
    result = await self.tools.call(
        tool="frida-wrapper",
        method="bypass_ssl",
        params={"package": package_name}
    )

    if result.get("success"):
        return ExploitResult(
            finding_id=finding["id"],
            success=True,
            evidence={
                "ssl_bypass": True,
                "frida_output": result.get("stdout", "")
            },
            execution_log="SSL pinning bypassed using android-pentest skill. Traffic interception ready."
        )
```

### Available Methods

#### Frida Wrapper Methods (all use skill scripts)

```python
# SSL/TLS Testing
await frida_wrapper.bypass_ssl_pinning(package, device)

# Root Detection
await frida_wrapper.bypass_root_detection(package, device)

# Cryptography Analysis
await frida_wrapper.hook_crypto_operations(package, device)

# Authentication/Keystore
await frida_wrapper.hook_keystore(package, device)

# Method Tracing
await frida_wrapper.trace_methods(package, class_pattern, method_pattern, device)
```

#### Android MCP Methods (leverage skill's capabilities)

```python
# Data Extraction
await android_mcp.call("dump_databases", {"package": pkg})
await android_mcp.call("dump_shared_prefs", {"package": pkg})
await android_mcp.call("dump_internal_storage", {"package": pkg})
await android_mcp.call("dump_external_storage", {"package": pkg})

# Component Testing
await android_mcp.call("list_exported_components", {"package": pkg})
await android_mcp.call("launch_activity", {"package": pkg, "activity": ".MainActivity", "extras": {...}})
await android_mcp.call("query_content_provider", {"uri": "content://com.app.provider/data"})
await android_mcp.call("send_broadcast", {"action": "com.app.ACTION", "extras": {...}})

# App Management
await android_mcp.call("get_app_info", {"package": pkg})
await android_mcp.call("execute_adb_command", {"command": "shell am start ..."})
```

### Exploit Agent Category Mapping

| Category | Skill Capability | Integration Method |
|----------|------------------|-------------------|
| STORAGE | Data extraction tools | `dump_databases()`, `dump_shared_prefs()` |
| PLATFORM | Component testing | `list_exported_components()`, `launch_activity()` |
| NETWORK | SSL bypass | `bypass_ssl_pinning()` via `ssl_pinning_bypass.js` |
| CRYPTO | Crypto monitoring | `hook_crypto_operations()` via `crypto_hooks.js` |
| AUTH | Keystore analysis | `hook_keystore()` via `keystore_hooks.js` |
| CODE | Frida attachment | `inject_script()` with custom/skill scripts |
| API | Component enumeration | `list_exported_components()` for IPC attacks |
| RESILIENCE | Root bypass | `bypass_root_detection()` via `root_bypass.js` |

### Benefits of Skill Integration

1. **No Script Development from Scratch** - 8-10 hours saved
2. **Battle-Tested Scripts** - Proven in real-world pentests
3. **OWASP MASTG Compliance** - Scripts follow security testing standards
4. **Maintained by Community** - Updates from ai-security-arsenal repo
5. **Comprehensive Coverage** - Handles edge cases we might miss

### Configuration

No additional configuration needed. The skill scripts are referenced directly via filesystem paths:

```python
SKILL_SCRIPTS_PATH = Path("/Users/pradeepsuvarna/.claude/skills/android-pentest/scripts")
```

### Future Enhancements

When the skill provides MCP tool endpoints:
1. Replace filesystem path access with MCP tool calls
2. Add version checking for script compatibility
3. Support remote skill repositories
4. Enable skill script hot-reloading
