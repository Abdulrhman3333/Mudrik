"""M1 · 3.1. Run from repo root: python -m uvicorn backend.main:app --reload"""
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from backend.schemas import SessionOut, MessageIn, MessageOut, AppSpec
from backend.repository import FixtureRepository
from backend.orchestrator import handle_message
app = FastAPI(title='Mudrik starter', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv('FRONTEND_ORIGIN','http://localhost:3000')], allow_methods=['GET','POST'],allow_headers=['*'])
repo = FixtureRepository()
def get_session(sid):
    try: return repo.get(sid)
    except KeyError: raise HTTPException(404,'Unknown session')
@app.get('/health')
def health(): return {'status':'ok','mode':'fixture'}
@app.post('/sessions',response_model=SessionOut,status_code=201)
def create_session():
    s=repo.create(); return SessionOut(id=s['id'],state=s['state'].value,spec=s['versions'][-1])
@app.get('/sessions/{sid}/spec',response_model=AppSpec)
def get_spec(sid:str): return get_session(sid)['versions'][-1]
@app.post('/sessions/{sid}/messages',response_model=MessageOut)
def message(sid:str,body:MessageIn):
    try: return handle_message(get_session(sid),body)
    except ValueError as e: raise HTTPException(409,str(e))
# TODO(M1 with M2): register remaining endpoints only after contract review.
