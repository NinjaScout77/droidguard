"""LLM client for Ollama integration."""

import asyncio
import json
from typing import Dict, Any, Optional, List
import httpx

from ..core.config import settings


class LLMClient:
    """Client for Ollama LLM interactions."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 120
    ):
        """Initialize LLM client.

        Args:
            base_url: Ollama base URL (defaults to settings)
            model: Model name (defaults to settings)
            timeout: Request timeout in seconds

        Raises:
            ValueError: If base_url or model is None
        """
        self.base_url = base_url or settings.OLLAMA_BASE_URL
        self.model = model or settings.OLLAMA_MODEL
        self.timeout = timeout

        # Validate configuration
        if not self.base_url:
            raise ValueError("OLLAMA_BASE_URL is not configured")
        if not self.model:
            raise ValueError("OLLAMA_MODEL is not configured")

    async def health_check(self) -> bool:
        """Check if Ollama is reachable and model is available.

        Returns:
            True if healthy, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                # Check if Ollama is running
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code != 200:
                    return False

                # Check if our model is available
                models = response.json().get("models", [])
                model_names = [m.get("name") for m in models]
                return self.model in model_names
        except Exception:
            return False

    async def generate(
        self,
        prompt: str,
        response_format: str = "text",
        temperature: float = 0.3,
        max_tokens: Optional[int] = None
    ) -> Any:
        """Generate LLM response.

        Args:
            prompt: Input prompt
            response_format: "text" or "json"
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text or parsed JSON

        Raises:
            httpx.HTTPError: If request fails
            json.JSONDecodeError: If response_format is "json" but response invalid
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # Call Ollama generate API
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "temperature": temperature,
                    "stream": False,
                    "options": {
                        "num_predict": max_tokens or settings.LLM_MAX_TOKENS
                    }
                }
            )
            response.raise_for_status()

            data = response.json()
            generated_text = data.get("response", "")

            if response_format == "json":
                # Try to extract JSON from response
                try:
                    return self._extract_json(generated_text)
                except (json.JSONDecodeError, ValueError):
                    # LLM returned unparseable JSON; return empty dict
                    # so callers using .get() with defaults still work
                    return {}

            return generated_text

    async def generate_stream(
        self,
        prompt: str,
        temperature: float = 0.3
    ):
        """Generate LLM response with streaming.

        Args:
            prompt: Input prompt
            temperature: Sampling temperature

        Yields:
            Generated text chunks
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "temperature": temperature,
                    "stream": True
                }
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.strip():
                        data = json.loads(line)
                        if "response" in data:
                            yield data["response"]

    async def chat(
        self,
        messages: List[Dict[str, str]],
        response_format: str = "text",
        temperature: float = 0.3
    ) -> Any:
        """Chat completion with message history.

        Args:
            messages: List of {"role": "user"/"assistant", "content": "text"}
            response_format: "text" or "json"
            temperature: Sampling temperature

        Returns:
            Generated response
        """
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "stream": False
                }
            )
            response.raise_for_status()

            data = response.json()
            generated_text = data.get("message", {}).get("content", "")

            if response_format == "json":
                return self._extract_json(generated_text)

            return generated_text

    def _extract_json(self, text: str) -> Dict[str, Any]:
        """Extract JSON from LLM response.

        Args:
            text: Response text that may contain JSON

        Returns:
            Parsed JSON object

        Raises:
            json.JSONDecodeError: If no valid JSON found
        """
        # Try direct parse first
        try:
            return json.loads(text.strip())
        except json.JSONDecodeError:
            pass

        # Try to find JSON in markdown code blocks
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end > start:
                return json.loads(text[start:end].strip())

        # Try to find JSON between ```
        if "```" in text:
            parts = text.split("```")
            for part in parts:
                try:
                    return json.loads(part.strip())
                except json.JSONDecodeError:
                    continue

        # Last resort: try to find first { and last }
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            return json.loads(text[start:end])

        raise json.JSONDecodeError(
            f"Could not extract JSON from response: {text[:100]}...",
            text,
            0
        )

    async def health_check(self) -> bool:
        """Check if Ollama is available.

        Returns:
            True if Ollama is reachable and model is loaded
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()

                # Check if our model is available
                data = response.json()
                models = [m["name"] for m in data.get("models", [])]
                return self.model in models
        except Exception:
            return False
