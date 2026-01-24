# DroidGuard AI v2.0 - Test Cases

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: REQUIREMENTS.md, MCP_REGISTRY.md
```

---

## 1. TEST CASE STRUCTURE

Each test follows this structure:

```yaml
ID: CATEGORY-NNN
Name: Human readable name
Category: MASVS category
Severity: critical | high | medium | low | info
Tier: 0-4 (max automated exploitation tier)
MASVS: MASVS-X.Y reference
Tools: [required MCP tools]
Build Types: dev | staging | production | all
Dynamic: true | false (requires running app)
```

---

## 2. STORAGE TESTS (8 Tests)

### STORAGE-001: SharedPreferences Sensitive Data
```yaml
ID: STORAGE-001
Name: SharedPreferences Sensitive Data
Severity: high
Tier: 2
MASVS: MASVS-STORAGE-1
Tools: [android-mcp, frida-mcp]
Detection: Search SharedPrefs XML for passwords, tokens, PII
PoC: adb shell run-as {pkg} cat shared_prefs/*.xml | grep -i "token\|pass"
CVSS: 6.2
```

### STORAGE-002: SQLite Database Exposure
```yaml
ID: STORAGE-002
Name: SQLite Unencrypted Database
Severity: high
Tier: 2
MASVS: MASVS-STORAGE-1
Tools: [android-mcp, frida-mcp]
Detection: Check if databases open without encryption key
PoC: adb shell run-as {pkg} sqlite3 databases/*.db ".schema"
CVSS: 6.2
```

### STORAGE-003: External Storage Exposure
```yaml
ID: STORAGE-003
Name: Sensitive Data on External Storage
Severity: medium
Tier: 2
MASVS: MASVS-STORAGE-2
Tools: [jadx-mcp, android-mcp]
Detection: Search code for getExternalStorage, check written files
CVSS: 4.0
```

### STORAGE-004: Clipboard Data Leakage
```yaml
ID: STORAGE-004
Name: Clipboard Contains Sensitive Data
Severity: medium
Tier: 1
MASVS: MASVS-STORAGE-10
Tools: [frida-mcp]
Detection: Hook ClipboardManager.setPrimaryClip, monitor copied data
CVSS: 3.3
```

### STORAGE-005: Keyboard Cache
```yaml
ID: STORAGE-005
Name: Sensitive Input Keyboard Cache
Severity: low
Tier: 0
MASVS: MASVS-STORAGE-11
Tools: [jadx-mcp]
Detection: Check EditText inputType for textNoSuggestions
CVSS: 2.6
```

### STORAGE-006: Backup Enabled
```yaml
ID: STORAGE-006
Name: Application Backup Enabled
Severity: medium
Tier: 2
MASVS: MASVS-STORAGE-8
Tools: [apktool-mcp, android-mcp]
Detection: Check android:allowBackup in manifest
PoC: adb backup -f backup.ab {package}
CVSS: 4.0
```

### STORAGE-007: Debug Logging
```yaml
ID: STORAGE-007
Name: Sensitive Data in Logs
Severity: medium
Tier: 2
MASVS: MASVS-STORAGE-3
Tools: [android-mcp, frida-mcp]
Detection: Capture logcat, search for sensitive patterns
PoC: adb logcat -d | grep -iE "password|token|key"
CVSS: 4.0
```

### STORAGE-008: WebView Cache
```yaml
ID: STORAGE-008
Name: WebView Cache Sensitive Data
Severity: medium
Tier: 2
MASVS: MASVS-STORAGE-6
Tools: [android-mcp]
Detection: Check WebView cache directories for sensitive content
CVSS: 4.0
```

---

## 3. PLATFORM TESTS (8 Tests)

### PLATFORM-001: Exported Activities
```yaml
ID: PLATFORM-001
Name: Exported Activities Without Permission
Severity: high
Tier: 2
MASVS: MASVS-PLATFORM-1
Tools: [apktool-mcp, android-mcp]
Detection: Parse manifest for exported=true activities
PoC: adb shell am start -n {pkg}/.{Activity}
CVSS: 5.1
```

### PLATFORM-002: Exported Services
```yaml
ID: PLATFORM-002
Name: Exported Services Without Permission
Severity: high
Tier: 2
MASVS: MASVS-PLATFORM-1
Tools: [apktool-mcp, android-mcp]
Detection: Parse manifest for exported services
PoC: adb shell am startservice -n {pkg}/.{Service}
CVSS: 5.1
```

### PLATFORM-003: Exported Broadcast Receivers
```yaml
ID: PLATFORM-003
Name: Exported Broadcast Receivers
Severity: medium
Tier: 2
MASVS: MASVS-PLATFORM-1
Tools: [apktool-mcp, android-mcp]
Detection: Find receivers with intent-filters
PoC: adb shell am broadcast -a {action}
CVSS: 4.4
```

### PLATFORM-004: Content Provider SQL Injection
```yaml
ID: PLATFORM-004
Name: Content Provider SQL Injection
Severity: critical
Tier: 2 (full dump is Tier 3)
MASVS: MASVS-PLATFORM-2
Tools: [apktool-mcp, android-mcp, jadx-mcp]
Detection: Find exported providers, test with injection payloads
PoC: adb shell content query --uri 'content://{auth}/table' --where "_id='1' OR '1'='1' LIMIT 1"
CVSS: 9.1
```

### PLATFORM-005: Deep Link Input Validation
```yaml
ID: PLATFORM-005
Name: Deep Link Validation Bypass
Severity: high
Tier: 2
MASVS: MASVS-PLATFORM-3
Tools: [apktool-mcp, android-mcp]
Detection: Extract deep link schemes, test malicious inputs
PoC: adb shell am start -a VIEW -d "myapp://action?param=malicious"
CVSS: 5.4
```

### PLATFORM-006: WebView JavaScript Interface
```yaml
ID: PLATFORM-006
Name: WebView JS Interface Exposure
Severity: critical
Tier: 3 (RCE potential)
MASVS: MASVS-PLATFORM-5
Tools: [jadx-mcp, frida-mcp]
Detection: Find addJavascriptInterface calls, analyze exposed methods
CVSS: 9.3
```

### PLATFORM-007: Pending Intent Mutable
```yaml
ID: PLATFORM-007
Name: Mutable PendingIntent
Severity: high
Tier: 2
MASVS: MASVS-PLATFORM-4
Tools: [jadx-mcp]
Detection: Search for PendingIntent without FLAG_IMMUTABLE
CVSS: 6.8
```

### PLATFORM-008: Dangerous Permission Combinations
```yaml
ID: PLATFORM-008
Name: Dangerous Permission Combinations
Severity: medium
Tier: 0
MASVS: MASVS-PLATFORM-1
Tools: [apktool-mcp]
Detection: Parse permissions, flag risky combinations (INTERNET+READ_CONTACTS)
CVSS: 3.3
```

---

## 4. NETWORK TESTS (6 Tests)

### NETWORK-001: Cleartext Traffic
```yaml
ID: NETWORK-001
Name: Cleartext Traffic Allowed
Severity: high
Tier: 2
MASVS: MASVS-NETWORK-1
Tools: [apktool-mcp, burp-mcp]
Detection: Check usesCleartextTraffic, network_security_config.xml
PoC: Intercept unencrypted traffic with proxy
CVSS: 6.5
```

### NETWORK-002: Certificate Pinning Bypass
```yaml
ID: NETWORK-002
Name: SSL Certificate Pinning
Severity: medium
Tier: 2
MASVS: MASVS-NETWORK-4
Tools: [jadx-mcp, frida-mcp, burp-mcp]
Detection: Find pinning implementation, attempt bypass
PoC: Inject ssl_bypass.js, intercept with Burp
CVSS: 5.3
```

### NETWORK-003: Insecure TrustManager
```yaml
ID: NETWORK-003
Name: Custom TrustManager Accepts All
Severity: high
Tier: 2
MASVS: MASVS-NETWORK-3
Tools: [jadx-mcp]
Detection: Find X509TrustManager with empty checkServerTrusted
CVSS: 6.5
```

### NETWORK-004: Hostname Verification Disabled
```yaml
ID: NETWORK-004
Name: Hostname Verification Disabled
Severity: high
Tier: 2
MASVS: MASVS-NETWORK-3
Tools: [jadx-mcp]
Detection: Find HostnameVerifier.ALLOW_ALL or verify() returning true
CVSS: 6.5
```

### NETWORK-005: WebSocket Security
```yaml
ID: NETWORK-005
Name: Insecure WebSocket Connection
Severity: medium
Tier: 2
MASVS: MASVS-NETWORK-1
Tools: [jadx-mcp, burp-mcp]
Detection: Find ws:// URLs (instead of wss://)
CVSS: 5.3
```

### NETWORK-006: API Key in Traffic
```yaml
ID: NETWORK-006
Name: API Key Exposed in Network Traffic
Severity: high
Tier: 2
MASVS: MASVS-STORAGE-1
Tools: [burp-mcp]
Detection: Intercept traffic, search for API keys in headers/body
CVSS: 6.5
```

---

## 5. CRYPTO TESTS (6 Tests)

### CRYPTO-001: Hardcoded Cryptographic Keys
```yaml
ID: CRYPTO-001
Name: Hardcoded Encryption Keys
Severity: critical
Tier: 2 (key extraction), Tier 3+ (abuse)
MASVS: MASVS-CRYPTO-1
Tools: [jadx-mcp, mobsf-mcp]
Detection: Search for SecretKeySpec, byte arrays, Base64 strings
CVSS: 9.1
```

### CRYPTO-002: Weak Algorithms
```yaml
ID: CRYPTO-002
Name: Weak Cryptographic Algorithms
Severity: medium
Tier: 0
MASVS: MASVS-CRYPTO-3
Tools: [jadx-mcp]
Detection: Find DES, RC4, MD5, SHA1 usage
CVSS: 4.8
```

### CRYPTO-003: ECB Mode
```yaml
ID: CRYPTO-003
Name: ECB Cipher Mode Usage
Severity: medium
Tier: 0
MASVS: MASVS-CRYPTO-3
Tools: [jadx-mcp]
Detection: Search for "AES/ECB" or Cipher.getInstance("AES")
CVSS: 3.7
```

### CRYPTO-004: Static IV
```yaml
ID: CRYPTO-004
Name: Static Initialization Vector
Severity: medium
Tier: 0
MASVS: MASVS-CRYPTO-3
Tools: [jadx-mcp]
Detection: Find IvParameterSpec with hardcoded bytes
CVSS: 4.8
```

### CRYPTO-005: Insecure PRNG
```yaml
ID: CRYPTO-005
Name: Insecure Random Number Generator
Severity: medium
Tier: 0
MASVS: MASVS-CRYPTO-4
Tools: [jadx-mcp]
Detection: Find java.util.Random for security purposes
CVSS: 4.8
```

### CRYPTO-006: Key Derivation
```yaml
ID: CRYPTO-006
Name: Weak Key Derivation
Severity: medium
Tier: 0
MASVS: MASVS-CRYPTO-2
Tools: [jadx-mcp]
Detection: Check PBKDF2 iterations (<10000), missing salt
CVSS: 4.8
```

---

## 6. AUTH TESTS (6 Tests)

### AUTH-001: Biometric Authentication Bypass
```yaml
ID: AUTH-001
Name: Biometric Authentication Bypass
Severity: high
Tier: 2
MASVS: MASVS-AUTH-3
Tools: [jadx-mcp, frida-mcp]
Detection: Check BiometricPrompt implementation, attempt callback bypass
PoC: Inject biometric_bypass.js
CVSS: 6.1
```

### AUTH-002: Local Authentication Bypass
```yaml
ID: AUTH-002
Name: Local PIN/Password Bypass
Severity: high
Tier: 2
MASVS: MASVS-AUTH-1
Tools: [jadx-mcp, frida-mcp]
Detection: Find auth check methods, hook to return true
CVSS: 6.8
```

### AUTH-003: Session Token Handling
```yaml
ID: AUTH-003
Name: Insecure Session Token Storage
Severity: high
Tier: 2
MASVS: MASVS-AUTH-2
Tools: [android-mcp, frida-mcp]
Detection: Check token storage location, expiration, validation
CVSS: 6.5
```

### AUTH-004: Session Timeout
```yaml
ID: AUTH-004
Name: Missing Session Timeout
Severity: medium
Tier: 1
MASVS: MASVS-AUTH-7
Tools: [frida-mcp]
Detection: Check if session expires after inactivity
CVSS: 4.3
```

### AUTH-005: Logout Implementation
```yaml
ID: AUTH-005
Name: Incomplete Logout
Severity: medium
Tier: 1
MASVS: MASVS-AUTH-4
Tools: [android-mcp, burp-mcp]
Detection: Check if tokens cleared on logout, backend invalidation
CVSS: 4.3
```

### AUTH-006: Password Policy
```yaml
ID: AUTH-006
Name: Weak Password Policy
Severity: low
Tier: 0
MASVS: MASVS-AUTH-5
Tools: [jadx-mcp]
Detection: Analyze password validation logic
CVSS: 3.7
```

---

## 7. API TESTS (10 Tests)

### API-001: Authentication Bypass
```yaml
ID: API-001
Name: API Authentication Bypass
Severity: critical
Tier: 3
MASVS: MASVS-NETWORK-1
Tools: [burp-mcp, nuclei-mcp]
Detection: Test endpoints without auth token
CVSS: 9.1
```

### API-002: Authorization Flaws
```yaml
ID: API-002
Name: Broken Authorization
Severity: critical
Tier: 3
MASVS: MASVS-NETWORK-1
Tools: [burp-mcp]
Detection: Test accessing resources of other users
CVSS: 8.6
```

### API-003: Rate Limiting
```yaml
ID: API-003
Name: Missing Rate Limiting
Severity: medium
Tier: 1
MASVS: MASVS-NETWORK-1
Tools: [burp-mcp]
Detection: Send many requests, check for 429 responses
CVSS: 5.3
```

### API-004: Input Validation
```yaml
ID: API-004
Name: Insufficient Input Validation
Severity: high
Tier: 2
MASVS: MASVS-PLATFORM-2
Tools: [burp-mcp, nuclei-mcp]
Detection: Send malformed inputs, check for errors/crashes
CVSS: 7.5
```

### API-005: SQL Injection
```yaml
ID: API-005
Name: API SQL Injection
Severity: critical
Tier: 2 (single row), Tier 3+ (full dump)
MASVS: MASVS-PLATFORM-2
Tools: [burp-mcp, nuclei-mcp]
Detection: Inject SQL payloads in parameters
Payloads: [' OR '1'='1, " OR "1"="1, ' UNION SELECT NULL--]
CVSS: 9.8
```

### API-006: IDOR
```yaml
ID: API-006
Name: Insecure Direct Object Reference
Severity: high
Tier: 2
MASVS: MASVS-NETWORK-1
Tools: [burp-mcp]
Detection: Change resource IDs, check for unauthorized access
CVSS: 7.1
```

### API-007: Mass Assignment
```yaml
ID: API-007
Name: Mass Assignment Vulnerability
Severity: high
Tier: 2
MASVS: MASVS-PLATFORM-2
Tools: [burp-mcp]
Detection: Add extra fields to requests, check if accepted
CVSS: 6.5
```

### API-008: Sensitive Data Exposure
```yaml
ID: API-008
Name: API Exposes Sensitive Data
Severity: high
Tier: 2
MASVS: MASVS-STORAGE-1
Tools: [burp-mcp]
Detection: Check API responses for excessive data
CVSS: 6.5
```

### API-009: CORS Misconfiguration
```yaml
ID: API-009
Name: CORS Misconfiguration
Severity: medium
Tier: 1
MASVS: MASVS-NETWORK-1
Tools: [burp-mcp]
Detection: Check Access-Control-Allow-Origin header
CVSS: 5.3
```

### API-010: JWT Vulnerabilities
```yaml
ID: API-010
Name: JWT Security Issues
Severity: critical
Tier: 3
MASVS: MASVS-AUTH-2
Tools: [burp-mcp]
Detection: Test 'none' algorithm, signature bypass, payload tampering
CVSS: 9.1
```

---

## 8. RESILIENCE TESTS (6 Tests)

### RESILIENCE-001: Root Detection Bypass
```yaml
ID: RESILIENCE-001
Name: Root Detection Bypass
Severity: medium
Tier: 2
MASVS: MASVS-RESILIENCE-1
Tools: [jadx-mcp, frida-mcp]
Detection: Find root detection library, bypass with Frida
CVSS: 4.0
```

### RESILIENCE-002: Emulator Detection Bypass
```yaml
ID: RESILIENCE-002
Name: Emulator Detection Bypass
Severity: low
Tier: 2
MASVS: MASVS-RESILIENCE-5
Tools: [frida-mcp]
Detection: Check for emulator restrictions, bypass detection
CVSS: 4.0
```

### RESILIENCE-003: Debugger Detection Bypass
```yaml
ID: RESILIENCE-003
Name: Debugger Detection Bypass
Severity: medium
Tier: 2
MASVS: MASVS-RESILIENCE-2
Tools: [frida-mcp]
Detection: Check for anti-debugging, bypass with hooks
CVSS: 4.0
```

### RESILIENCE-004: Integrity Checks Bypass
```yaml
ID: RESILIENCE-004
Name: Integrity/Signature Check Bypass
Severity: medium
Tier: 2
MASVS: MASVS-RESILIENCE-3
Tools: [frida-mcp, jadx-mcp]
Detection: Find signature verification, hook to return valid
CVSS: 5.3
```

### RESILIENCE-005: Hooking Detection Bypass
```yaml
ID: RESILIENCE-005
Name: Frida/Xposed Detection Bypass
Severity: medium
Tier: 2
MASVS: MASVS-RESILIENCE-4
Tools: [frida-mcp]
Detection: Check for Frida detection, bypass with techniques
CVSS: 4.0
```

### RESILIENCE-006: Code Obfuscation
```yaml
ID: RESILIENCE-006
Name: Code Obfuscation Analysis
Severity: info
Tier: 0
MASVS: MASVS-RESILIENCE-9
Tools: [jadx-mcp]
Detection: Check ProGuard/R8 effectiveness, string encryption
CVSS: N/A (informational)
```

---

## 9. TOTAL TEST SUMMARY

| Category | Count | Automated (T0-T2) | Manual Guide (T3+) |
|----------|-------|-------------------|-------------------|
| STORAGE | 8 | 8 | 0 |
| PLATFORM | 8 | 7 | 1 |
| NETWORK | 6 | 6 | 0 |
| CRYPTO | 6 | 6 | 0 |
| AUTH | 6 | 6 | 0 |
| API | 10 | 6 | 4 |
| RESILIENCE | 6 | 6 | 0 |
| **TOTAL** | **50** | **45** | **5** |

**Plus:** Dynamic tests generated based on discovered technologies.

---

## 10. BUILD TYPE FILTERS

| Test ID | Dev | Staging | Production |
|---------|-----|---------|------------|
| RESILIENCE-001 | Skip | Run | Run |
| RESILIENCE-002 | Skip | Run | Run |
| RESILIENCE-003 | Skip | Skip | Run |
| NETWORK-002 | Skip | Detect | Run |
| CODE-001 | Run | Skip | Skip |

All other tests run on all build types.
