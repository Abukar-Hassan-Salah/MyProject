"""Local-only, fictional support-case tracking. Never store identifiable student data."""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import uuid
import pandas as pd

ACTION_TYPES = ('Voluntary tutor check-in', 'Learning resources offer',
                'Study planning session', 'Routine monitoring')
STATUSES = ('New', 'Contact offered', 'Student accepted', 'Closed')


def create_db(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS support_cases (
            case_id TEXT PRIMARY KEY,
            created_utc TEXT NOT NULL,
            module TEXT NOT NULL,
            risk_band TEXT NOT NULL,
            demo_probability REAL NOT NULL,
            action TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'New',
            CHECK (demo_probability >= 0 AND demo_probability <= 1)
        )''')


def add_case(path: Path, module: str, risk_band: str, probability: float, action: str) -> str:
    if action not in ACTION_TYPES:
        raise ValueError('Unexpected support action.')
    if risk_band not in ('Routine', 'Review', 'Priority'):
        raise ValueError('Unexpected risk band.')
    if not 0 <= probability <= 1:
        raise ValueError('Probability must be between zero and one.')
    create_db(path)
    case_id = uuid.uuid4().hex[:12]
    with sqlite3.connect(path) as conn:
        conn.execute('''INSERT INTO support_cases
            (case_id, created_utc, module, risk_band, demo_probability, action, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (case_id, datetime.now(timezone.utc).isoformat(), module,
             risk_band, float(probability), action, 'New'))
    return case_id


def list_cases(path: Path) -> pd.DataFrame:
    create_db(path)
    with sqlite3.connect(path) as conn:
        return pd.read_sql_query('''SELECT case_id, created_utc, module, risk_band,
             demo_probability, action, status FROM support_cases
             ORDER BY created_utc DESC''', conn)


def update_status(path: Path, case_id: str, status: str) -> bool:
    if status not in STATUSES:
        raise ValueError('Unexpected status.')
    create_db(path)
    with sqlite3.connect(path) as conn:
        cursor = conn.execute('UPDATE support_cases SET status = ? WHERE case_id = ?',
                              (status, case_id))
        return cursor.rowcount > 0
