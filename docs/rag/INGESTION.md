# RAG Data Ingestion Guide

## Overview

This guide explains how to populate DroidGuard AI's knowledge base with vulnerability data from HackerOne reports, OWASP MASTG, and Frida scripts.

## Prerequisites

### 1. Start Qdrant Vector Database

```bash
# Start Qdrant with the rag profile
docker-compose --profile rag up -d qdrant

# Verify Qdrant is running
curl http://localhost:6333/
# Expected: {"title":"qdrant - vector search engine","version":"1.x.x"}
```

### 2. Install Python Dependencies

```bash
cd backend
pip install sentence-transformers qdrant-client pyyaml tqdm
```

## Data Sources

### 1. HackerOne H1-702 Dataset

**Location**: `data/hackerone_reports/`

**Structure**:
```
data/hackerone_reports/
├── sql_injection/
│   ├── report_001.yaml
│   ├── report_002.yaml
│   └── ...
├── xss/
├── authentication/
├── authorization/
└── ... (30+ categories)
```

**Sample YAML**:
```yaml
id: h1_report_123456
title: SQL Injection in User Search API
program: Company Bug Bounty Program
severity: high
weakness: sql_injection
bounty_awarded: "$2,500"
vulnerability_type: insecure_api

description: |
  The application's user search API endpoint is vulnerable to SQL injection...

steps_to_reproduce:
  - Navigate to /api/users/search
  - Enter payload: ' OR '1'='1
  - Observe database error revealing structure

impact: |
  Attacker can extract entire user database including passwords...

mitigation: |
  Use parameterized queries or prepared statements...

cwe:
  - CWE-89

references:
  - https://owasp.org/www-community/attacks/SQL_Injection
```

### 2. OWASP MASTG Knowledge

**Location**: `data/owasp/`

**Files**:
```
data/owasp/
├── data_storage_insecure.yaml
├── network_cleartext_traffic.yaml
├── crypto_weak_algorithms.yaml
├── authentication_bypass.yaml
└── ... (MASTG test cases)
```

**Sample YAML**:
```yaml
id: MASTG-TEST-0001
category: Data Storage
title: Testing for Sensitive Data in Local Storage
platform: android
masvs_id: MASVS-STORAGE-1
owasp_category: M2-Insecure-Data-Storage

description: |
  Sensitive data stored in local storage without proper encryption...

vulnerability_indicators:
  - Plaintext sensitive data in SharedPreferences
  - Unencrypted SQLite databases

testing_steps:
  - Check SharedPreferences for plaintext storage
  - Examine SQLite databases for encryption
  - Review internal storage file permissions

remediation:
  - Use Android Keystore for sensitive keys
  - Encrypt SharedPreferences with EncryptedSharedPreferences
  - Use SQLCipher for database encryption

tools:
  - adb shell
  - sqlite3
  - jadx/apktool

cwe:
  - CWE-312

references:
  - https://mas.owasp.org/MASTG/tests/android/MASVS-STORAGE/
```

### 3. Frida Scripts (Future)

**Location**: `data/frida_scripts/`

**Structure**:
```
data/frida_scripts/
├── ssl_pinning_bypass.yaml
├── root_detection_bypass.yaml
├── certificate_pinning.yaml
└── ...
```

## Ingestion Process

### Step 1: Ingest HackerOne Reports

```bash
cd backend

# Full ingestion (all 13,788 reports)
python scripts/ingest_hackerone.py

# With options
python scripts/ingest_hackerone.py \
  --batch-size 100 \
  --collection hackerone_reports \
  --data-dir ../data/hackerone_reports

# Expected output:
# 📁 Loading HackerOne reports from: ../data/hackerone_reports
# ✅ Loaded 13,788 reports from 30 directories
#
# 📊 Ingesting 13,788 reports into 'hackerone_reports' collection...
#    Batch size: 100
#
# 🔧 Initializing embedding service...
# 🔧 Initializing Qdrant service...
#    Collection 'hackerone_reports' currently has 0 points
#
# Ingesting batches: 100%|██████████| 138/138 [12:34<00:00,  5.47s/it]
#
# ✅ Ingestion complete!
#    Total items in collection: 13,788
#    New items added: 13,788
```

**What happens during ingestion:**
1. **Load YAML files**: Parse all reports from subdirectories
2. **Create searchable text**: Combine title + description + steps + impact
3. **Generate embeddings**: Use sentence-transformers (all-mpnet-base-v2)
4. **Upload to Qdrant**: Batch upsert (100 at a time)

**Time estimate**: ~10-15 minutes for 13,788 reports

### Step 2: Ingest OWASP Knowledge

```bash
cd backend

# Ingest OWASP MASTG/MASVS knowledge
python scripts/ingest_owasp.py

# With options
python scripts/ingest_owasp.py \
  --batch-size 50 \
  --collection owasp_knowledge \
  --data-dir ../data/owasp

# Expected output:
# 📁 Loading OWASP knowledge from: ../data/owasp
# ✅ Loaded 8 knowledge items
#    Categories: Authentication, Cryptography, Data Storage, Network Communication
#
# 📊 Ingesting 8 OWASP knowledge items into 'owasp_knowledge' collection...
#    Batch size: 50
#
# 🔧 Initializing embedding service...
# 🔧 Initializing Qdrant service...
#    Collection 'owasp_knowledge' currently has 0 points
#
# Ingesting batches: 100%|██████████| 1/1 [00:02<00:00,  2.15s/it]
#
# ✅ Ingestion complete!
#    Total items in collection: 8
#    New items added: 8
```

**Time estimate**: < 1 minute

### Step 3: Verify Ingestion

```bash
# Check collection counts
curl http://localhost:6333/collections/hackerone_reports | jq '.result.points_count'
# Expected: 13788

curl http://localhost:6333/collections/owasp_knowledge | jq '.result.points_count'
# Expected: 8
```

## Ingestion Script Details

### ingest_hackerone.py

**Command-line options:**
```bash
python scripts/ingest_hackerone.py --help

Options:
  --batch-size INT     Number of items per batch (default: 100)
  --collection STR     Qdrant collection name (default: hackerone_reports)
  --data-dir PATH      Path to HackerOne reports (default: ../data/hackerone_reports)
```

**Key functions:**
```python
def load_hackerone_reports(base_dir: Path) -> List[Dict[str, Any]]:
    """Load all HackerOne reports from YAML files."""
    # Iterates through vulnerability type directories
    # Loads YAML files, normalizes data

def create_searchable_text(report: Dict[str, Any]) -> str:
    """Create comprehensive searchable text."""
    # Concatenates: title + description + steps + impact + mitigation

async def ingest_batch(reports, collection_name, batch_size=100):
    """Ingest reports in batches."""
    # 1. Initialize embedding service
    # 2. Generate embeddings
    # 3. Upload to Qdrant
```

### ingest_owasp.py

**Command-line options:**
```bash
python scripts/ingest_owasp.py --help

Options:
  --batch-size INT     Number of items per batch (default: 50)
  --collection STR     Qdrant collection name (default: owasp_knowledge)
  --data-dir PATH      Path to OWASP YAML files (default: ../data/owasp)
```

**Key functions:**
```python
def load_owasp_knowledge(data_dir: Path) -> List[Dict[str, Any]]:
    """Load all OWASP knowledge from YAML files."""

def create_searchable_text(knowledge: Dict[str, Any]) -> str:
    """Create comprehensive searchable text."""
    # Concatenates: title + description + testing_steps + remediation

async def ingest_batch(knowledge_list, collection_name, batch_size=50):
    """Ingest OWASP knowledge in batches."""
```

## Updating Knowledge Base

### Adding New HackerOne Reports

1. **Add YAML files** to appropriate directory:
   ```bash
   data/hackerone_reports/sql_injection/report_new.yaml
   ```

2. **Re-run ingestion** (existing reports are updated, not duplicated):
   ```bash
   python scripts/ingest_hackerone.py
   ```

3. **Verify**:
   ```bash
   curl http://localhost:6333/collections/hackerone_reports | jq '.result.points_count'
   ```

### Adding New OWASP Tests

1. **Create YAML file**:
   ```bash
   data/owasp/session_management.yaml
   ```

2. **Follow schema**:
   ```yaml
   id: MASTG-TEST-0030
   category: Authentication
   title: Testing Session Management
   # ... (see sample above)
   ```

3. **Re-run ingestion**:
   ```bash
   python scripts/ingest_owasp.py
   ```

### Deleting Data

**Delete entire collection:**
```bash
curl -X DELETE http://localhost:6333/collections/hackerone_reports
curl -X DELETE http://localhost:6333/collections/owasp_knowledge
```

**Delete specific points** (by ID):
```bash
curl -X POST http://localhost:6333/collections/hackerone_reports/points/delete \
  -H 'Content-Type: application/json' \
  -d '{"points": ["h1_report_123456"]}'
```

## Troubleshooting Ingestion

### Issue: "Connection refused" to Qdrant

**Cause**: Qdrant not running

**Fix**:
```bash
docker-compose --profile rag up -d qdrant
curl http://localhost:6333/
```

### Issue: "Collection already exists"

**Cause**: Re-running ingestion

**Fix**: This is normal. Ingestion script uses `upsert`, which updates existing records.

### Issue: Embedding generation is slow

**Cause**: CPU-bound sentence-transformers

**Fix**:
```bash
# Use GPU acceleration (if available)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Or reduce batch size
python scripts/ingest_hackerone.py --batch-size 50
```

### Issue: Out of memory during ingestion

**Cause**: Loading all reports into memory

**Fix**: Increase Docker memory limit or use smaller batches:
```bash
# Edit docker-compose.yml
qdrant:
  mem_limit: 4g  # Increase from default

# Use smaller batches
python scripts/ingest_hackerone.py --batch-size 25
```

### Issue: YAML parsing error

**Cause**: Malformed YAML file

**Fix**: Check the error message for file path, fix YAML syntax
```bash
# Error loading data/hackerone_reports/sql_injection/report_123.yaml: ...
```

### Issue: Missing embeddings model

**Cause**: First run downloads model from HuggingFace

**Fix**: Wait for download to complete (happens once)
```bash
# Model downloaded to: ~/.cache/huggingface/
# Size: ~420MB for all-mpnet-base-v2
```

## Data Format Standards

### HackerOne Report YAML

**Required fields:**
- `id`: Unique identifier (e.g., `h1_report_123456`)
- `title`: Short vulnerability title
- `program`: Bug bounty program name
- `severity`: critical | high | medium | low | info
- `weakness`: Vulnerability type (e.g., sql_injection)
- `description`: Detailed description

**Optional but recommended:**
- `bounty_awarded`: Dollar amount (e.g., `$2,500`)
- `steps_to_reproduce`: List of steps
- `impact`: Attack impact
- `mitigation`: Fix recommendations
- `cwe`: List of CWE IDs
- `references`: List of URLs

### OWASP Knowledge YAML

**Required fields:**
- `id`: MASTG test ID (e.g., `MASTG-TEST-0001`)
- `category`: Category name
- `title`: Test case title
- `platform`: android | ios
- `masvs_id`: MASVS requirement ID

**Optional but recommended:**
- `owasp_category`: OWASP Mobile Top 10 category
- `description`: Detailed description
- `vulnerability_indicators`: List of indicators
- `testing_steps`: List of test steps
- `remediation`: List of fixes
- `tools`: List of tools used
- `cwe`: List of CWE IDs
- `references`: List of URLs

## Best Practices

### 1. Incremental Updates

Instead of re-ingesting everything:
```bash
# Only ingest new reports from a specific directory
python scripts/ingest_hackerone.py \
  --data-dir ../data/hackerone_reports/new_reports
```

### 2. Backup Before Major Updates

```bash
# Backup Qdrant data volume
docker run --rm \
  -v droidguard-qdrant_data:/data \
  -v $(pwd)/backup:/backup \
  alpine tar czf /backup/qdrant_backup_$(date +%Y%m%d).tar.gz /data
```

### 3. Monitor Collection Health

```bash
# Check collection info
curl http://localhost:6333/collections/hackerone_reports | jq

# Get sample points
curl http://localhost:6333/collections/hackerone_reports/points/scroll \
  -H 'Content-Type: application/json' \
  -d '{"limit": 5}' | jq
```

### 4. Version Control for Data

Keep YAML files in git:
```bash
git add data/owasp/*.yaml
git commit -m "Add new OWASP test cases"
```

## Performance Tips

### 1. Parallel Ingestion

For very large datasets, split into multiple processes:
```bash
# Terminal 1
python scripts/ingest_hackerone.py --data-dir ../data/hackerone_reports/batch1

# Terminal 2
python scripts/ingest_hackerone.py --data-dir ../data/hackerone_reports/batch2
```

### 2. Optimize Batch Size

- **Small batches** (25-50): Lower memory, slower overall
- **Large batches** (100-200): Higher memory, faster overall

Find optimal batch size:
```bash
time python scripts/ingest_hackerone.py --batch-size 50
time python scripts/ingest_hackerone.py --batch-size 100
time python scripts/ingest_hackerone.py --batch-size 200
```

### 3. Use SSD for Qdrant

Edit `docker-compose.yml` to use SSD mount:
```yaml
volumes:
  qdrant_data:
    driver: local
    driver_opts:
      type: none
      device: /mnt/ssd/qdrant
      o: bind
```

## Next Steps

After ingestion is complete:
1. **Enable RAG**: Set `RAG_ENABLED=true` in `.env`
2. **Test queries**: See [Usage Guide](./USAGE.md)
3. **Run a scan**: RAG will automatically enhance results
4. **Monitor metrics**: Check `rag_enabled`, `rag_calibrated_findings` in reports
