"""MVP API uses upstream request/response contracts and Vue client endpoints.
Synthetic cases only; volatile bounded sessions, no Redis/MySQL requirement.
"""
import asyncio
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field
from src.api.models import ConsultationRequest
from src.triage.engine import Engine
from src.triage.v2 import EngineV2
from src.triage.v3 import EngineV3
from src.triage.llm_config import probe
from src.triage.retrieval import ROOT

class Request(ConsultationRequest):
    session_id: str = Field(min_length=1,max_length=128,pattern=r'^[a-zA-Z0-9_-]+$',default='default')
    product_version: Literal['v1','v2','v3'] = 'v1'
    prompt_version: Literal['v0','v1'] = 'v1'
    rag_version: Literal['v0','v1','v2'] = 'v2'

engine = Engine('local')
engine_v2 = None
engine_v3 = None
semantic_status='not_initialized'
model_status={'successful':False,'reason':'not_probed'}

@asynccontextmanager
async def lifespan(app):
    global model_status, engine_v2, engine_v3, semantic_status
    requested=os.getenv('TRIAGE_MODE','auto')
    if requested not in ('local','online','auto'):raise ValueError('TRIAGE_MODE must be local/online/auto')
    model_status=await asyncio.to_thread(probe) if requested!='local' else {'successful':False,'reason':'local_requested'}
    engine.mode='online' if model_status['successful'] else 'local'
    try:
        engine_v2=EngineV2(engine.mode)
        semantic_status=engine_v2.semantic_status
    except (ImportError,FileNotFoundError,ValueError):
        engine_v2=EngineV2(engine.mode,retrieval='lexical')
        semantic_status='unavailable_using_lexical'
    engine_v3=EngineV3(engine.mode,retrieval=engine_v2.retrieval_mode)
    yield

app = FastAPI(title='医疗导诊 MVP（仅合成病例）',lifespan=lifespan)
sessions = {}
locks = {}
semaphore = asyncio.Semaphore(5)


def public_response(result):
    """Allowlist public metadata; developer traces never leave the API."""
    allowed={'answer','content','role','intent','symptoms','departments','warnings','urgency','needs_clarification','missing_fields','follow_up_fields','outcome','next_step','collected_slots','task_route','duration_ms','model_called','effective_mode','model_error','disclaimers','mode','prompt_version','rag_version','product_version','quick_replies','pending_facts','mixed_intents','understanding_mode','retrieval_backend','active_subject'}
    public={k:v for k,v in result.items() if k in allowed}
    public['sources']=[{k:v for k,v in source.items() if k in {'id','title','text','trust','departments'}} for source in result.get('sources',[])]
    return public

def now(): return datetime.now(timezone.utc).isoformat()

@app.get('/api/health')
def health():
    return dict(status='degraded',agent_system_ready=True,vector_index_loaded=True,neo4j_connected=False,
        mode=engine.mode,product_version='v3',semantic_status=semantic_status,model_status=model_status,requested_mode=os.getenv('TRIAGE_MODE','auto'),
        available_versions={'prompt':['v0','v1'],'rag':['v0','v1','v2'],'phase2_rag':{'V0':'v1','V1':'v2'}},embedding='bge_small_zh_onnx' if engine_v2 and engine_v2.retrieval_mode=='semantic' else 'lexical_hash_bigrams_not_bge',knowledge_trust='upstream_unverified',sessions='volatile',version='mvp-1')

@app.post('/api/consult')
async def consult(req: Request):
    if not req.query.strip(): raise HTTPException(422,'请输入症状或就诊问题')
    if req.session_id not in locks:
        if len(locks)>=200: raise HTTPException(429,'会话数量已达演示上限，请重启或删除旧会话')
        locks[req.session_id]=asyncio.Lock()
    async with semaphore, locks[req.session_id]:
        session=sessions.setdefault(req.session_id,dict(messages=[],created_at=now(),updated_at=now(),title=req.query[:30]))
        if len(session['messages'])>=40: raise HTTPException(409,'本演示最多20轮，请重置会话')
        selected=engine if req.product_version=='v1' else (engine_v2 or EngineV2(engine.mode)) if req.product_version=='v2' else (engine_v3 or EngineV3(engine.mode))
        result=await asyncio.to_thread(selected.run,req.query,list(session['messages']),req.prompt_version,req.rag_version)
        session['messages'].extend([dict(role='user',content=req.query),dict(role='assistant',content=result['answer'],**{k:v for k,v in result.items() if k!='answer'})])
        session['updated_at']=now()
        return dict(**public_response(result),timestamp=now())

@app.post('/api/consult/stream')
async def stream(req: Request):
    result=await consult(req)
    async def events():
        yield 'event: answer\ndata: '+json.dumps(result,ensure_ascii=False)+'\n\n'
        yield 'event: done\ndata: [DONE]\n\n'
    return StreamingResponse(events(),media_type='text/event-stream')

@app.get('/api/conversations')
def conversations():
    return {'conversations':[dict(id=k,**{f:s[f] for f in ['title','created_at','updated_at']}) for k,s in sorted(sessions.items(),key=lambda x:x[1]['updated_at'],reverse=True)]}

@app.get('/api/conversations/{sid}')
def conversation(sid:str):
    if sid not in sessions: raise HTTPException(404,'会话不存在或服务已重启')
    return dict(conversation_id=sid,messages=[public_response(m) for m in sessions[sid]['messages']])

@app.delete('/api/conversations/{sid}')
async def reset(sid:str):
    lock=locks.get(sid)
    if lock:
        async with lock: sessions.pop(sid,None)
    # Retain lock identity until restart to avoid concurrent reset races.
    return dict(deleted=sid)

if (ROOT/'frontend/dist').is_dir():
    app.mount('/',StaticFiles(directory=ROOT/'frontend/dist',html=True),name='frontend')
