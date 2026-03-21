import asyncio
from services.sessions_service import _get_conn
import json
async def fetch():
    conn = await _get_conn()
    row = await conn.fetchrow("SELECT session_id, candidate_name, target_role, status, error, result FROM sessions WHERE status='complete' ORDER BY created_at DESC LIMIT 1")
    if row:
        print('session:', row['session_id'])
        print('status:', row['status'])
        print('candidate_name:', row['candidate_name'])
        print('target_role:', row['target_role'])
        
        res = row['result']
        if isinstance(res, str): res = json.loads(res)
        
        if res:
            print('learning_pathway length:', len(res.get('learning_pathway', [])))
            print('analysis_summary:', json.dumps(res.get('analysis_summary', {}), indent=2))
            print('result keys:', list(res.keys()))
            if 'learning_path_response' in res:
                 print('learning_path_response keys:', list(res['learning_path_response'].keys()))
        else:
            print('result is None')
    else:
        print('No row found')
            
    await conn.close()
asyncio.run(fetch())
