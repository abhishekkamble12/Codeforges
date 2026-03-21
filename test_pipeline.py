import httpx
import time
import asyncio

async def main():
    base_url = "http://localhost:8000/api/v1"
    
    print("Uploading files...")
    with open("test_resume.txt", "rb") as f_res, open("test_jd.txt", "rb") as f_jd:
        files = {
            "resume_file": ("test_resume.txt", f_res, "text/plain"),
            "jd_file": ("test_jd.txt", f_jd, "text/plain")
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{base_url}/upload", files=files)
            resp.raise_for_status()
            session_data = resp.json()
            session_id = session_data["session_id"]
            print(f"Session ID: {session_id}")
            
    print("Starting analysis...")
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{base_url}/analyze", json={
            "session_id": session_id,
            "candidate_name": "John Doe",
            "target_role": "AI Developer",
            "company": "Tech Corp"
        })
        resp.raise_for_status()
        
    print("Polling for results (this may take 30-60 seconds)...")
    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            resp = await client.get(f"{base_url}/pathway/{session_id}")
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == "processing":
                   print("Processing...")
                   await asyncio.sleep(5)
                   continue
                
                print("\n" + "="*50)
                print(" ANALYSIS COMPLETE! ".center(50, "="))
                print("="*50 + "\n")
                
                summary = data.get('analysis_summary', {})
                print(f"Readiness Score: {summary.get('competency_coverage_percent', 0)}%")
                print(f"Total gaps identified: {len(data.get('learning_modules', []))}\n")
                
                print("RAW DATA:")
                print("Candidate Skills:", [s['name'] for s in data.get('candidate_skills', [])] if data.get('candidate_skills') else "None")
                print("Required Skills:", [s['name'] for s in data.get('required_skills', [])] if data.get('required_skills') else "None")
                print("Gaps:", len(data.get('gaps', [])))
                
                print(" GENERATED LEARNING PATHWAY & URLs ".center(50, "-"))
                
                for mod in data.get("learning_modules", []):
                    c = mod.get('course', {})
                    print(f"\n→ {c.get('title', 'Unknown')}")
                    print(f"  Skill Gap: {mod.get('skill_name')}")
                    print(f"  Provider: [{c.get('provider', 'N/A')}]")
                    print(f"  URL: {c.get('url', 'No URL provided!')}")
                    print(f"  Reasoning (powered by Tavily): {mod.get('reasoning_trace', '')}")
                print("\n" + "-"*50)
                break
            else:
                try:
                    data = resp.json()
                    status = data.get("status")
                    if status == "processing":
                        print("Processing...")
                        await asyncio.sleep(5)
                    elif status == "failed":
                        print("Failed!")
                        break
                    else:
                        print("Returned non-200. Will retry. Response:", data)
                        await asyncio.sleep(5)
                except Exception as e:
                    print(resp.status_code)
                    await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
