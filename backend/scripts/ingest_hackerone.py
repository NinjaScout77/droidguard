"""Ingest HackerOne vulnerability reports into Qdrant vector database.

This script:
1. Reads YAML files from data/hackerone_reports/knowledge_base/
2. Extracts relevant fields and creates searchable text
3. Generates embeddings using the embedding service
4. Uploads to Qdrant hackerone_reports collection
5. Tracks progress and handles errors

Usage:
    cd backend
    python scripts/ingest_hackerone.py [--batch-size 100] [--collection hackerone_reports]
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


def load_hackerone_reports(base_dir: Path) -> List[Dict[str, Any]]:
    """Load all HackerOne reports from YAML files.

    Args:
        base_dir: Base directory containing vulnerability type folders.

    Returns:
        List of report dictionaries with metadata.
    """
    reports = []

    # Iterate through vulnerability type directories
    for vuln_dir in base_dir.iterdir():
        if not vuln_dir.is_dir():
            continue

        vulnerability_type = vuln_dir.name

        # Load each YAML file in the directory
        for yaml_file in vuln_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)

                if not data:
                    continue

                # Add vulnerability type if not already present
                if 'vulnerability_type' not in data:
                    data['vulnerability_type'] = vulnerability_type

                # Add source file for debugging
                data['source_file'] = str(yaml_file.relative_to(base_dir.parent))

                reports.append(data)

            except Exception as e:
                print(f"Error loading {yaml_file}: {e}")
                continue

    return reports


def create_searchable_text(report: Dict[str, Any]) -> str:
    """Create comprehensive searchable text from report fields.

    Args:
        report: Report dictionary.

    Returns:
        Combined text for embedding.
    """
    parts = []

    # Core fields
    if report.get('title'):
        parts.append(f"Title: {report['title']}")

    if report.get('weakness'):
        parts.append(f"Weakness: {report['weakness']}")

    if report.get('vulnerability_type'):
        parts.append(f"Type: {report['vulnerability_type']}")

    if report.get('description') and report['description'] != 'null':
        parts.append(f"Description: {report['description']}")

    if report.get('steps_to_reproduce') and report['steps_to_reproduce'] != 'null':
        parts.append(f"Steps: {report['steps_to_reproduce']}")

    if report.get('impact') and report['impact'] != 'null':
        parts.append(f"Impact: {report['impact']}")

    if report.get('mitigation') and report['mitigation'] != 'null':
        parts.append(f"Mitigation: {report['mitigation']}")

    if report.get('root_cause') and report['root_cause'] != 'null':
        parts.append(f"Root Cause: {report['root_cause']}")

    # Join all parts
    return " | ".join(parts)


def prepare_metadata(report: Dict[str, Any]) -> Dict[str, Any]:
    """Prepare metadata for Qdrant storage.

    Args:
        report: Report dictionary.

    Returns:
        Metadata dictionary (Qdrant-compatible).
    """
    metadata = {
        'id': report.get('id', 'unknown'),
        'program': report.get('program', 'unknown'),
        'title': report.get('title', ''),
        'weakness': report.get('weakness', 'unknown'),
        'vulnerability_type': report.get('vulnerability_type', 'unknown'),
        'severity': report.get('severity', 'unknown'),
        'cwe': report.get('cwe', 'null'),
        'bounty_awarded': report.get('bounty_awarded', '0'),
        'disclosed_at': report.get('disclosed_at', 'null'),
        'reported_at': report.get('reported_at', 'null'),
        'source_file': report.get('source_file', ''),
    }

    # Only include non-null fields
    return {k: v for k, v in metadata.items() if v not in ['null', None, '']}


async def ingest_batch(
    reports: List[Dict[str, Any]],
    collection_name: str,
    batch_size: int = 100
) -> None:
    """Ingest reports in batches.

    Args:
        reports: List of report dictionaries.
        collection_name: Target Qdrant collection.
        batch_size: Number of reports per batch.
    """
    total = len(reports)
    print(f"\n📊 Ingesting {total} reports into '{collection_name}' collection...")
    print(f"   Batch size: {batch_size}")

    # Initialize services
    print("\n🔧 Initializing embedding service...")
    await embedding_service.initialize()

    print("🔧 Initializing Qdrant service...")
    await qdrant_service.initialize()

    # Check if collection exists and get count
    try:
        count = await qdrant_service.count(collection_name)
        print(f"   Collection '{collection_name}' currently has {count} points")
    except Exception:
        print(f"   Collection '{collection_name}' is empty or doesn't exist yet")
        count = 0

    # Process in batches
    for i in tqdm(range(0, total, batch_size), desc="Ingesting batches"):
        batch = reports[i:i + batch_size]

        # Prepare texts and metadata
        texts = [create_searchable_text(report) for report in batch]
        metadatas = [prepare_metadata(report) for report in batch]
        ids = [f"h1_{report.get('id', str(i))}" for report in batch]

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
    print(f"   Total reports in collection: {final_count}")
    print(f"   New reports added: {final_count - count}")


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Ingest HackerOne reports into Qdrant")
    parser.add_argument(
        '--batch-size',
        type=int,
        default=100,
        help='Number of reports per batch (default: 100)'
    )
    parser.add_argument(
        '--collection',
        type=str,
        default='hackerone_reports',
        help='Qdrant collection name (default: hackerone_reports)'
    )
    parser.add_argument(
        '--data-dir',
        type=Path,
        default=Path(__file__).parent.parent.parent / 'data' / 'hackerone_reports' / 'knowledge_base',
        help='Path to HackerOne reports directory'
    )

    args = parser.parse_args()

    # Load reports
    print(f"\n📁 Loading reports from: {args.data_dir}")
    if not args.data_dir.exists():
        print(f"❌ Error: Directory not found: {args.data_dir}")
        sys.exit(1)

    reports = load_hackerone_reports(args.data_dir)

    if not reports:
        print("❌ No reports found!")
        sys.exit(1)

    print(f"✅ Loaded {len(reports)} reports")

    # Get unique vulnerability types
    vuln_types = set(r.get('vulnerability_type', 'unknown') for r in reports)
    print(f"   Vulnerability types: {len(vuln_types)}")
    print(f"   Types: {', '.join(sorted(list(vuln_types))[:10])}{'...' if len(vuln_types) > 10 else ''}")

    # Ingest
    await ingest_batch(
        reports=reports,
        collection_name=args.collection,
        batch_size=args.batch_size
    )


if __name__ == '__main__':
    asyncio.run(main())
