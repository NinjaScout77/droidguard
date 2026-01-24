"""Tests for RAG system (embeddings + Qdrant)."""

import pytest
from app.rag.embedder import embedding_service


@pytest.mark.asyncio
async def test_embedding_service_initialization():
    """Test embedding service initialization."""
    await embedding_service.initialize()
    assert embedding_service.model is not None


@pytest.mark.asyncio
async def test_embedding_single_text():
    """Test generating embedding for single text."""
    await embedding_service.initialize()

    text = "SQL injection vulnerability in Android WebView"
    embedding = await embedding_service.embed(text)

    assert isinstance(embedding, list)
    assert len(embedding) == 768  # all-mpnet-base-v2 dimension


@pytest.mark.asyncio
async def test_embedding_multiple_texts():
    """Test generating embeddings for multiple texts."""
    await embedding_service.initialize()

    texts = [
        "SQL injection in Android",
        "XSS vulnerability in WebView",
        "Exported activity without permission"
    ]
    embeddings = await embedding_service.embed(texts)

    assert isinstance(embeddings, list)
    assert len(embeddings) == 3
    assert all(len(emb) == 768 for emb in embeddings)


@pytest.mark.asyncio
async def test_embedding_dimension():
    """Test getting embedding dimension."""
    dim = embedding_service.get_dimension()
    assert dim == 768
