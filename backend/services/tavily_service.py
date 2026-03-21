import os
import httpx
from core.logging import get_logger
from core.config import get_settings

logger = get_logger("tavily_service")

async def search_tavily(query: str, max_results: int = 3) -> str:
    """Search Tavily for context to enrich LLM responses."""
    settings = get_settings()
    api_key = settings.TAVILY_API_KEY or os.getenv("TAVILY_API_KEY")
    
    if not api_key:
        logger.warning("Tavily API key not configured. Skipping search.")
        return ""

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": api_key,
                    "query": query,
                    "search_depth": "basic",
                    "include_answer": False,
                    "max_results": max_results,
                },
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()
            
            results = data.get("results", [])
            if not results:
                return ""
            
            # Combine snippets
            snippets = [
                f"- {res.get('title', 'Article')}: {res.get('content', '')}"
                for res in results
            ]
            return "\n".join(snippets)
    except Exception as e:
        logger.error(f"Tavily search failed for query '{query}': {e}")
        return ""
