"""Embedding service using Sentence Transformers or Ollama."""

from typing import List, Union
import numpy as np
from sentence_transformers import SentenceTransformer

from ..core.config import settings


class EmbeddingService:
    """Service for generating embeddings from text using sentence-transformers."""

    def __init__(self):
        """Initialize embedding service."""
        self.provider = settings.EMBEDDING_PROVIDER
        self.model_name = settings.EMBEDDING_MODEL
        self.model = None

    async def initialize(self) -> None:
        """Load the embedding model.

        This downloads the model on first run (~400MB for all-mpnet-base-v2).
        Model is cached at ~/.cache/huggingface/
        """
        if self.provider == "sentence-transformers":
            # Load sentence-transformers model
            self.model = SentenceTransformer(self.model_name)
        elif self.provider == "ollama":
            # Ollama embeddings will use HTTP client
            pass
        else:
            raise ValueError(f"Unknown embedding provider: {self.provider}")

    async def embed(self, text: Union[str, List[str]]) -> Union[List[float], List[List[float]]]:
        """Generate embeddings for text.

        Args:
            text: Single text string or list of text strings.

        Returns:
            Embedding vector(s). Single 768-dim vector for single text,
            list of vectors for multiple texts.
        """
        if not self.model and self.provider == "sentence-transformers":
            await self.initialize()

        if self.provider == "sentence-transformers":
            # sentence-transformers returns numpy array
            embeddings = self.model.encode(text, convert_to_numpy=True)

            # Convert to list for JSON serialization
            if isinstance(text, str):
                return embeddings.tolist()
            else:
                return embeddings.tolist()

        elif self.provider == "ollama":
            # Use Ollama API for embeddings
            import httpx

            async with httpx.AsyncClient() as client:
                if isinstance(text, str):
                    response = await client.post(
                        f"{settings.OLLAMA_BASE_URL}/api/embeddings",
                        json={"model": self.model_name, "prompt": text},
                        timeout=30.0
                    )
                    result = response.json()
                    return result["embedding"]
                else:
                    # Batch embedding
                    embeddings = []
                    for t in text:
                        response = await client.post(
                            f"{settings.OLLAMA_BASE_URL}/api/embeddings",
                            json={"model": self.model_name, "prompt": t},
                            timeout=30.0
                        )
                        result = response.json()
                        embeddings.append(result["embedding"])
                    return embeddings

    def get_dimension(self) -> int:
        """Get embedding dimension.

        Returns:
            Embedding vector dimension (768 for all-mpnet-base-v2).
        """
        if self.provider == "sentence-transformers":
            if self.model_name == "all-mpnet-base-v2":
                return 768
            # Add other models as needed
            return 768
        elif self.provider == "ollama":
            if self.model_name == "nomic-embed-text":
                return 768
            return 768


# Global embedding service instance
embedding_service = EmbeddingService()
