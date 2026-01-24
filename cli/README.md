# DroidGuard AI CLI

Command-line interface for DroidGuard AI v2.0 - Autonomous Android Security Testing Platform.

## Installation

### From Source

```bash
# Clone repository
git clone https://github.com/droidguard-ai/droidguard-v2.git
cd droidguard-v2/cli

# Install in development mode
pip install -e .

# Or install from requirements
pip install -r requirements.txt
python setup.py develop
```

### From PyPI (when published)

```bash
pip install droidguard-cli
```

## Configuration

Configure the CLI to connect to your DroidGuard backend:

```bash
# Set API endpoint
droidguard config --api-url http://localhost:8000

# Set WebSocket endpoint
droidguard config --ws-url ws://localhost:8000

# Set output directory
droidguard config --output-dir ~/droidguard_reports

# Set HTTP timeout
droidguard config --timeout 60
```

Configuration is saved to `~/.droidguard/.env`.

## Usage

### Scan Management

```bash
# List all scans
droidguard scan list

# Start a new scan
droidguard scan start <apk_id> <device_id>

# Start with custom autonomy level
droidguard scan start <apk_id> <device_id> --autonomy full-auto

# Start and watch progress in real-time
droidguard scan start <apk_id> <device_id> --watch

# Filter by vulnerability categories
droidguard scan start <apk_id> <device_id> --category injection --category crypto

# Check scan status
droidguard scan status <scan_id>

# Watch scan progress
droidguard scan watch <scan_id>

# Pause a running scan
droidguard scan pause <scan_id>

# Resume a paused scan
droidguard scan resume <scan_id> --watch

# Cancel a scan
droidguard scan cancel <scan_id>
```

### Findings Management

```bash
# List all findings for a scan
droidguard findings list <scan_id>

# Filter by severity
droidguard findings list <scan_id> --severity critical

# Filter by category
droidguard findings list <scan_id> --category injection

# Show finding details
droidguard findings show <scan_id> <finding_id>

# Export findings to JSON
droidguard findings export <scan_id>
droidguard findings export <scan_id> --output findings.json
droidguard findings export <scan_id> --severity critical
```

### Report Generation

```bash
# Generate markdown report (default)
droidguard report generate <scan_id>

# Generate HTML report
droidguard report generate <scan_id> --format html

# Generate PDF report
droidguard report generate <scan_id> --format pdf

# Generate JSON report
droidguard report generate <scan_id> --format json

# Save to specific file
droidguard report generate <scan_id> --format pdf --output report.pdf

# Download report (alias for generate)
droidguard report download <scan_id> --format html
```

### Device Management

```bash
# List all devices
droidguard devices list

# Show device details
droidguard devices info <device_id>

# Output as JSON
droidguard devices list --format json
droidguard devices info <device_id> --format json
```

### Output Formats

Most commands support `--format` option:

- `table` (default): Rich formatted table output
- `json`: Raw JSON output for scripting

```bash
# Table output
droidguard scan list

# JSON output for scripting
droidguard scan list --format json | jq '.[] | select(.status=="running")'
```

## Real-time Progress

The CLI supports real-time progress tracking via WebSocket:

```bash
# Start scan and watch progress
droidguard scan start <apk_id> <device_id> --watch

# Attach to running scan
droidguard scan watch <scan_id>

# Resume and watch
droidguard scan resume <scan_id> --watch
```

Progress display shows:
- Current scan phase (recon, attack, decision_gate, exploit, report)
- Progress percentage
- Live finding discoveries
- Decision gate notifications

Press `Ctrl+C` to detach (scan continues in background).

## Examples

### Complete Workflow

```bash
# 1. List available devices
droidguard devices list

# 2. Start a scan with real-time progress
droidguard scan start apk_123 device_456 --autonomy semi-auto --watch

# 3. Review critical findings (in another terminal while scan runs)
droidguard findings list <scan_id> --severity critical

# 4. When scan completes, generate report
droidguard report generate <scan_id> --format pdf

# 5. Export findings for further analysis
droidguard findings export <scan_id> --output findings.json
```

### Scripting Example

```bash
#!/bin/bash

# Start scan and capture scan ID
SCAN_ID=$(droidguard scan start $APK_ID $DEVICE_ID --format json | jq -r '.id')

echo "Started scan: $SCAN_ID"

# Watch progress in background
droidguard scan watch $SCAN_ID &

# Wait for completion
while true; do
    STATUS=$(droidguard scan status $SCAN_ID --format json | jq -r '.status')
    if [ "$STATUS" = "completed" ]; then
        echo "Scan completed"
        break
    elif [ "$STATUS" = "failed" ]; then
        echo "Scan failed"
        exit 1
    fi
    sleep 10
done

# Generate reports
droidguard report generate $SCAN_ID --format pdf
droidguard report generate $SCAN_ID --format json

# Export critical findings
droidguard findings export $SCAN_ID --severity critical --output critical_findings.json
```

## Environment Variables

Alternative to `droidguard config`:

```bash
export DROIDGUARD_API_URL=http://localhost:8000
export DROIDGUARD_WS_URL=ws://localhost:8000
export DROIDGUARD_OUTPUT_DIR=~/droidguard_reports
export DROIDGUARD_TIMEOUT=30
```

## Troubleshooting

### Connection Refused

```bash
# Check backend is running
curl http://localhost:8000/health

# Verify configuration
droidguard config
```

### WebSocket Connection Failed

```bash
# Check WebSocket endpoint
wscat -c ws://localhost:8000/ws?scan_id=test

# Verify configuration
droidguard config --ws-url ws://localhost:8000
```

### Report Generation Failed

```bash
# Check scan is completed
droidguard scan status <scan_id>

# Try different format
droidguard report generate <scan_id> --format json
```

## Development

### Run from Source

```bash
cd cli
python -m droidguard.main --help
```

### Run Tests

```bash
pip install -e ".[dev]"
pytest
```

### Code Quality

```bash
# Format code
black droidguard

# Lint code
ruff check droidguard

# Type check
mypy droidguard
```

## License

MIT License - see LICENSE file for details.

## Support

- Documentation: https://docs.droidguard.ai
- Issues: https://github.com/droidguard-ai/droidguard-v2/issues
- Community: https://discord.gg/droidguard
