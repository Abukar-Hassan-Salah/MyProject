"""Creates fictional sample records. No real students or real university data."""
import hashlib
import hmac
import os
import random
from sqlalchemy import select
from database import Base, engine, SessionLocal, User, Student, MetricSnapshot, RiskAssessment, AuditEvent
from model import analyze
import json


def hash_password(password):
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 250_000)
    return f'{salt.hex()}${dk.hex()}'


def check_password(password, encoded):
    try:
        salt_hex, dk_hex = encoded.split('$', 1)
        candidate = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt_hex), 250_000)
        return hmac.compare_digest(candidate, bytes.fromhex(dk_hex))
    except (ValueError, TypeError):
        return False


def init_demo():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)) is None:
            password = os.getenv('IDSS_DEMO_PASSWORD', 'DemoPass!2026')
            db.add_all([
                User(username='advisor', full_name='Demo Academic Advisor', role='advisor', password_hash=hash_password(password)),
                User(username='admin', full_name='Demo Academic Administrator', role='admin', password_hash=hash_password(password)),
            ])
            db.commit()
        if db.scalar(select(Student.id).limit(1)) is not None:
            return
        random_gen = random.Random(2026)
        first = ['Amina', 'Ahmed', 'Fatima', 'Hassan', 'Maryan', 'Yusuf', 'Hodan', 'Ali', 'Sahra', 'Mohamed', 'Halima', 'Abdirahman', 'Nimco', 'Ibrahim', 'Khadija', 'Fadumo']
        last = ['Hassan', 'Ali', 'Omar', 'Mohamed', 'Abdi', 'Ahmed', 'Nur', 'Osman', 'Farah', 'Abdullahi']
        programmes = ['Computer Science', 'Business Administration', 'Education', 'Accounting', 'Data Science']
        for ix in range(84):
            student = Student(student_code=f'DEMO-{ix+1:04d}', full_name=f'{first[ix%len(first)]} {last[(ix*3)%len(last)]}',
                              programme=programmes[ix%len(programmes)], cohort=f'202{4+(ix%3)}')
            db.add(student)
            db.flush()
            band = ix % 7
            base = 45 if band in (0, 1) else (70 if band in (2, 3) else 88)
            snapshot_data = {
                'attendance_pct': round(max(25, min(100, base + random_gen.randint(-15, 13))), 1),
                'assessment_avg': round(max(15, min(100, base + random_gen.randint(-22, 18))), 1),
                'missing_assignments': max(0, min(8, int((100-base)/16 + random_gen.randint(-1, 2)))),
                'lms_active_days_14': max(0, min(14, int(base/8 + random_gen.randint(-5, 3)))),
                'course_progress_pct': round(max(10, min(100, base + random_gen.randint(-22, 15))), 1),
            }
            if ix in (5, 30, 57):
                snapshot_data['lms_active_days_14'] = None  # Data sufficiency example
            snap = MetricSnapshot(student_id=student.id, **snapshot_data)
            db.add(snap)
            db.flush()
            result = analyze(snapshot_data)
            db.add(RiskAssessment(student_id=student.id, snapshot_id=snap.id,
                                  model_version=result['version'], probability=result['probability'],
                                  band=result['band'], explanation_json=json.dumps({'factors':result['factors'], 'notice':result['notice']}),
                                  recommendations_json=json.dumps(result['recommendations'])))
        db.add(AuditEvent(event_type='DEMO_SEED', entity_type='system', detail='Generated fictional student records for local demonstration.'))
        db.commit()
