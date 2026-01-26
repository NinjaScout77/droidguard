"""Ingest OWASP MASTG/MASVS knowledge into Qdrant vector database.

This script:
1. Reads YAML files from data/owasp/
2. Extracts OWASP security testing guidance
3. Generates embeddings using the embedding service
4. Uploads to Qdrant owasp_knowledge collection

Usage:
    cd backend
    python scripts/ingest_owasp.py [--batch-size 50] [--collection owasp_knowledge]
"""

import asyncio
import sys
import yaml
from pathlib import Path
from typing import List, Dict, Any
import argparse
from tqdm import tqdm

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.rag.embedder import embedding_service
from app.rag.qdrant_client import qdrant_service


def load_owasp_knowledge(data_dir: Path) -> List[Dict[str, Any]]:
    """Load all OWASP knowledge from YAML files.

    Args:
        data_dir: Directory containing OWASP YAML files.

    Returns:
        List of knowledge dictionaries.
    """
    knowledge = []

    # Load each YAML file
    for yaml_file in data_dir.glob("*.yaml"):
        try:
            with open(yaml_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data:
                continue

            # Add source file for debugging
            data['source_file'] = str(yaml_file.relative_to(data_dir.parent))

            knowledge.append(data)

        except Exception as e:
            print(f"Error loading {yaml_file}: {e}")
            continue

    return knowledge


def create_searchable_text(knowledge: Dict[str, Any]) -> str:
    """Create comprehensive searchable text from knowledge fields.

    Args:
        knowledge: Knowledge dictionary.

    Returns:
        Combined text for embedding.
    """
    parts = []

    # Core fields
    if knowledge.get('id'):
        parts.append(f"ID: {knowledge['id']}")

    if knowledge.get('title'):
        parts.append(f"Title: {knowledge['title']}")

    if knowledge.get('category'):
        parts.append(f"Category: {knowledge['category']}")

    if knowledge.get('masvs_id'):
        parts.append(f"MASVS: {knowledge['masvs_id']}")

    if knowledge.get('owasp_category'):
        parts.append(f"OWASP Category: {knowledge['owasp_category']}")

    if knowledge.get('description'):
        parts.append(f"Description: {knowledge['description']}")

    # Vulnerability indicators
    if knowledge.get('vulnerability_indicators'):
        indicators = knowledge['vulnerability_indicators']
        if isinstance(indicators, list):
            parts.append(f"Indicators: {', '.join(indicators)}")
        elif isinstance(indicators, str):
            parts.append(f"Indicators: {indicators}")

    # Testing steps
    if knowledge.get('testing_steps'):
        steps = knowledge['testing_steps']
        if isinstance(steps, list):
            parts.append(f"Testing: {', '.join(steps)}")
        elif isinstance(steps, str):
            parts.append(f"Testing: {steps}")

    # Remediation
    if knowledge.get('remediation'):
        remediation = knowledge['remediation']
        if isinstance(remediation, list):
            parts.append(f"Remediation: {', '.join(remediation)}")
        elif isinstance(remediation, str):
            parts.append(f"Remediation: {remediation}")

    # Example findings
    if knowledge.get('example_findings'):
        examples = knowledge['example_findings']
        if isinstance(examples, list):
            parts.append(f"Examples: {', '.join(examples)}")

    # Tools
    if knowledge.get('tools'):
        tools = knowledge['tools']
        if isinstance(tools, list):
            parts.append(f"Tools: {', '.join(tools)}")

    # Tags
    if knowledge.get('tags'):
        tags = knowledge['tags']
        if isinstance(tags, list):
            parts.append(f"Tags: {', '.join(tags)}")

    # Join all parts
    return " | ".join(parts)


def prepare_metadata(knowledge: Dict[str, Any]) -> Dict[str, Any]:
    """Prepare metadata for Qdrant storage.

    Args:
        knowledge: Knowledge dictionary.

    Returns:
        Metadata dictionary (Qdrant-compatible).
    """
    metadata = {
        'id': knowledge.get('id', 'unknown'),
        'title': knowledge.get('title', ''),
        'category': knowledge.get('category', 'unknown'),
        'platform': knowledge.get('platform', 'android'),
        'masvs_id': knowledge.get('masvs_id', 'unknown'),
        'owasp_category': knowledge.get('owasp_category', 'unknown'),
        'source_file': knowledge.get('source_file', ''),
    }

    # Add CWE if present
    if knowledge.get('cwe'):
        cwe = knowledge['cwe']
        if isinstance(cwe, list):
            metadata['cwe'] = ', '.join(cwe)
        else:
            metadata['cwe'] = str(cwe)

    # Only include non-empty fields
    return {k: v for k, v in metadata.items() if v not in ['null', None, '', 'unknown']}


async def ingest_batch(
    knowledge_list: List[Dict[str, Any]],
    collection_name: str,
    batch_size: int = 50
) -> None:
    """Ingest OWASP knowledge in batches.

    Args:
        knowledge_list: List of knowledge dictionaries.
        collection_name: Target Qdrant collection.
        batch_size: Number of items per batch.
    """
    total = len(knowledge_list)
    print(f"\n📊 Ingesting {total} OWASP knowledge items into '{collection_name}' collection...")
    print(f"   Batch size: {batch_size}")

    # Initialize services
    print("\n🔧 Initializing embedding service...")
    await embedding_service.initialize()

    print("🔧 Initializing Qdrant service...")
    await qdrant_service.initialize()

    # Check collection count
    try:
        count = await qdrant_service.count(collection_name)
        print(f"   Collection '{collection_name}' currently has {count} points")
    except Exception:
        print(f"   Collection '{collection_name}' is empty or doesn't exist yet")
        count = 0

    # Process in batches
    for i in tqdm(range(0, total, batch_size), desc="Ingesting batches"):
        batch = knowledge_list[i:i + batch_size]

        # Prepare texts and metadata
        texts = [create_searchable_text(k) for k in batch]
        metadatas = [prepare_metadata(k) for k in batch]
        ids = [f"owasp_{k.get('id', str(i))}" for k in batch]

        # Generate embeddings
        try:
            embeddings = await embedding_service.embed(texts)
        except Exception as e:
            print(f"\n❌ Error generating embeddings for batch {i//batch_size}: {e}")
            continue

        # Upload to Qdrant
        try:
            await qdrant_service.upsert(
                collection_name=collection_name,
                texts=texts,
                embeddings=embeddings,
                metadata=metadatas,
                ids=ids
            )
        except Exception as e:
            print(f"\n❌ Error uploading batch {i//batch_size} to Qdrant: {e}")
            continue

    # Final count
    final_count = await qdrant_service.count(collection_name)
    print(f"\n✅ Ingestion complete!")
    print(f"   Total items in collection: {final_count}")
    print(f"   New items added: {final_count - count}")


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Ingest OWASP knowledge into Qdrant")
    parser.add_argument(
        '--batch-size',
        type=int,
        default=50,
        help='Number of items per batch (default: 50)'
    )
    parser.add_argument(
        '--collection',
        type=str,
        default='owasp_knowledge',
        help='Qdrant collection name (default: owasp_knowledge)'
    )
    parser.add_argument(
        '--data-dir',
        type=Path,
        default=Path(__file__).parent.parent.parent / 'data' / 'owasp',
        help='Path to OWASP knowledge directory'
    )

    args = parser.parse_args()

    # Load knowledge
    print(f"\n📁 Loading OWASP knowledge from: {args.data_dir}")
    if not args.data_dir.exists():
        print(f"❌ Error: Directory not found: {args.data_dir}")
        sys.exit(1)

    knowledge_list = load_owasp_knowledge(args.data_dir)

    if not knowledge_list:
        print("❌ No OWASP knowledge found!")
        sys.exit(1)

    print(f"✅ Loaded {len(knowledge_list)} knowledge items")

    # Get unique categories
    categories = set(k.get('category', 'unknown') for k in knowledge_list)
    print(f"   Categories: {', '.join(sorted(categories))}")

    # Ingest
    await ingest_batch(
        knowledge_list=knowledge_list,
        collection_name=args.collection,
        batch_size=args.batch_size
    )


if __name__ == '__main__':
    asyncio.run(main())
