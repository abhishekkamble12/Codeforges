import asyncio
from core.config import get_settings
from services.sessions_service import create_uploaded_session

async def test():
    try:
        print("Testing DB insert...")
        await create_uploaded_session(
            session_id="test-session-123",
            resume_storage_path="uploads/test/resume.pdf",
            jd_storage_path="uploads/test/jd.pdf"
        )
        print("Insert successful!")
    except Exception as e:
        print(f"Error: {e}")
        print(f"Cause: {e.__cause__}")

if __name__ == "__main__":
    asyncio.run(test())
