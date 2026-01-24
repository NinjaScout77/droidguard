"""RAG query engine for knowledge retrieval."""

from typing import List, Dict, Any, Optional

from .embedder import embedding_service
from .qdrant_client import qdrant_service


class RAGQueryEngine:
    """Query engine for retrieving relevant knowledge."""

    def __init__(self):
        """Initialize query engine."""
        self.embedder = embedding_service
        self.vector_db = qdrant_service

    async def initialize(self) -> None:
        """Initialize embedder and vector DB."""
        await self.embedder.initialize()
        await self.vector_db.initialize()

    async def query_hackerone_reports(
        self,
        query: str,
        top_k: int = 3,
        vulnerability_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Search HackerOne reports for similar vulnerabilities.

        Args:
            query: Search query (e.g., "SQL injection in Android WebView").
            top_k: Number of results to return.
            vulnerability_type: Optional filter by vulnerability type.

        Returns:
            List of relevant HackerOne reports with similarity scores.
        """
        # Generate query embedding
        query_embedding = await self.embedder.embed(query)

        # Build filter
        filters = {}
        if vulnerability_type:
            filters["vulnerability_type"] = vulnerability_type

        # Search
        results = await self.vector_db.search(
            collection_name="hackerone_reports",
            query_embedding=query_embedding,
            top_k=top_k,
            filter_conditions=filters,
            score_threshold=0.5  # Only return relevant matches
        )

        return results

    async def query_owasp_knowledge(
        self,
        query: str,
        top_k: int = 3,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Search OWASP MASTG/MASVS knowledge base.

        Args:
            query: Search query (e.g., "Android biometric authentication").
            top_k: Number of results to return.
            category: Optional filter by OWASP category.

        Returns:
            List of relevant OWASP guidance with similarity scores.
        """
        query_embedding = await self.embedder.embed(query)

        filters = {}
        if category:
            filters["category"] = category

        results = await self.vector_db.search(
            collection_name="owasp_knowledge",
            query_embedding=query_embedding,
            top_k=top_k,
            filter_conditions=filters,
            score_threshold=0.5
        )

        return results

    async def query_frida_scripts(
        self,
        query: str,
        top_k: int = 3,
        platform: str = "android"
    ) -> List[Dict[str, Any]]:
        """Search Frida script library.

        Args:
            query: Search query (e.g., "bypass SSL pinning").
            top_k: Number of results to return.
            platform: Platform filter (default: android).

        Returns:
            List of relevant Frida scripts with similarity scores.
        """
        query_embedding = await self.embedder.embed(query)

        results = await self.vector_db.search(
            collection_name="frida_scripts",
            query_embedding=query_embedding,
            top_k=top_k,
            filter_conditions={"platform": platform},
            score_threshold=0.5
        )

        return results

    async def enhance_finding(
        self,
        finding_title: str,
        finding_description: str,
        vulnerability_type: str
    ) -> Dict[str, Any]:
        """Enhance a finding with knowledge from RAG.

        Args:
            finding_title: Title of the finding.
            finding_description: Description of the finding.
            vulnerability_type: Type of vulnerability.

        Returns:
            Enhanced context with similar reports, guidance, and scripts.
        """
        # Search all knowledge bases
        query = f"{finding_title} {finding_description}"

        similar_reports = await self.query_hackerone_reports(
            query=query,
            top_k=2,
            vulnerability_type=vulnerability_type
        )

        owasp_guidance = await self.query_owasp_knowledge(
            query=query,
            top_k=2
        )

        frida_scripts = await self.query_frida_scripts(
            query=query,
            top_k=2
        )

        return {
            "similar_reports": similar_reports,
            "owasp_guidance": owasp_guidance,
            "frida_scripts": frida_scripts
        }


# Global query engine instance
rag_query_engine = RAGQueryEngine()
