# RAG System Architecture

## Overview

This document describes the technical architecture of DroidGuard AI's RAG system, including vector storage, embedding generation, and agent integration patterns.

## Component Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                          Agent Layer                                  │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐          │
│  │  Attack Agent  │  │ Exploit Agent  │  │ Report Agent   │          │
│  │                │  │                │  │                │          │
│  │ - Finding      │  │ - PoC template │  │ - Severity     │          │
│  │   enhancement  │  │   retrieval    │  │   calibration  │          │
│  │ - Missing test │  │ - Frida scripts│  │ - Remediation  │          │
│  │   detection    │  │ - Success prob │  │   guidance     │          │
│  └────────┬───────┘  └────────┬───────┘  └────────┬───────┘          │
│           │                   │                   │                  │
└───────────┼───────────────────┼───────────────────┼──────────────────┘
            │                   │                   │
            └───────────────────┴───────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────────┐
│                        RAG Query Engine                               │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │  query_hackerone_reports(query, top_k, filters)                │  │
│  │  query_owasp_knowledge(query, top_k, category)                 │  │
│  │  query_frida_scripts(query, top_k, platform)                   │  │
│  │  enhance_finding(title, description, category)                 │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                │                                      │
│  ┌────────────────────────────▼──────────────────────────────────┐  │
│  │                    Embedding Service                           │  │
│  │  - Model: all-mpnet-base-v2 (sentence-transformers)           │  │
│  │  - Dimension: 768                                              │  │
│  │  - Batch processing: Up to 100 texts                           │  │
│  └────────────────────────────────────────────────────────────────┘  │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────────┐
│                        Qdrant Client                                  │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │  search(collection, query_embedding, top_k, filters)           │  │
│  │  upsert(collection, texts, embeddings, metadata, ids)          │  │
│  │  count(collection)                                             │  │
│  └────────────────────────────────────────────────────────────────┘  │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────────┐
│                        Qdrant Vector DB                               │
│  ┌──────────────────────┐  ┌──────────────────────┐                  │
│  │ hackerone_reports    │  │ owasp_knowledge      │                  │
│  │ - 13,788 vectors     │  │ - ~100 vectors       │                  │
│  │ - Metadata:          │  │ - Metadata:          │                  │
│  │   * title            │  │   * test_id          │                  │
│  │   * severity         │  │   * category         │                  │
│  │   * bounty_awarded   │  │   * remediation      │                  │
│  │   * program          │  │   * references       │                  │
│  │   * category         │  │   * cwe              │                  │
│  └──────────────────────┘  └──────────────────────┘                  │
│  ┌──────────────────────┐                                            │
│  │ frida_scripts        │                                            │
│  │ - ~50 vectors        │                                            │
│  │ - Metadata:          │                                            │
│  │   * name             │                                            │
│  │   * description      │                                            │
│  │   * category         │                                            │
│  │   * platform         │                                            │
│  └──────────────────────┘                                            │
└──────────────────────────────────────────────────────────────────────┘
```

## Module Structure

```
backend/app/rag/
├── __init__.py
├── embedder.py          # Embedding generation service
├── qdrant_client.py     # Qdrant vector DB client
└── query.py             # RAG query engine (high-level API)

backend/scripts/
├── ingest_hackerone.py  # HackerOne data ingestion
└── ingest_owasp.py      # OWASP knowledge ingestion

data/
├── hackerone_reports/   # 13,788 YAML files
│   ├── sql_injection/
│   ├── xss/
│   ├── authentication/
│   └── ...
└── owasp/               # OWASP MASTG YAML files
    ├── data_storage_insecure.yaml
    ├── network_cleartext_traffic.yaml
    └── crypto_weak_algorithms.yaml
```

## Data Flow

### 1. Ingestion Phase (One-time Setup)

```
┌─────────────────┐
│  YAML Files     │
│  (13,788 H1)    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Ingestion Script                       │
│  1. Parse YAML                          │
│  2. Extract fields                      │
│  3. Create searchable text              │
│  4. Generate metadata                   │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Embedding Service                      │
│  Model: all-mpnet-base-v2              │
│  Input: "Title | Description | ..."     │
│  Output: 768-dim vector                 │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Qdrant Client                          │
│  Batch upsert (100 at a time)          │
│  Collection: hackerone_reports          │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Qdrant Vector DB                       │
│  Stored: vector + metadata              │
└─────────────────────────────────────────┘
```

### 2. Query Phase (Runtime)

```
┌──────────────────┐
│  Agent           │
│  "SQL injection" │
└────────┬─────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  RAG Query Engine                       │
│  query_hackerone_reports(               │
│    query="SQL injection",               │
│    top_k=5,                             │
│    filters={"category": "API"}          │
│  )                                      │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Embedding Service                      │
│  Encode query: "SQL injection"          │
│  → 768-dim query vector                 │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Qdrant Client                          │
│  Vector similarity search:              │
│  - Cosine similarity                    │
│  - Apply metadata filters               │
│  - Return top_k results                 │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│  Results                                │
│  [                                      │
│    {                                    │
│      "score": 0.87,                     │
│      "payload": {                       │
│        "title": "SQL injection in API", │
│        "severity": "high",              │
│        "bounty_awarded": "$2,500"       │
│      }                                  │
│    },                                   │
│    ...                                  │
│  ]                                      │
└─────────────────────────────────────────┘
```

## Embedding Model Details

### Sentence-Transformers (all-mpnet-base-v2)

**Why this model?**
- **Balanced**: Good trade-off between speed and accuracy
- **Semantic**: Captures meaning, not just keywords
- **Domain-agnostic**: Works well for security/technical text
- **Proven**: 768M downloads, widely used

**Specifications:**
- Dimension: 768
- Max tokens: 384 (truncated if longer)
- Language: English
- Task: Semantic similarity

**Alternatives Considered:**
- `nomic-embed-text`: Longer context (8192), but slower
- `text-embedding-ada-002` (OpenAI): Better quality, but requires API key
- `all-MiniLM-L6-v2`: Faster, but lower accuracy

## Vector Search Strategy

### Similarity Metric: Cosine Similarity

```python
similarity = (A · B) / (||A|| * ||B||)
```

- Range: -1 to 1 (we use 0 to 1 after normalization)
- Threshold: 0.5 (configurable, filters out irrelevant results)

### Search Parameters

| Parameter | Default | Purpose |
|-----------|---------|---------|
| `top_k` | 3-20 | Number of results to return |
| `score_threshold` | 0.5 | Minimum similarity score |
| `filter_conditions` | {} | Metadata filters (category, severity, etc.) |

### Metadata Filters

Qdrant supports filtering by metadata fields:

```python
# Example: Find high-severity SQL injection reports
filters = {
    "category": "sql_injection",
    "severity": "high"
}
```

Filters are applied AFTER vector search (hybrid search).

## Agent Integration Pattern

All agents follow the same integration pattern:

### 1. Initialization
```python
def __init__(self, *args, **kwargs):
    super().__init__(AgentType.AGENT_NAME, *args, **kwargs)

    # RAG integration
    self.rag_enabled = settings.RAG_ENABLED
    self.rag_engine = rag_query_engine if self.rag_enabled else None
    self.rag_initialized = False
```

### 2. Lazy Initialization
```python
async def _on_initialize(self, context: Dict[str, Any]) -> None:
    if self.rag_enabled and self.rag_engine and not self.rag_initialized:
        try:
            await self.rag_engine.initialize()
            self.rag_initialized = True
            logger.info("RAG initialized for Agent")
        except Exception as e:
            logger.warning(f"RAG init failed: {e}")
            self.rag_enabled = False
```

### 3. Query with Error Handling
```python
async def _enhance_with_rag(self, finding: Finding) -> Dict:
    if not self.rag_enabled or not self.rag_initialized:
        return {"rag_enabled": False}

    try:
        results = await self.rag_engine.query_hackerone_reports(
            query=f"{finding.category} {finding.title}",
            top_k=5
        )
        return {"rag_enabled": True, "results": results}
    except Exception as e:
        logger.warning(f"RAG query failed: {e}")
        return {"rag_enabled": False, "error": str(e)}
```

### 4. Graceful Degradation
```python
# Agent logic continues with or without RAG
if rag_context.get("rag_enabled"):
    # Use RAG context to enhance LLM prompt
    prompt += f"\nContext: {rag_context['results']}"
else:
    # Proceed without RAG context
    pass

# LLM generates output (with or without RAG)
output = await self.llm.generate(prompt)
```

## Collections Schema

### hackerone_reports Collection

**Vector:**
- Dimension: 768
- Content: `f"{title} | {description} | {steps_to_reproduce} | {impact}"`

**Metadata:**
```python
{
    "id": "h1_report_123456",
    "title": "SQL Injection in User Search API",
    "program": "Company Bug Bounty",
    "severity": "high",
    "weakness": "sql_injection",
    "bounty_awarded": "$2,500",
    "vulnerability_type": "insecure_api",
    "cwe": "CWE-89",
    "steps_to_reproduce": "1. Navigate to...",
    "impact": "Attacker can extract...",
    "mitigation": "Use parameterized queries",
    "references": ["https://..."]
}
```

### owasp_knowledge Collection

**Vector:**
- Dimension: 768
- Content: `f"{title} | {description} | {testing_steps} | {remediation}"`

**Metadata:**
```python
{
    "id": "MASTG-TEST-0001",
    "title": "Testing for Sensitive Data in Local Storage",
    "category": "Data Storage",
    "masvs_id": "MASVS-STORAGE-1",
    "owasp_category": "M2-Insecure-Data-Storage",
    "vulnerability_indicators": ["SharedPreferences", "SQLite"],
    "testing_steps": ["Check SharedPreferences", "..."],
    "remediation": ["Use EncryptedSharedPreferences", "..."],
    "tools": ["adb", "sqlite3"],
    "cwe": "CWE-312",
    "references": ["https://..."]
}
```

### frida_scripts Collection

**Vector:**
- Dimension: 768
- Content: `f"{name} | {description} | {category}"`

**Metadata:**
```python
{
    "name": "ssl_pinning_bypass",
    "description": "Universal SSL/TLS pinning bypass for Android",
    "category": "network",
    "platform": "android",
    "code": "Java.perform(function() {...})",
    "usage": "frida -U -f com.app -l ssl_bypass.js",
    "references": ["https://codeshare.frida.re/@..."]
}
```

## Performance Optimization

### 1. Batch Processing
- Ingestion: Process 50-100 documents per batch
- Embedding: Generate embeddings in batches (faster than one-by-one)
- Upsert: Upload vectors in batches to Qdrant

### 2. Caching
- Embedding service caches model in memory (loaded once)
- Qdrant uses HNSW index for fast approximate nearest neighbor search
- No need for application-level caching (Qdrant is fast enough)

### 3. Async Operations
- All RAG operations are async
- Non-blocking: Agent can continue while RAG query executes
- Parallel queries: Multiple findings can query RAG concurrently

### 4. Early Exit
- `score_threshold=0.5`: Skip irrelevant results early
- `top_k` limits: Don't retrieve more than needed
- Graceful degradation: If RAG fails, agent continues without it

## Error Handling Strategy

### Principle: Never Block Agent Execution

```python
try:
    rag_results = await rag_engine.query(...)
    # Use RAG results
except Exception as e:
    logger.warning(f"RAG query failed: {e}")
    # Continue without RAG
```

### Error Categories

| Error Type | Handling | Impact |
|------------|----------|--------|
| Qdrant connection failed | Log warning, disable RAG | Agent continues without RAG |
| Embedding generation failed | Log error, return empty results | Agent continues without context |
| Query timeout | Log warning, return partial results | Agent gets what's available |
| Invalid collection | Log error, create collection | Auto-recovery on next run |

## Security Considerations

### Data Privacy
- **No PII in vectors**: Only technical vulnerability data
- **Local storage**: Qdrant runs on-premise (not cloud)
- **No external API calls**: Embedding model runs locally

### Access Control
- Qdrant has no authentication by default (runs on localhost)
- Production: Use Qdrant Cloud or set up API key authentication
- Network isolation: Bind Qdrant to `127.0.0.1` only

### Rate Limiting
- No rate limiting needed (local deployment)
- For production: Consider rate limiting RAG queries per scan

## Monitoring & Observability

### Metrics Collected

**Per Agent:**
- `rag_enabled`: boolean
- `rag_queries_count`: total RAG queries made
- `rag_success_rate`: successful queries / total queries
- Agent-specific metrics (e.g., `rag_calibrated_findings`)

**System-wide:**
- Qdrant collection sizes
- Query latency (p50, p95, p99)
- Embedding generation time
- Cache hit rates

### Logging

```python
logger.info("RAG initialized for Attack Agent")
logger.info("Retrieved 5 similar reports for finding_123")
logger.warning("RAG query failed: connection timeout")
logger.error("Qdrant collection not found: hackerone_reports")
```

All RAG operations are logged with context for debugging.

## Scalability

### Current Limits
- **Collection size**: 13,788 reports (comfortable for single Qdrant instance)
- **Concurrent queries**: No limit (Qdrant handles concurrency well)
- **Memory usage**: ~500MB for embeddings + ~1GB for Qdrant

### Future Scalability
- **1M+ reports**: Qdrant can handle millions of vectors
- **Distributed setup**: Qdrant supports clustering
- **Horizontal scaling**: Multiple Qdrant instances behind load balancer

## Future Enhancements

### Planned Features
1. **Hybrid Search**: Combine vector + keyword search
2. **Re-ranking**: Use cross-encoder to re-rank top results
3. **Query Expansion**: Expand user queries with synonyms
4. **Feedback Loop**: Learn from user feedback on RAG quality
5. **Multi-modal**: Support image embeddings for screenshots

### Research Directions
1. **Fine-tuned Models**: Train embeddings specifically on security data
2. **Graph RAG**: Connect related vulnerabilities in a knowledge graph
3. **Temporal RAG**: Weight recent vulnerabilities higher
4. **Explainable RAG**: Show why certain results were retrieved
