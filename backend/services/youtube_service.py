import os
import httpx
from core.logging import get_logger
from core.config import get_settings

logger = get_logger("youtube_service")

async def search_youtube_course(skill_name: str, difficulty: str) -> dict | None:
    """Fallback: Search YouTube for a tutorial video if catalog lookup fails."""
    settings = get_settings()
    api_key = settings.YOUTUBE_API_KEY or os.getenv("Youtube_API_KEY")
    
    if not api_key:
        logger.warning("YouTube API key not configured. Skipping fallback search.")
        return None

    query = f"{skill_name} {difficulty} tutorial course full"
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "maxResults": 1,
                    "q": query,
                    "type": "video",
                    "videoDuration": "long", # bias towards courses
                    "key": api_key,
                },
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()
            
            items = data.get("items", [])
            if not items:
                return None
                
            video = items[0]
            video_id = video["id"]["videoId"]
            snippet = video["snippet"]
            
            return {
                "course_id": f"yt-{video_id}",
                "title": snippet["title"],
                "provider": "YouTube",
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "estimated_hours": 2.0, # Approximate for a YouTube tutorial
                "difficulty": difficulty,
                "format": "video",
            }
    except Exception as e:
        logger.error(f"YouTube search failed for query '{query}': {e}")
        return None
