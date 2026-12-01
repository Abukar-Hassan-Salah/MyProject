"""Local browser-based Chapter 3 research interface (run on 127.0.0.1 only)."""
from pathlib import Path
import json
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from research_core import (
  ITEMS, AGE_GROUPS, OCCUPATIONS, GOALS, INPUTS,
  validate_survey, eligibility_table, compare_models, read_csv
)
from storage import init, register, participants, details, actions, add_action, mark_action,export_baselines,export_logs

BASE=Path(__file__).resolve().parent
init()
app=FastAPI(title='Mogadishu Goal Consistency – Research Interface', version='1.0')
app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')

class ParticipantPayload(BaseModel):
    consent: bool
    data: dict
class ActionPayload(BaseModel):
    participant_id: str
    due_date: str
    action_text: str
class MarkPayload(BaseModel):
    status: str
    note: str = ''
class ComparePayload(BaseModel):
    source: str = 'demo'
    cutoff: float = 0.80
    combined_csv: str = ''
    baseline_csv: str = ''
    tracking_csv: str = ''

@app.get('/', response_class=HTMLResponse)
def home():
    return (BASE/'static'/'index.html').read_text(encoding='utf-8')

@app.get('/api/info')
def info():
    return {'items': ITEMS,'age_groups':AGE_GROUPS,'occupations':OCCUPATIONS,'goals':GOALS,'n_participants':len(participants()),
            'study':'Predicting Goal Achievement Consistency from Productivity Habits among Adults Using Machine Learning in Mogadishu, Somalia.'}

@app.get('/api/participants')
def list_people():return participants()

@app.post('/api/participants')
def create_person(body: ParticipantPayload):
    try:
        if not body.consent: raise ValueError('Voluntary informed consent is required.')
        validate_survey(body.data)
        return register(body.data)
    except Exception as exc: raise HTTPException(400,str(exc))

@app.get('/api/actions/{participant_id}')
def get_actions(participant_id:str):
    person=details(participant_id)
    if not person:raise HTTPException(404,'Participant not found')
    return {'participant':{'participant_id':person['participant_id'],'enrolled_at':person['enrolled_at'],'goal':person['main_goal']},'actions':actions(participant_id)}

@app.post('/api/actions')
def create_action(body:ActionPayload):
    try:return add_action(body.participant_id,body.due_date,body.action_text)
    except Exception as exc:raise HTTPException(400,str(exc))

@app.put('/api/actions/{action_id}')
def complete_action(action_id:int, body:MarkPayload):
    try:return mark_action(action_id,body.status,body.note)
    except Exception as exc:raise HTTPException(400,str(exc))

@app.get('/api/export/{kind}')
def export_csv(kind:str):
    if kind not in ('questionnaires','tracking'):raise HTTPException(404,'Invalid download')
    frame=export_baselines() if kind=='questionnaires' else export_logs()
    return Response(frame.to_csv(index=False), media_type='text/csv', headers={'Content-Disposition':f'attachment; filename="research_{kind}.csv"'})

@app.get('/api/demo/{filename}')
def demo_file(filename:str):
    if filename not in ('DEMO_questionnaires.csv','DEMO_tracking.csv','DEMO_combined_training_data.csv'):
        raise HTTPException(404,'Not found')
    return FileResponse(BASE/'examples'/filename, media_type='text/csv',filename=filename)

@app.post('/api/compare')
def compare(payload:ComparePayload):
    try:
        src=payload.source
        if src=='demo':
            dataset=pd.read_csv(BASE/'examples'/'DEMO_combined_training_data.csv')
            stats={'questionnaires':len(dataset),'eligible':len(dataset)}
        elif src=='local':
            dataset,stats=eligibility_table(export_baselines(),export_logs())
        elif src=='combined':
            if len(payload.combined_csv)>8_000_000:raise ValueError('CSV too large.')
            dataset=read_csv(payload.combined_csv)
            stats={'questionnaires':len(dataset),'eligible':'unverified'}
        elif src=='paired':
            if len(payload.baseline_csv)>8_000_000 or len(payload.tracking_csv)>8_000_000:raise ValueError('CSV too large.')
            dataset,stats=eligibility_table(read_csv(payload.baseline_csv),read_csv(payload.tracking_csv))
        else:raise ValueError('Choose a valid data source.')
        result=compare_models(dataset,payload.cutoff)
        result['source']=src;result['eligibility']=stats
        result['is_demonstration'] = (src=='demo')
        result['data_provenance_note'] = ('SYNTHETIC EXAMPLE ONLY: these values and scores are not research results.'
           if src=='demo' else 'Requires consent, independent target assessment and data quality review before research reporting.')
        return result
    except Exception as e:
        raise HTTPException(400,str(e))
