# CLI Reference

Command-line interface for DroidGuard AI v2.0.

## Table of Contents

- [Installation](#installation)
- [Configuration](#configuration)
- [Authentication](#authentication)
- [Commands](#commands)
  - [Device Management](#device-management)
  - [APK Management](#apk-management)
  - [Scan Management](#scan-management)
  - [Finding Management](#finding-management)
  - [Decision Management](#decision-management)
  - [Report Management](#report-management)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)

## Installation

### From PyPI (Recommended)

```bash
pip install droidguard-cli
```

### From Source

```bash
git clone https://github.com/droidguard-ai/droidguard-v2.git
cd droidguard-v2/cli
pip install -e .
```

### Verify Installation

```bash
droidguard --version
```

Expected output:
```
DroidGuard AI CLI v2.0.0
```

## Configuration

### Initial Setup

```bash
droidguard config --api-url http://localhost:8000
```

### Configuration File

CLI config is stored in `~/.droidguard/config.json`:

```json
{
  "api_url": "http://localhost:8000",
  "api_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "default_autonomy": "semi-auto",
  "default_categories": ["STORAGE", "NETWORK", "CRYPTO", "AUTH"],
  "output_format": "table"
}
```

### View Configuration

```bash
droidguard config --show
```

### Update Configuration

```bash
# Set API URL
droidguard config --api-url https://api.droidguard.ai

# Set default autonomy level
droidguard config --autonomy semi-auto

# Set default categories
droidguard config --categories STORAGE,NETWORK,CRYPTO

# Set output format (table, json, yaml)
droidguard config --format json
```

## Authentication

### Register New User

```bash
droidguard auth register \
  --email security@example.com \
  --password SecurePass123! \
  --name "Security Tester"
```

### Login

```bash
droidguard auth login \
  --email security@example.com \
  --password SecurePass123!
```

Stores JWT token in config file automatically.

### Logout

```bash
droidguard auth logout
```

Removes token from config file.

### Show Current User

```bash
droidguard auth whoami
```

Expected output:
```
Email:      security@example.com
Name:       Security Tester
Role:       user
Team ID:    550e8400-e29b-41d4-a716-446655440000
Last Login: 2024-01-27 14:30:00
```

## Commands

### Global Flags

All commands support these global flags:

```bash
--api-url URL       # Override API URL
--token TOKEN       # Override auth token
--format FORMAT     # Output format: table, json, yaml (default: table)
--verbose, -v       # Verbose output
--quiet, -q         # Suppress non-essential output
--help, -h          # Show help
```

---

### Device Management

#### List Devices

```bash
droidguard device list [OPTIONS]
```

**Options:**
- `--skip N` - Skip N records (pagination)
- `--limit N` - Return max N records (default: 100)
- `--status STATUS` - Filter by status: connected, disconnected

**Example:**
```bash
droidguard device list --limit 10
```

**Output:**
```
ID                                    Serial         Model      Android  Rooted  Status
770e8400-e29b-41d4-a716-446655440000  emulator-5554  Pixel 6    13       Yes     connected
880e8400-e29b-41d4-a716-446655440001  RF8N12345AB    Galaxy S21 12       No      disconnected
```

#### Register Device

```bash
droidguard device register [OPTIONS]
```

**Options:**
- `--serial SERIAL` - Device serial (required)
- `--model MODEL` - Device model
- `--android VERSION` - Android version
- `--sdk SDK` - SDK version number
- `--rooted` - Device is rooted
- `--emulator` - Device is emulator

**Auto-detect (using ADB):**
```bash
# Automatically detect connected device
droidguard device register --auto

# Specify device serial
droidguard device register --auto --serial emulator-5554
```

**Manual:**
```bash
droidguard device register \
  --serial emulator-5554 \
  --model "Pixel 6" \
  --android 13 \
  --sdk 33 \
  --rooted \
  --emulator
```

#### Show Device Details

```bash
droidguard device show <device_id_or_serial>
```

**Example:**
```bash
droidguard device show emulator-5554
```

**Output:**
```yaml
ID:              770e8400-e29b-41d4-a716-446655440000
Serial:          emulator-5554
Model:           Pixel 6
Android:         13
SDK:             33
Rooted:          Yes
Emulator:        Yes
Status:          connected
Last Seen:       2024-01-27 15:00:00
Metadata:
  frida_version: 16.1.4
  arch:          x86_64
```

#### Update Device

```bash
droidguard device update <device_id> [OPTIONS]
```

**Options:**
- `--status STATUS` - Update status
- `--model MODEL` - Update model

**Example:**
```bash
droidguard device update 770e8400-e29b-41d4-a716-446655440000 \
  --status disconnected
```

#### Delete Device

```bash
droidguard device delete <device_id_or_serial> [--yes]
```

**Example:**
```bash
droidguard device delete emulator-5554 --yes
```

---

### APK Management

#### Upload APK

```bash
droidguard apk upload <file_path> [OPTIONS]
```

**Options:**
- `--name NAME` - Custom name for APK

**Example:**
```bash
droidguard apk upload /path/to/app.apk
```

**Output:**
```
✅ APK uploaded successfully

ID:           880e8400-e29b-41d4-a716-446655440000
Package:      com.example.app
Version:      1.0.0 (1)
Size:         15.0 MB
SHA256:       abc123def456...
Uploaded:     2024-01-27 12:00:00
```

#### List APKs

```bash
droidguard apk list [OPTIONS]
```

**Options:**
- `--skip N` - Skip N records
- `--limit N` - Return max N records

**Example:**
```bash
droidguard apk list --limit 5
```

**Output:**
```
ID                                    Package            Version  Size     Uploaded
880e8400-e29b-41d4-a716-446655440000  com.example.app    1.0.0    15.0 MB  2024-01-27
990e8400-e29b-41d4-a716-446655440001  com.test.banking   2.3.1    28.5 MB  2024-01-26
```

#### Show APK Details

```bash
droidguard apk show <apk_id>
```

**Example:**
```bash
droidguard apk show 880e8400-e29b-41d4-a716-446655440000
```

**Output:**
```yaml
ID:           880e8400-e29b-41d4-a716-446655440000
Package:      com.example.app
Version:      1.0.0 (1)
File Path:    /storage/apks/abc123.apk
SHA256:       abc123def456789abcdef123456789abcdef123456789
Size:         15728640 bytes (15.0 MB)
Min SDK:      21 (Android 5.0)
Target SDK:   33 (Android 13)
Uploaded By:  security@example.com
Uploaded At:  2024-01-27 12:00:00
```

#### Delete APK

```bash
droidguard apk delete <apk_id> [--yes]
```

**Example:**
```bash
droidguard apk delete 880e8400-e29b-41d4-a716-446655440000 --yes
```

---

### Scan Management

#### Create Scan

```bash
droidguard scan create <apk_id> <device_id> [OPTIONS]
```

**Options:**
- `--autonomy LEVEL` - Autonomy level: manual, semi-auto, full-auto (default: semi-auto)
- `--build-type TYPE` - Build type: debug, production (default: production)
- `--categories CATS` - Comma-separated categories (default: all)
- `--timeout MINS` - Timeout in minutes (default: 60)
- `--start` - Start scan immediately

**Categories:**
- `STORAGE` - Data storage vulnerabilities
- `PLATFORM` - Android platform issues
- `NETWORK` - Network/TLS vulnerabilities
- `CRYPTO` - Cryptographic weaknesses
- `AUTH` - Authentication/authorization issues
- `CODE` - Code quality/injection flaws
- `API` - API security testing
- `RESILIENCE` - Anti-tampering/reverse engineering

**Example:**
```bash
droidguard scan create \
  880e8400-e29b-41d4-a716-446655440000 \
  770e8400-e29b-41d4-a716-446655440000 \
  --autonomy semi-auto \
  --categories STORAGE,NETWORK,CRYPTO,AUTH \
  --start
```

**Output:**
```
✅ Scan created and started

Scan ID:      990e8400-e29b-41d4-a716-446655440000
APK:          com.example.app (1.0.0)
Device:       emulator-5554 (Pixel 6)
Autonomy:     semi-auto
Categories:   STORAGE, NETWORK, CRYPTO, AUTH
Status:       queued

Watch progress with: droidguard scan watch 990e8400-e29b-41d4-a716-446655440000
```

#### Start Scan

```bash
droidguard scan start <scan_id>
```

**Example:**
```bash
droidguard scan start 990e8400-e29b-41d4-a716-446655440000
```

#### List Scans

```bash
droidguard scan list [OPTIONS]
```

**Options:**
- `--skip N` - Skip N records
- `--limit N` - Return max N records
- `--status STATUS` - Filter by status: pending, running, completed, failed

**Example:**
```bash
droidguard scan list --status running
```

**Output:**
```
ID                                    APK               Device         Status        Progress  Started
990e8400-e29b-41d4-a716-446655440000  com.example.app   emulator-5554  running       45%       2024-01-27 12:00
aa0e8400-e29b-41d4-a716-446655440001  com.test.banking  RF8N12345AB    waiting_user  60%       2024-01-27 11:30
```

#### Show Scan Details

```bash
droidguard scan show <scan_id>
```

**Example:**
```bash
droidguard scan show 990e8400-e29b-41d4-a716-446655440000
```

**Output:**
```yaml
Scan ID:         990e8400-e29b-41d4-a716-446655440000
APK:             com.example.app (1.0.0)
Device:          emulator-5554 (Pixel 6)
Status:          running
Autonomy:        semi-auto
Build Type:      production
Categories:      STORAGE, NETWORK, CRYPTO, AUTH
Progress:        45%
Current Phase:   attack
Current Agent:   AttackAgent
Started:         2024-01-27 12:00:00
Duration:        15 minutes
Findings:        3 discovered
```

#### Watch Scan Progress (Real-time)

```bash
droidguard scan watch <scan_id> [OPTIONS]
```

**Options:**
- `--interval SECS` - Polling interval (default: 5)
- `--no-clear` - Don't clear screen between updates

**Example:**
```bash
droidguard scan watch 990e8400-e29b-41d4-a716-446655440000
```

**Output (updates every 5 seconds):**
```
╔════════════════════════════════════════════════════════════════╗
║               SCAN PROGRESS - Live Updates                     ║
╚════════════════════════════════════════════════════════════════╝

Scan ID:    990e8400-e29b-41d4-a716-446655440000
APK:        com.example.app (1.0.0)
Device:     emulator-5554

Status:     running
Phase:      attack
Agent:      AttackAgent
Progress:   [████████████░░░░░░░░] 45%

Recent Events:
  12:15:23  ⚙️  ReconAgent: Static analysis complete
  12:18:45  🔍 Finding: Insecure Data Storage [HIGH]
  12:20:12  🔍 Finding: Weak Cryptography [MEDIUM]
  12:22:30  ⚙️  AttackAgent: Testing STORAGE category

Findings:   3 discovered (2 high, 1 medium)

Press Ctrl+C to exit watch mode...
```

#### Pause/Resume Scan

```bash
droidguard scan pause <scan_id>
droidguard scan resume <scan_id>
```

#### Cancel Scan

```bash
droidguard scan cancel <scan_id> [--yes]
```

---

### Finding Management

#### List Findings

```bash
droidguard findings list <scan_id> [OPTIONS]
```

**Options:**
- `--severity SEVERITY` - Filter by severity: critical, high, medium, low, info
- `--category CATEGORY` - Filter by category
- `--skip N` - Skip N records
- `--limit N` - Return max N records

**Example:**
```bash
droidguard findings list 990e8400-e29b-41d4-a716-446655440000 \
  --severity critical,high
```

**Output:**
```
ID                                    Title                          Severity  Category  Decision
aa0e8400-e29b-41d4-a716-446655440000  Insecure Data Storage          high      STORAGE   pending
bb0e8400-e29b-41d4-a716-446655440001  Authentication Bypass          critical  AUTH      pending
cc0e8400-e29b-41d4-a716-446655440002  Weak SSL/TLS Configuration     high      NETWORK   pending
```

#### Show Finding Details

```bash
droidguard findings show <scan_id> <finding_id>
```

**Example:**
```bash
droidguard findings show \
  990e8400-e29b-41d4-a716-446655440000 \
  aa0e8400-e29b-41d4-a716-446655440000
```

**Output:**
```yaml
═══════════════════════════════════════════════════════════════════
                         FINDING DETAILS
═══════════════════════════════════════════════════════════════════

ID:              aa0e8400-e29b-41d4-a716-446655440000
Title:           Insecure Data Storage - SharedPreferences
Severity:        HIGH
Category:        STORAGE
CVSS Score:      7.5
Exploitability:  Easy
Status:          pending_decision
User Decision:   (pending)

───────────────────────────────────────────────────────────────────
Description
───────────────────────────────────────────────────────────────────
Sensitive authentication tokens stored in plaintext SharedPreferences
without encryption. Tokens can be extracted by any app with root
access or via ADB backup.

───────────────────────────────────────────────────────────────────
Affected Component
───────────────────────────────────────────────────────────────────
com.example.app.auth.TokenManager

───────────────────────────────────────────────────────────────────
Evidence
───────────────────────────────────────────────────────────────────
File: /data/data/com.example.app/shared_prefs/auth_prefs.xml
Sensitive Keys:
  - access_token
  - refresh_token
  - user_session
Permissions: rw-rw-r--
Backup Allowed: true

───────────────────────────────────────────────────────────────────
Detection Walkthrough
───────────────────────────────────────────────────────────────────
1. Run `adb shell` on rooted device
2. Navigate to /data/data/com.example.app/shared_prefs/
3. Read auth_prefs.xml
4. Observe plaintext tokens

───────────────────────────────────────────────────────────────────
Remediation
───────────────────────────────────────────────────────────────────
Use Android Keystore System to encrypt sensitive data:

```java
KeyStore keyStore = KeyStore.getInstance("AndroidKeyStore");
keyStore.load(null);

KeyGenerator keyGenerator = KeyGenerator.getInstance(
    KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");

KeyGenParameterSpec keyGenParameterSpec = new KeyGenParameterSpec.Builder(
    "token_key",
    KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
    .build();

keyGenerator.init(keyGenParameterSpec);
SecretKey secretKey = keyGenerator.generateKey();
```

───────────────────────────────────────────────────────────────────
Created:  2024-01-27 12:30:00
Updated:  2024-01-27 12:30:00
```

---

### Decision Management

#### Get Pending Decisions

```bash
droidguard decisions pending <scan_id>
```

**Example:**
```bash
droidguard decisions pending 990e8400-e29b-41d4-a716-446655440000
```

**Output:**
```
╔════════════════════════════════════════════════════════════════╗
║                   DECISIONS REQUIRED                           ║
╚════════════════════════════════════════════════════════════════╝

Scan:       990e8400-e29b-41d4-a716-446655440000
Findings:   5 awaiting decisions
Timeout:    2024-01-27 13:00:00 (30 minutes remaining)

──────────────────────────────────────────────────────────────────

Finding 1/5
  ID:         aa0e8400-e29b-41d4-a716-446655440000
  Title:      Insecure Data Storage
  Severity:   HIGH
  Tier:       1 (Safe PoC)
  Recommend:  simple_poc

Finding 2/5
  ID:         bb0e8400-e29b-41d4-a716-446655440000
  Title:      Authentication Bypass
  Severity:   CRITICAL
  Tier:       4 (Critical Impact)
  Recommend:  offline_guide

Finding 3/5
  ID:         cc0e8400-e29b-41d4-a716-446655440000
  Title:      Weak SSL/TLS Configuration
  Severity:   HIGH
  Tier:       2 (Moderate Impact)
  Recommend:  simple_poc

──────────────────────────────────────────────────────────────────

Decision Options:
  skip           - Skip exploitation entirely
  simple_poc     - Generate safe proof-of-concept
  offline_guide  - Provide offline exploitation guide

Submit decisions with:
  droidguard decisions submit <scan_id> <finding_id>=<decision> ...

Or use bulk action:
  droidguard decisions bulk <scan_id> --rule approve_safe
```

#### Submit Individual Decisions

```bash
droidguard decisions submit <scan_id> <finding_id>=<decision> [...]
```

**Decisions:** `skip`, `simple_poc`, `offline_guide`

**Example:**
```bash
droidguard decisions submit 990e8400-e29b-41d4-a716-446655440000 \
  aa0e8400-e29b-41d4-a716-446655440000=simple_poc \
  bb0e8400-e29b-41d4-a716-446655440001=offline_guide \
  cc0e8400-e29b-41d4-a716-446655440002=skip
```

**Output:**
```
✅ Decisions submitted for 3 findings

Scan will continue with exploitation phase.
Watch progress with: droidguard scan watch 990e8400-e29b-41d4-a716-446655440000
```

#### Submit Bulk Decisions

```bash
droidguard decisions bulk <scan_id> --rule <rule>
```

**Bulk Rules:**
- `skip_all` - Skip all findings
- `approve_safe` - Approve tier 0-2, skip tier 3-4
- `approve_tier_0_1` - Approve tier 0-1, skip tier 2+
- `skip_tier_3_4` - Skip tier 3-4, require manual for others

**Example:**
```bash
droidguard decisions bulk 990e8400-e29b-41d4-a716-446655440000 \
  --rule approve_safe
```

**Output:**
```
✅ Bulk rule 'approve_safe' applied to 5 findings

  aa0e8400-e29b-41d4-a716-446655440000  Tier 1  → simple_poc
  bb0e8400-e29b-41d4-a716-446655440001  Tier 4  → skip
  cc0e8400-e29b-41d4-a716-446655440002  Tier 2  → simple_poc
  dd0e8400-e29b-41d4-a716-446655440003  Tier 3  → skip
  ee0e8400-e29b-41d4-a716-446655440004  Tier 1  → simple_poc

Scan will continue with exploitation phase.
```

#### Interactive Decision Mode

```bash
droidguard decisions interactive <scan_id>
```

Presents findings one-by-one with interactive prompts:

```
╔════════════════════════════════════════════════════════════════╗
║              INTERACTIVE DECISION MODE                         ║
╚════════════════════════════════════════════════════════════════╝

Finding 1 of 5

Title:      Insecure Data Storage - SharedPreferences
Severity:   HIGH (CVSS 7.5)
Category:   STORAGE
Tier:       1 (Safe PoC)

Description:
Sensitive authentication tokens stored in plaintext SharedPreferences
without encryption.

Evidence:
  - File: auth_prefs.xml
  - Keys: access_token, refresh_token

Recommended action: simple_poc

[s] Skip  [p] Simple PoC  [g] Offline Guide  [v] View Details  [q] Quit

Your decision: _
```

---

### Report Management

#### View Report (Terminal)

```bash
droidguard report show <scan_id> [OPTIONS]
```

**Options:**
- `--format FORMAT` - Format: markdown, json, yaml (default: markdown)
- `--sections SECTIONS` - Comma-separated sections to include

**Example:**
```bash
droidguard report show 990e8400-e29b-41d4-a716-446655440000
```

#### Download Report

```bash
droidguard report download <scan_id> [OPTIONS]
```

**Options:**
- `--format FORMAT` - Format: markdown, html, pdf, json (default: html)
- `--output FILE` - Output file path (default: auto-generated)

**Example:**
```bash
# Download HTML report
droidguard report download 990e8400-e29b-41d4-a716-446655440000 \
  --format html \
  --output report.html

# Download PDF report
droidguard report download 990e8400-e29b-41d4-a716-446655440000 \
  --format pdf \
  --output security-report.pdf
```

**Output:**
```
✅ Report downloaded

Format:   HTML
File:     report.html
Size:     2.3 MB
Findings: 12 total (2 critical, 5 high, 3 medium, 2 low)

Open with: open report.html
```

#### Generate Executive Summary

```bash
droidguard report summary <scan_id>
```

**Output:**
```
╔════════════════════════════════════════════════════════════════╗
║                   EXECUTIVE SUMMARY                            ║
╚════════════════════════════════════════════════════════════════╝

Application: com.example.app v1.0.0
Scan Date:   2024-01-27
Duration:    32 minutes

──────────────────────────────────────────────────────────────────
Overall Risk: HIGH
──────────────────────────────────────────────────────────────────

Findings:
  2 Critical  █████░░░░░  16.7%
  5 High      █████████░  41.7%
  3 Medium    ████░░░░░░  25.0%
  2 Low       ███░░░░░░░  16.7%

──────────────────────────────────────────────────────────────────
Key Vulnerabilities
──────────────────────────────────────────────────────────────────

1. Authentication Bypass [CRITICAL]
   Biometric authentication can be bypassed via Frida hooking.
   Immediate remediation required.

2. Insecure Data Storage [HIGH]
   Authentication tokens stored in plaintext SharedPreferences.
   High risk of credential theft.

3. Weak SSL/TLS Configuration [HIGH]
   SSL certificate pinning can be bypassed.
   Enables man-in-the-middle attacks.

──────────────────────────────────────────────────────────────────
Recommendations
──────────────────────────────────────────────────────────────────

Priority 1: Implement server-side biometric verification
Priority 2: Migrate sensitive data to Android Keystore
Priority 3: Strengthen SSL pinning with multiple layers

──────────────────────────────────────────────────────────────────

Full report: droidguard report download 990e8400-e29b-41d4-a716-446655440000
```

---

## Examples

### Complete Workflow Example

```bash
#!/bin/bash

# 1. Login
droidguard auth login \
  --email security@example.com \
  --password SecurePass123!

# 2. Register device (auto-detect via ADB)
droidguard device register --auto

# 3. Upload APK
APK_ID=$(droidguard apk upload vulnerable-app.apk --format json | jq -r '.id')

# 4. Get first device
DEVICE_ID=$(droidguard device list --limit 1 --format json | jq -r '.[0].id')

# 5. Create and start scan
SCAN_ID=$(droidguard scan create $APK_ID $DEVICE_ID \
  --autonomy semi-auto \
  --categories STORAGE,NETWORK,CRYPTO,AUTH \
  --start \
  --format json | jq -r '.id')

echo "Scan started: $SCAN_ID"

# 6. Watch progress
droidguard scan watch $SCAN_ID

# (Scan will pause at decision gate)

# 7. Review findings
droidguard findings list $SCAN_ID --severity critical,high

# 8. Submit decisions (bulk approve safe)
droidguard decisions bulk $SCAN_ID --rule approve_safe

# 9. Wait for completion (continue watching)
droidguard scan watch $SCAN_ID

# 10. Download report
droidguard report download $SCAN_ID --format pdf --output report.pdf

echo "Report saved to report.pdf"
```

### CI/CD Integration Example

```yaml
# .github/workflows/security-scan.yml
name: Security Scan

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  security-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2

      - name: Build APK
        run: ./gradlew assembleRelease

      - name: Install DroidGuard CLI
        run: pip install droidguard-cli

      - name: Configure DroidGuard
        run: |
          droidguard config --api-url ${{ secrets.DROIDGUARD_API_URL }}
          droidguard auth login \
            --email ${{ secrets.DROIDGUARD_EMAIL }} \
            --password ${{ secrets.DROIDGUARD_PASSWORD }}

      - name: Upload APK
        id: upload
        run: |
          APK_ID=$(droidguard apk upload \
            app/build/outputs/apk/release/app-release.apk \
            --format json | jq -r '.id')
          echo "apk_id=$APK_ID" >> $GITHUB_OUTPUT

      - name: Run Security Scan
        id: scan
        run: |
          SCAN_ID=$(droidguard scan create \
            ${{ steps.upload.outputs.apk_id }} \
            ${{ secrets.DROIDGUARD_DEVICE_ID }} \
            --autonomy full-auto \
            --categories STORAGE,NETWORK,CRYPTO,AUTH \
            --start \
            --format json | jq -r '.id')
          echo "scan_id=$SCAN_ID" >> $GITHUB_OUTPUT

      - name: Wait for Scan Completion
        run: |
          while true; do
            STATUS=$(droidguard scan show ${{ steps.scan.outputs.scan_id }} \
              --format json | jq -r '.status')
            if [ "$STATUS" = "completed" ]; then
              break
            elif [ "$STATUS" = "failed" ]; then
              echo "Scan failed"
              exit 1
            fi
            sleep 10
          done

      - name: Check for Critical Findings
        run: |
          CRITICAL=$(droidguard findings list ${{ steps.scan.outputs.scan_id }} \
            --severity critical --format json | jq 'length')
          if [ "$CRITICAL" -gt 0 ]; then
            echo "❌ $CRITICAL critical vulnerabilities found!"
            exit 1
          fi

      - name: Download Report
        if: always()
        run: |
          droidguard report download ${{ steps.scan.outputs.scan_id }} \
            --format html \
            --output security-report.html

      - name: Upload Report Artifact
        if: always()
        uses: actions/upload-artifact@v2
        with:
          name: security-report
          path: security-report.html
```

---

## Troubleshooting

### Authentication Issues

**Error: "Unauthorized"**
```bash
# Re-login
droidguard auth logout
droidguard auth login --email your@email.com --password your_password
```

**Error: "Token expired"**
```bash
# Token expires after 24 hours - re-login
droidguard auth login --email your@email.com --password your_password
```

### Connection Issues

**Error: "Connection refused"**
```bash
# Check API URL is correct
droidguard config --show

# Update API URL
droidguard config --api-url http://localhost:8000

# Verify API is running
curl http://localhost:8000/health
```

### Device Registration Issues

**Error: "Device not found" with --auto**
```bash
# Verify device is connected via ADB
adb devices

# Manually specify serial
droidguard device register --auto --serial emulator-5554
```

### APK Upload Issues

**Error: "File too large"**
```bash
# Check APK size (max 500MB)
ls -lh app.apk

# If too large, contact administrator to increase limit
```

**Error: "APK already exists"**
```bash
# APK with same SHA256 already uploaded
# Use existing APK or delete old one first
droidguard apk list
droidguard apk delete <old_apk_id>
```

### Scan Issues

**Scan stuck in "queued" status**
```bash
# Check system resources
droidguard config --api-url http://localhost:8000
curl http://localhost:8000/health

# Contact administrator if issue persists
```

**Scan failed with error**
```bash
# View scan details for error message
droidguard scan show <scan_id>

# Check device connectivity
adb devices

# Restart scan if needed
droidguard scan create <apk_id> <device_id> --start
```

### Output Format Issues

**Want JSON output?**
```bash
# Use --format json flag
droidguard device list --format json

# Or set as default
droidguard config --format json
```

**Pretty-print JSON**
```bash
droidguard device list --format json | jq
```

### Decision Timeout

**Missed decision deadline**
```bash
# Check scan status
droidguard scan show <scan_id>

# If default "skip_all" was applied, findings are not exploited
# Start new scan if needed
```

---

**Next**: [Agents](AGENTS.md) - Agent behavior and capabilities
