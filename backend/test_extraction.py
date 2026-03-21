import asyncio
import traceback
from chains.extraction_chain import extract_skills_from_text

async def test():
    try:
        res = await extract_skills_from_text("I know Python, Java, and React.")
        print("Success:", res)
    except Exception as e:
        print("Failed!")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test())
