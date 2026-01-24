"""Qdrant vector database client for RAG."""

from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    ScoredPoint,
)
from uuid import uuid4

from ..core.config import settings


class QdrantService:
    """Service for interacting with Qdrant vector database."""

    def __init__(self):
        """Initialize Qdrant client."""
        self.client = None
        self.collection_name = settings.QDRANT_COLLECTION

    async def initialize(self) -> None:
        """Connect to Qdrant and create collections if needed."""
        # Create synchronous client (Qdrant client doesn't have async yet)
        self.client = QdrantClient(
            url=settings.QDRANT_URL,
            timeout=30.0
        )

        # Create collections for different knowledge types
        await self._ensure_collection("hackerone_reports", 768)
        await self._ensure_collection("owasp_knowledge", 768)
        await self._ensure_collection("frida_scripts", 768)
        await self._ensure_collection("agent_memory", 768)

    async def _ensure_collection(self, collection_name: str, vector_size: int) -> None:
        """Create collection if it doesn't exist.

        Args:
            collection_name: Name of the collection.
            vector_size: Dimension of embedding vectors (768 for all-mpnet-base-v2).
        """
        collections = self.client.get_collections().collections
        collection_names = [c.name for c in collections]

        if collection_name not in collection_names:
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE  # Cosine similarity for text
                ),
            )

    async def upsert(
        self,
        collection_name: str,
        texts: List[str],
        embeddings: List[List[float]],
        metadata: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> None:
        """Insert or update vectors in collection.

        Args:
            collection_name: Target collection.
            texts: Original text content.
            embeddings: Embedding vectors.
            metadata: Metadata for each text.
            ids: Optional IDs for each point (auto-generated if not provided).
        """
        if not ids:
            ids = [str(uuid4()) for _ in texts]

        points = []
        for i, (text, embedding, meta, point_id) in enumerate(zip(texts, embeddings, metadata, ids)):
            points.append(
                PointStruct(
                    id=point_id,
                    vector=embedding,
                    payload={
                        "text": text,
                        **meta
                    }
                )
            )

        self.client.upsert(
            collection_name=collection_name,
            points=points
        )

    async def search(
        self,
        collection_name: str,
        query_embedding: List[float],
        top_k: int = 5,
        filter_conditions: Optional[Dict[str, Any]] = None,
        score_threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """Search for similar vectors in collection.

        Args:
            collection_name: Collection to search.
            query_embedding: Query vector.
            top_k: Number of results to return.
            filter_conditions: Optional metadata filters.
            score_threshold: Minimum similarity score (0-1 for cosine).

        Returns:
            List of search results with text, metadata, and score.
        """
        # Build filter if provided
        query_filter = None
        if filter_conditions:
            conditions = []
            for key, value in filter_conditions.items():
                conditions.append(
                    FieldCondition(key=key, match=MatchValue(value=value))
                )
            if conditions:
                query_filter = Filter(must=conditions)

        # Search
        results = self.client.search(
            collection_name=collection_name,
            query_vector=query_embedding,
            limit=top_k,
            query_filter=query_filter,
            score_threshold=score_threshold
        )

        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append({
                "id": result.id,
                "score": result.score,
                "text": result.payload.get("text", ""),
                "metadata": {k: v for k, v in result.payload.items() if k != "text"}
            })

        return formatted_results

    async def delete_collection(self, collection_name: str) -> None:
        """Delete a collection.

        Args:
            collection_name: Collection to delete.
        """
        self.client.delete_collection(collection_name=collection_name)

    async def count(self, collection_name: str) -> int:
        """Get number of points in collection.

        Args:
            collection_name: Collection to count.

        Returns:
            Number of points in collection.
        """
        info = self.client.get_collection(collection_name=collection_name)
        return info.points_count


# Global Qdrant service instance
qdrant_service = QdrantService()
