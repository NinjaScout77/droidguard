# RAG Troubleshooting Guide

## Overview

This guide covers common issues with DroidGuard AI's RAG system and their solutions.

## Quick Diagnostics

Run these commands to diagnose RAG issues:

```bash
# 1. Check if Qdrant is running
curl http://localhost:6333/
# Expected: {"title":"qdrant","version":"..."}

# 2. Check collection counts
curl http://localhost:6333/collections/hackerone_reports | jq '.result.points_count'
# Expected: 13788

curl http://localhost:6333/collections/owasp_knowledge | jq '.result.points_count'
# Expected: 8 (or your actual count)

# 3. Check RAG configuration
cat backend/.env | grep RAG
# Expected: RAG_ENABLED=true

# 4. Test embedding service
cd backend
python -c "
from app.rag.embedder import embedding_service
import asyncio
async def test():
    await embedding_service.initialize()
    emb = await embedding_service.embed('test')
    print(f'Embedding dim: {len(emb[0])}')
asyncio.run(test())
"
# Expected: Embedding dim: 768
```

---

## Common Issues

### 1. RAG Not Enhancing Findings

**Symptom:**
```json
{
  "rag_enabled": true,
  "rag_enhanced_findings": 0
}
```

**Possible Causes:**

#### A. Qdrant Not Running

**Check:**
```bash
curl http://localhost:6333/
```

**Fix:**
```bash
docker-compose --profile rag up -d qdrant
```

#### B. Collections Empty

**Check:**
```bash
curl http://localhost:6333/collections/hackerone_reports | jq '.result.points_count'
```

**Fix:**
```bash
cd backend
python scripts/ingest_hackerone.py
python scripts/ingest_owasp.py
```

#### C. Similarity Threshold Too High

**Check:** Edit `backend/app/rag/qdrant_client.py`

**Fix:** Lower the threshold:
```python
# In search() method
score_threshold=0.3  # Default: 0.5
```

#### D. Knowledge Base Doesn't Cover App Type

**Symptom:** App is highly custom/proprietary, no similar reports exist

**Fix:** Either:
- Add relevant vulnerability data to knowledge base
- Accept lower RAG enhancement rate for this app type
- Disable RAG for this specific scan

---

### 2. "Connection Refused" to Qdrant

**Error:**
```
requests.exceptions.ConnectionError: ('Connection aborted.', ConnectionRefusedError(61, 'Connection refused'))
```

**Cause:** Qdrant container not running

**Fix:**
```bash
# Check Qdrant status
docker ps | grep qdrant

# If not running, start it
docker-compose --profile rag up -d qdrant

# Check logs
docker logs droidguard-qdrant

# Verify
curl http://localhost:6333/
```

**If still failing:**
```bash
# Check if port is already in use
lsof -i :6333

# If another process is using port 6333, either:
# 1. Kill that process
# 2. Change Qdrant port in docker-compose.yml and .env
```

---

### 3. Slow RAG Queries

**Symptom:** Scans take significantly longer than expected (>30% overhead)

**Diagnosis:**
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG

# Run scan and check logs
python -m app.cli scan --apk app.apk 2>&1 | grep -i "rag"
```

**Possible Causes:**

#### A. Too Many Results Retrieved

**Check:** Look for `top_k` values in logs

**Fix:** Reduce number of results:
```python
# Edit backend/app/rag/query.py
results = await self.rag_engine.query_hackerone_reports(
    query=query,
    top_k=3  # Reduced from 5
)
```

#### B. Qdrant Resource Constraints

**Check:**
```bash
docker stats droidguard-qdrant
```

**Fix:** Increase resources in `docker-compose.yml`:
```yaml
qdrant:
  image: qdrant/qdrant:latest
  mem_limit: 4g      # Increase from 2g
  cpus: 2            # Increase from 1
```

#### C. Network Latency

**Check:** Measure query latency:
```bash
time curl -X POST http://localhost:6333/collections/hackerone_reports/points/search \
  -H 'Content-Type: application/json' \
  -d '{"vector": [0.1]*768, "limit": 5}'
```

**Fix:** If latency > 100ms:
- Use SSD for Qdrant storage
- Move Qdrant to same machine as backend
- Optimize Qdrant HNSW index parameters

#### D. Embedding Generation Slow

**Check:**
```bash
python -c "
from app.rag.embedder import embedding_service
import asyncio
import time
async def test():
    await embedding_service.initialize()
    start = time.time()
    await embedding_service.embed(['test'] * 100)
    print(f'Time: {time.time() - start:.2f}s')
asyncio.run(test())
"
```

**Fix:** If > 5 seconds:
- Use GPU acceleration (if available)
- Use faster model: `all-MiniLM-L6-v2` (dimension: 384)
- Cache embeddings for repeated queries

---

### 4. "Collection Not Found" Error

**Error:**
```
QdrantException: Collection 'hackerone_reports' not found
```

**Cause:** Collections not created during ingestion

**Fix:**
```bash
cd backend

# Ingest data (creates collections automatically)
python scripts/ingest_hackerone.py
python scripts/ingest_owasp.py

# Verify collections exist
curl http://localhost:6333/collections | jq '.result.collections[].name'
# Expected: ["hackerone_reports", "owasp_knowledge"]
```

**If you want to manually create collections:**
```bash
curl -X PUT http://localhost:6333/collections/hackerone_reports \
  -H 'Content-Type: application/json' \
  -d '{
    "vectors": {
      "size": 768,
      "distance": "Cosine"
    }
  }'
```

---

### 5. Low Similarity Scores (All < 0.5)

**Symptom:**
```
RAG query returned 0 results (all below threshold)
```

**Possible Causes:**

#### A. Query Not Matching Knowledge Base

**Example:** Querying for "iOS vulnerability" in Android-only knowledge base

**Fix:** Ensure knowledge base covers the vulnerability type

#### B. Embedding Model Mismatch

**Cause:** Ingested with one model, querying with another

**Fix:** Re-ingest with correct model:
```bash
# Check current model
cat .env | grep EMBEDDING_MODEL

# If model changed, re-ingest
python scripts/ingest_hackerone.py --force
```

#### C. Threshold Too Strict

**Fix:** Lower threshold temporarily for testing:
```python
# Edit backend/app/rag/qdrant_client.py
score_threshold=0.3  # Lower from 0.5
```

---

### 6. Out of Memory During Ingestion

**Error:**
```
MemoryError: Unable to allocate array with shape (13788, 768)
```

**Cause:** Loading all embeddings into memory at once

**Fix:**

#### A. Reduce Batch Size
```bash
python scripts/ingest_hackerone.py --batch-size 25
```

#### B. Increase Docker Memory
```bash
# Edit docker-compose.yml
qdrant:
  mem_limit: 8g  # Increase from 2g
```

#### C. Process in Chunks
```bash
# Split data into chunks
python scripts/ingest_hackerone.py --data-dir ../data/hackerone_reports/chunk1
python scripts/ingest_hackerone.py --data-dir ../data/hackerone_reports/chunk2
```

---

### 7. Embedding Model Download Fails

**Error:**
```
OSError: Can't load tokenizer for 'sentence-transformers/all-mpnet-base-v2'
```

**Cause:** Network issue downloading from HuggingFace

**Fix:**

#### A. Check Internet Connection
```bash
ping huggingface.co
```

#### B. Use Offline Model
```bash
# Pre-download model
python -c "
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-mpnet-base-v2')
print('Model downloaded to:', model._modules['0'].save_directory)
"

# Model saved to: ~/.cache/huggingface/
```

#### C. Use Alternative Mirror
```python
# Edit backend/app/rag/embedder.py
model = SentenceTransformer(
    'all-mpnet-base-v2',
    cache_folder='/custom/path'
)
```

---

### 8. RAG Metrics Show "rag_enabled: false"

**Symptom:**
```json
{
  "rag_enabled": false,
  "rag_enhanced_findings": 0
}
```

**Possible Causes:**

#### A. Environment Variable Not Set

**Check:**
```bash
cat .env | grep RAG_ENABLED
```

**Fix:**
```bash
echo "RAG_ENABLED=true" >> .env
```

#### B. RAG Initialization Failed

**Check logs:**
```bash
grep -i "rag" backend/logs/app.log
```

**Common errors:**
- "Qdrant connection failed" → Start Qdrant
- "Embedding model not found" → Download model
- "Collections not found" → Run ingestion

#### C. Graceful Degradation Triggered

**Check:**
```bash
grep -i "rag.*warning" backend/logs/app.log
```

**Fix the underlying issue** shown in warning message

---

### 9. Inconsistent Results Between Scans

**Symptom:** Same app, different RAG results each time

**Cause:** Vector search is approximate (HNSW algorithm)

**Expected Behavior:** Small variations (±1-2 results) are normal

**If variations are large:**
```python
# Increase HNSW search precision in Qdrant
# Edit collection creation
curl -X PUT http://localhost:6333/collections/hackerone_reports \
  -H 'Content-Type: application/json' \
  -d '{
    "vectors": {
      "size": 768,
      "distance": "Cosine"
    },
    "hnsw_config": {
      "m": 32,
      "ef_construct": 200  # Higher = more accurate, slower
    }
  }'
```

---

### 10. Bounty Data Missing in Reports

**Symptom:** Reports show "Bounty: N/A" for all findings

**Possible Causes:**

#### A. HackerOne Reports Missing Bounty Field

**Check:**
```bash
grep -r "bounty_awarded" data/hackerone_reports/ | wc -l
```

**Fix:** Ensure YAML files include bounty field:
```yaml
bounty_awarded: "$2,500"  # Not "Unknown" or missing
```

#### B. Ingestion Didn't Parse Bounty

**Check:**
```bash
curl http://localhost:6333/collections/hackerone_reports/points/scroll \
  -H 'Content-Type: application/json' \
  -d '{"limit": 5}' | jq '.result.points[].payload.bounty_awarded'
```

**Fix:** Re-ingest with corrected data:
```bash
python scripts/ingest_hackerone.py --force
```

---

## Performance Tuning

### Optimize for Speed

**Goal:** Minimize RAG overhead (< 10%)

```python
# 1. Reduce top_k
top_k=3  # Instead of 5

# 2. Increase threshold
score_threshold=0.6  # Instead of 0.5

# 3. Use faster embedding model
EMBEDDING_MODEL=all-MiniLM-L6-v2  # 384-dim instead of 768-dim

# 4. Disable RAG for low-priority agents
# Only use RAG in Report Agent (most valuable)
class AttackAgent:
    rag_enabled = False  # Skip RAG in Attack Agent
```

### Optimize for Accuracy

**Goal:** Maximize RAG quality

```python
# 1. Increase top_k
top_k=20  # More context

# 2. Lower threshold
score_threshold=0.4  # More results

# 3. Use better embedding model
EMBEDDING_MODEL=all-mpnet-base-v2  # 768-dim (current)

# 4. Enable RAG for all agents
class AttackAgent:
    rag_enabled = True
```

---

## Debugging Tips

### Enable Debug Logging

```bash
# In .env
LOG_LEVEL=DEBUG

# Or runtime
export LOG_LEVEL=DEBUG
python -m app.cli scan --apk app.apk
```

### Check RAG Query Details

```python
# Add to backend/app/rag/query.py
async def query_hackerone_reports(...):
    logger.debug(f"RAG query: {query}, top_k: {top_k}, filters: {filters}")
    results = await self.vector_db.search(...)
    logger.debug(f"RAG results: {len(results)} matches, scores: {[r['score'] for r in results]}")
    return results
```

### Test RAG Directly

```python
# Test script: test_rag.py
import asyncio
from backend.app.rag.query import rag_query_engine

async def test():
    await rag_query_engine.initialize()

    # Test query
    results = await rag_query_engine.query_hackerone_reports(
        query="SQL injection",
        top_k=5
    )

    print(f"Found {len(results)} results")
    for r in results:
        print(f"  - {r['payload']['title']} (score: {r['score']:.2f})")

asyncio.run(test())
```

### Inspect Qdrant Directly

```bash
# Get collection info
curl http://localhost:6333/collections/hackerone_reports

# Search for specific ID
curl http://localhost:6333/collections/hackerone_reports/points/h1_report_123456

# Get random sample
curl -X POST http://localhost:6333/collections/hackerone_reports/points/scroll \
  -H 'Content-Type: application/json' \
  -d '{"limit": 10, "with_payload": true}'
```

---

## Error Reference

| Error Message | Cause | Solution |
|---------------|-------|----------|
| `Connection refused` | Qdrant not running | Start Qdrant: `docker-compose --profile rag up -d` |
| `Collection not found` | Not ingested | Run ingestion scripts |
| `Score below threshold` | No similar data | Lower threshold or add more data |
| `Embedding model not found` | Model not downloaded | Wait for download or use offline model |
| `MemoryError` | Batch size too large | Reduce `--batch-size` |
| `Timeout waiting for response` | Qdrant overloaded | Increase resources or reduce `top_k` |
| `Invalid vector dimension` | Model mismatch | Re-ingest with correct model |

---

## Getting Help

### Check Logs

```bash
# Backend logs
tail -f backend/logs/app.log | grep -i "rag"

# Qdrant logs
docker logs -f droidguard-qdrant

# Docker compose logs
docker-compose logs -f qdrant
```

### Collect Debug Information

```bash
# Create debug bundle
mkdir debug_rag
cd debug_rag

# 1. Environment
cat ../backend/.env | grep -E "(RAG|QDRANT|EMBEDDING)" > environment.txt

# 2. Qdrant status
curl http://localhost:6333/collections > qdrant_collections.json

# 3. Collection stats
curl http://localhost:6333/collections/hackerone_reports > hackerone_stats.json
curl http://localhost:6333/collections/owasp_knowledge > owasp_stats.json

# 4. Sample data
curl -X POST http://localhost:6333/collections/hackerone_reports/points/scroll \
  -H 'Content-Type: application/json' \
  -d '{"limit": 5, "with_payload": true}' > sample_data.json

# 5. Logs
tail -100 ../backend/logs/app.log > app_log_tail.txt
docker logs droidguard-qdrant > qdrant_log.txt 2>&1

# Create tarball
cd ..
tar czf debug_rag.tar.gz debug_rag/
```

### Report Issue

If problem persists, report issue with:
1. Debug bundle (`debug_rag.tar.gz`)
2. Description of expected vs actual behavior
3. Steps to reproduce
4. DroidGuard AI version

---

## Known Limitations

### 1. Knowledge Base Coverage
- **Limitation:** RAG can only enhance findings that match knowledge base
- **Impact:** Custom/proprietary vulnerabilities get less enhancement
- **Mitigation:** Continuously add new vulnerability data

### 2. Embedding Quality
- **Limitation:** sentence-transformers may miss domain-specific nuances
- **Impact:** Some relevant reports might not be retrieved
- **Mitigation:** Fine-tune embedding model on security data (future)

### 3. Vector Search Approximation
- **Limitation:** HNSW algorithm is approximate, not exact
- **Impact:** Small result variations between runs
- **Mitigation:** Acceptable for most use cases

### 4. Performance Overhead
- **Limitation:** RAG adds 15-20% to scan time
- **Impact:** Longer scans
- **Mitigation:** Disable RAG for quick scans, enable for comprehensive assessments

### 5. Memory Usage
- **Limitation:** Embedding model requires ~500MB RAM
- **Impact:** Higher memory footprint
- **Mitigation:** Use lighter model or disable RAG on low-memory systems

---

## FAQ

### Q: Can I use RAG without Docker?

**A:** Yes, install Qdrant natively:
```bash
wget https://github.com/qdrant/qdrant/releases/latest/download/qdrant-x86_64-unknown-linux-gnu.tar.gz
tar xzf qdrant-x86_64-unknown-linux-gnu.tar.gz
./qdrant
```

### Q: Can I use a different vector database?

**A:** Yes, but requires code changes:
- Implement adapter in `backend/app/rag/`
- Options: Weaviate, Milvus, Pinecone, ChromaDB

### Q: Can I use OpenAI embeddings instead of sentence-transformers?

**A:** Yes:
```python
# Edit backend/app/rag/embedder.py
import openai

class OpenAIEmbedder:
    async def embed(self, texts):
        response = openai.Embedding.create(
            model="text-embedding-ada-002",
            input=texts
        )
        return [r['embedding'] for r in response['data']]
```

### Q: How do I back up RAG data?

**A:** Backup Qdrant volume:
```bash
docker run --rm \
  -v droidguard-qdrant_data:/data \
  -v $(pwd)/backup:/backup \
  alpine tar czf /backup/qdrant_$(date +%Y%m%d).tar.gz /data
```

### Q: Can RAG work offline?

**A:** Yes, after initial setup:
1. Download embedding model once (cached locally)
2. Run Qdrant locally (no internet needed)
3. Knowledge base stored locally

Only internet needed for: Model download (first time), updating knowledge base

---

## Best Practices

1. **Monitor RAG metrics** in every scan
2. **Update knowledge base** monthly
3. **Tune parameters** based on your needs (speed vs accuracy)
4. **Backup Qdrant data** before major updates
5. **Test RAG changes** on small dataset first
6. **Keep logs** for troubleshooting
7. **Document customizations** for your team
