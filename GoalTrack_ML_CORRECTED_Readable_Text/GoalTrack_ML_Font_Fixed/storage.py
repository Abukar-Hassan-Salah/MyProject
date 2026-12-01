"""Local-only SQLite data layer. No personal names or contact details stored."""
import sqlite3
import json
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from research_core import ITEMS, CAT, INPUTS

ROOT=Path(__file__).resolve().parent
DB=ROOT/'data'/'research.db'
DB.parent.mkdir(parents=True,exist_ok=True)

def now():
    return datetime.now(timezone.utc).isoformat()

@contextmanager
def connection():
    c=sqlite3.connect(DB)
    c.row_factory=sqlite3.Row
    try:
        with c:
            yield c
    finally:
        c.close()

def init():
    with connection() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS participants (
          participant_id TEXT PRIMARY KEY,
          enrolled_at TEXT NOT NULL,
          main_goal TEXT NOT NULL,
          baseline_json TEXT NOT NULL,
          consent INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS actions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          participant_id TEXT NOT NULL REFERENCES participants(participant_id),
          due_date TEXT NOT NULL,
          planned_at TEXT NOT NULL,
          action_text TEXT NOT NULL,
          completed TEXT NOT NULL DEFAULT 'Pending',
          note TEXT DEFAULT '',
          updated_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_actions_participant ON actions(participant_id);
        ''')

def register(payload):
    pid='P'+uuid.uuid4().hex[:9].upper()
    baseline={k:payload[k] for k in INPUTS}
    with connection() as c:
        c.execute('INSERT INTO participants VALUES(?,?,?,?,?)',
                  (pid,date.today().isoformat(),payload['main_goal'].strip(),json.dumps(baseline),1))
    return {'participant_id':pid,'enrolled_at':date.today().isoformat(), 'goal':payload['main_goal'].strip()}

def participants():
    with connection() as c:
        r=c.execute('SELECT participant_id,enrolled_at,main_goal FROM participants ORDER BY enrolled_at DESC').fetchall()
    return [dict(x) for x in r]

def details(pid):
    with connection() as c:
        r=c.execute('SELECT * FROM participants WHERE participant_id=?',(pid,)).fetchone()
    return dict(r) if r else None

def add_action(pid, due_date, action_text):
    person=details(pid)
    if not person:raise ValueError('Unknown participant ID.')
    start=date.fromisoformat(person['enrolled_at'])
    due=date.fromisoformat(due_date)
    if not (date.today() < due <= start+timedelta(days=28)):
        raise ValueError('Actions must be planned before their due date, within 28 days of enrollment.')
    if not 4<=len(action_text.strip())<=180:
        raise ValueError('Write a specific goal action (4–180 characters).')
    with connection() as c:
        c.execute('INSERT INTO actions(participant_id,due_date,planned_at,action_text) VALUES(?,?,?,?)',
                  (pid,due.isoformat(),now(),action_text.strip()))
    return {'saved':True}

def actions(pid):
    with connection() as c:
        rs=c.execute('SELECT * FROM actions WHERE participant_id=? ORDER BY due_date,id',(pid,)).fetchall()
    return [dict(x) for x in rs]

def mark_action(action_id, status, note):
    if status not in ('Y','N'):raise ValueError('Completion must be Y or N.')
    if len(note)>350:raise ValueError('Note exceeds 350 characters.')
    with connection() as c:
        action=c.execute('SELECT * FROM actions WHERE id=?',(action_id,)).fetchone()
        if not action:raise ValueError('Action not found.')
        if date.fromisoformat(action['due_date'])>date.today():
            raise ValueError('Do not mark an action complete before its due date.')
        if action['completed'] != 'Pending':
            raise ValueError('This log is already final; the prototype prevents retrospective edits.')
        c.execute('UPDATE actions SET completed=?,note=?,updated_at=? WHERE id=?',
                  (status,note,now(),action_id))
    return {'updated':True}

def export_baselines():
    import pandas as pd
    records=[]
    with connection() as c:
        rows=c.execute('SELECT * FROM participants').fetchall()
    for r in rows:
        d=json.loads(r['baseline_json'])
        records.append({'participant_id':r['participant_id'], 'enrolled_at':r['enrolled_at'],**d})
    return pd.DataFrame(records,columns=['participant_id','enrolled_at']+INPUTS)

def export_logs():
    import pandas as pd
    with connection() as c:
        rows=c.execute('SELECT participant_id,due_date,planned_at,completed,action_text,note FROM actions ORDER BY participant_id,due_date').fetchall()
    cols=['participant_id','due_date','planned_at','completed','action_text','note']
    return pd.DataFrame([dict(r) for r in rows],columns=cols)
