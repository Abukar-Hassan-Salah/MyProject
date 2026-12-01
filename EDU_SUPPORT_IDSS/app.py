"""EDU-SUPPORT: local teaching MVP for human-reviewed student support.

All seeded data and trained model labels are synthetic. NEVER present outputs as
real-world validated student-risk probabilities or use this demo for discipline.
"""
import json
from contextlib import asynccontextmanager
import os
import re
import secrets
from collections import Counter
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy import select, func
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.exc import IntegrityError

from database import SessionLocal, User, Student, MetricSnapshot, RiskAssessment, Intervention, AuditEvent, now_utc
from model import analyze, FEATURES, MODEL_VERSION
from seed import init_demo, check_password

BASE = Path(__file__).parent


def secret_key():
    override = os.getenv('IDSS_SECRET_KEY')
    if override:
        return override
    path = BASE / '.local_session_secret'
    if path.exists():
        return path.read_text(encoding='utf-8').strip()
    token = secrets.token_urlsafe(48)
    path.write_text(token, encoding='utf-8')
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return token


@asynccontextmanager
async def lifespan(application: FastAPI):
    init_demo()
    yield


app = FastAPI(title='EDU-SUPPORT IDSS', docs_url=None, redoc_url=None, lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=secret_key(), session_cookie='edu_support_session',
                   same_site='lax', https_only=os.getenv('IDSS_COOKIE_SECURE') == '1', max_age=60*60*8)
app.mount('/static', StaticFiles(directory=BASE / 'static'), name='static')
templates = Jinja2Templates(directory=str(BASE / 'templates'))


@app.middleware('http')
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Content-Security-Policy'] = ("default-src 'self'; img-src 'self' data:; "
                                                   "script-src 'self'; style-src 'self'; object-src 'none'; "
                                                   "base-uri 'self'; form-action 'self'")
    return response


def csrf(request):
    if not request.session.get('csrf'):
        request.session['csrf'] = secrets.token_urlsafe(24)
    return request.session['csrf']


def require_csrf(request, token):
    if not token or not secrets.compare_digest(str(token), str(request.session.get('csrf', ''))):
        raise HTTPException(403, 'Security token mismatch. Refresh the form and try again.')


def current_user(request):
    user_id = request.session.get('uid')
    if not isinstance(user_id, int):
        return None
    with SessionLocal() as db:
        user = db.get(User, user_id)
        return {'id': user.id, 'name': user.full_name, 'role': user.role,
                'username': user.username} if user else None


def guard(request, role=None):
    user = current_user(request)
    if not user:
        return None
    if role and user['role'] != role:
        raise HTTPException(status_code=403, detail='This page requires an administrator role.')
    return user


def render(request, page, **values):
    return templates.TemplateResponse(request, page,
                                      {'user': current_user(request), 'csrf': csrf(request),
                                       'active': values.pop('active', ''), 'model_version': MODEL_VERSION,
                                       **values})


def save_audit(db, user_id, event, entity, entity_id, detail):
    db.add(AuditEvent(user_id=user_id, event_type=event, entity_type=entity,
                      entity_id=entity_id, detail=detail[:400]))


def latest_data(db):
    ids = select(RiskAssessment.student_id, func.max(RiskAssessment.id).label('max_id')).group_by(RiskAssessment.student_id).subquery()
    rows = db.execute(select(Student, RiskAssessment)
        .outerjoin(ids, Student.id == ids.c.student_id)
        .outerjoin(RiskAssessment, RiskAssessment.id == ids.c.max_id)
        .order_by(Student.student_code)).all()
    return rows


def record_assessment(db, student_id, values, user_id):
    metric = MetricSnapshot(student_id=student_id, recorded_by=user_id, **values)
    db.add(metric)
    db.flush()
    out = analyze(values)
    db.add(RiskAssessment(student_id=student_id, snapshot_id=metric.id,
                          probability=out['probability'], band=out['band'],
                          model_version=out['version'],
                          explanation_json=json.dumps({'factors':out['factors'], 'notice':out['notice']}),
                          recommendations_json=json.dumps(out['recommendations'])))
    save_audit(db, user_id, 'RISK_REFRESH', 'student', student_id,
               f"Illustrative risk refreshed; state={out['band']}; model={MODEL_VERSION}")
    return out


def parse_metrics(form):
    limits = {'attendance_pct': (0, 100, float), 'assessment_avg': (0, 100, float),
              'missing_assignments': (0, 8, int), 'lms_active_days_14': (0, 14, int),
              'course_progress_pct': (0, 100, float)}
    result = {}
    for field, (minimum, maximum, parser) in limits.items():
        value = str(form.get(field, '')).strip()
        if not value:
            result[field] = None
            continue
        try:
            if parser is int and not re.fullmatch(r'\d+', value):
                raise ValueError()
            result[field] = parser(value)
        except ValueError as exc:
            raise ValueError(f'{field.replace("_", " ")} must be a valid number.') from exc
        if not (minimum <= result[field] <= maximum):
            raise ValueError(f'{field.replace("_", " ")} must be between {minimum} and {maximum}.')
    return result


@app.get('/health')
def health():
    return {'status': 'ok', 'mode': 'fictional-demo', 'model': MODEL_VERSION}


@app.get('/')
def index(request: Request):
    return RedirectResponse('/dashboard' if current_user(request) else '/login', status_code=303)


@app.get('/login')
def login_form(request: Request):
    if current_user(request):
        return RedirectResponse('/dashboard', status_code=303)
    return render(request, 'login.html', active='login')


@app.post('/login')
async def login_submit(request: Request):
    form = await request.form()
    require_csrf(request, form.get('csrf'))
    username = str(form.get('username', '')).strip().lower()
    password = str(form.get('password', ''))
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.username == username))
        valid = user and check_password(password, user.password_hash)
        if not valid:
            return render(request, 'login.html', error='Username or password not recognised.', active='login')
        request.session.clear()
        request.session.update({'uid': user.id, 'csrf': secrets.token_urlsafe(24)})
        save_audit(db, user.id, 'LOGIN', 'user', user.id, 'Local demo login')
        db.commit()
    return RedirectResponse('/dashboard', status_code=303)


@app.post('/logout')
async def logout(request: Request):
    form = await request.form()
    require_csrf(request, form.get('csrf'))
    request.session.clear()
    return RedirectResponse('/login', status_code=303)


@app.get('/dashboard')
def dashboard(request: Request, q: str = '', band: str = ''):
    user = guard(request)
    if not user:
        return RedirectResponse('/login', status_code=303)
    with SessionLocal() as db:
        all_rows = latest_data(db)
        totals = Counter((r.band if r else 'Insufficient data') for s, r in all_rows)
        open_followups = db.scalar(select(func.count()).select_from(Intervention).where(Intervention.status == 'open')) or 0
        filtered = [(s, r) for s, r in all_rows
                    if (not q or q.lower() in (s.full_name+' '+s.student_code+' '+s.programme).lower())
                    and (not band or (r and r.band == band))]
        filtered.sort(key=lambda sr: (sr[1] is None or sr[1].probability is None,
                                     -(sr[1].probability or 0) if sr[1] else 0))
        return render(request, 'dashboard.html', active='dashboard', rows=filtered,
                      totals=totals, count=len(all_rows), q=q, band=band,
                      open_followups=open_followups,
                      programme_count=len({s.programme for s, r in all_rows}))


@app.get('/students/new')
def add_student_form(request: Request):
    if not guard(request):
        return RedirectResponse('/login', status_code=303)
    return render(request, 'student_form.html', active='students', values={}, mode='create')


@app.post('/students/new')
async def add_student(request: Request):
    user = guard(request)
    if not user:
        return RedirectResponse('/login', status_code=303)
    form = await request.form()
    require_csrf(request, form.get('csrf'))
    data = {k:str(form.get(k, '')).strip() for k in ('student_code', 'full_name', 'programme', 'cohort')}
    data['student_code'] = data['student_code'].upper()
    try:
        if not re.fullmatch('[A-Z0-9-]{4,30}', data['student_code']):
            raise ValueError('Student code must be 4–30 uppercase letters, numbers or hyphens.')
        if not all(2 <= len(data[k]) <= 120 for k in ('full_name', 'programme')):
            raise ValueError('Name and programme must each have 2–120 characters.')
        if not 2 <= len(data['cohort']) <= 30:
            raise ValueError('Cohort must have 2–30 characters.')
        metric_values = parse_metrics(form)
    except ValueError as exc:
        return render(request, 'student_form.html', values=dict(form), error=str(exc), mode='create', active='students')
    with SessionLocal() as db:
        student = Student(**data)
        db.add(student)
        try:
            db.flush()
            record_assessment(db, student.id, metric_values, user['id'])
            save_audit(db, user['id'], 'STUDENT_CREATE', 'student', student.id, 'New demo student record')
            db.commit()
        except IntegrityError:
            db.rollback()
            return render(request, 'student_form.html', values=dict(form),
                          error='That student code already exists.', mode='create', active='students')
        return RedirectResponse(f'/students/{student.id}', status_code=303)


@app.get('/students/{student_id}')
def student_detail(request: Request, student_id: int):
    if not guard(request):
        return RedirectResponse('/login', status_code=303)
    with SessionLocal() as db:
        student = db.get(Student, student_id)
        if not student:
            raise HTTPException(404, 'Student record not found')
        latest = db.scalar(select(RiskAssessment).where(RiskAssessment.student_id == student_id).order_by(RiskAssessment.id.desc()).limit(1))
        metric = db.get(MetricSnapshot, latest.snapshot_id) if latest else None
        actions = db.execute(select(Intervention, User.full_name).join(User, User.id == Intervention.advisor_id)
                             .where(Intervention.student_id == student_id)
                             .order_by(Intervention.created_at.desc())).all()
        explanation = json.loads(latest.explanation_json) if latest else {'factors': [], 'notice': 'No assessment'}
        recommendations = json.loads(latest.recommendations_json) if latest else []
        return render(request, 'student_detail.html', active='dashboard', student=student,
                      assessment=latest, metric=metric, explanation=explanation,
                      suggestions=recommendations, actions=actions, today=date.today().isoformat())


@app.get('/students/{student_id}/update')
def update_form(request: Request, student_id: int):
    if not guard(request):
        return RedirectResponse('/login', status_code=303)
    with SessionLocal() as db:
        student = db.get(Student, student_id)
        if not student:
            raise HTTPException(404, 'Student record not found')
        metric = db.scalar(select(MetricSnapshot).where(MetricSnapshot.student_id == student_id).order_by(MetricSnapshot.id.desc()).limit(1))
        values = {k: getattr(student, k) for k in ('student_code','full_name','programme','cohort')}
        values.update({k: getattr(metric, k) if metric else None for k in FEATURES})
        return render(request, 'student_form.html', values=values, mode='update',
                      student_id=student_id, active='dashboard')


@app.post('/students/{student_id}/update')
async def update_metrics(request: Request, student_id: int):
    user = guard(request)
    if not user:
        return RedirectResponse('/login', status_code=303)
    form = await request.form()
    require_csrf(request, form.get('csrf'))
    try:
        metrics = parse_metrics(form)
    except ValueError as exc:
        return render(request, 'student_form.html', values=dict(form), error=str(exc),
                      student_id=student_id, mode='update', active='dashboard')
    with SessionLocal() as db:
        if not db.get(Student, student_id):
            raise HTTPException(404, 'Student record not found')
        record_assessment(db, student_id, metrics, user['id'])
        db.commit()
    return RedirectResponse(f'/students/{student_id}', status_code=303)


ALLOWED_ACTIONS = [
    'Academic advising check-in', 'Subject tutoring referral', 'Assignment planning',
    'Learning platform access check', 'Study-skills support', 'Other supportive action'
]


@app.post('/students/{student_id}/interventions')
async def create_intervention(request: Request, student_id: int):
    user = guard(request)
    if not user:
        return RedirectResponse('/login', status_code=303)
    form = await request.form()
    require_csrf(request, form.get('csrf'))
    action = str(form.get('action_type',''))
    notes = str(form.get('notes','')).strip()
    due = str(form.get('follow_up_date','')).strip() or None
    if action not in ALLOWED_ACTIONS or len(notes) > 1200 or not notes:
        raise HTTPException(422, 'Select an approved action and provide a brief note (maximum 1200 characters).')
    if due:
        try:
            date.fromisoformat(due)
        except ValueError:
            raise HTTPException(422, 'Invalid follow-up date')
    with SessionLocal() as db:
        if not db.get(Student, student_id):
            raise HTTPException(404, 'Student record not found')
        record = Intervention(student_id=student_id, advisor_id=user['id'], action_type=action,
                              notes=notes, follow_up_date=due, status='open')
        db.add(record)
        db.flush()
        save_audit(db, user['id'], 'INTERVENTION_APPROVED', 'intervention', record.id,
                   'Human adviser approved a supportive intervention')
        db.commit()
    return RedirectResponse(f'/students/{student_id}#history', status_code=303)


@app.post('/interventions/{action_id}/complete')
async def complete_intervention(request: Request, action_id: int):
    user = guard(request)
    if not user:
        return RedirectResponse('/login', status_code=303)
    form = await request.form()
    require_csrf(request, form.get('csrf'))
    with SessionLocal() as db:
        record = db.get(Intervention, action_id)
        if not record:
            raise HTTPException(404, 'Intervention not found')
        if record.status != 'complete':
            record.status = 'complete'
            record.completed_at = now_utc()
            save_audit(db, user['id'], 'INTERVENTION_COMPLETE', 'intervention', record.id, 'Follow-up completed')
            db.commit()
        return RedirectResponse(f'/students/{record.student_id}#history', status_code=303)


class RiskPayload(BaseModel):
    attendance_pct: float | None = None
    assessment_avg: float | None = None
    missing_assignments: int | None = None
    lms_active_days_14: int | None = None
    course_progress_pct: float | None = None


@app.get('/sandbox')
def sandbox(request: Request):
    if not guard(request):
        return RedirectResponse('/login', status_code=303)
    return render(request, 'sandbox.html', active='sandbox')


@app.post('/api/analyze')
async def analyze_api(request: Request, payload: RiskPayload):
    if not guard(request):
        raise HTTPException(401, 'Please sign in')
    require_csrf(request, request.headers.get('X-CSRF-Token'))
    values = payload.model_dump()
    # Reuse form validation so numeric API and HTML follow same rules.
    try:
        parsed = parse_metrics({k: '' if v is None else str(v) for k,v in values.items()})
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    return analyze(parsed)


@app.get('/reports')
def reports(request: Request):
    if not guard(request, role='admin'):
        return RedirectResponse('/login', status_code=303)
    with SessionLocal() as db:
        rows = latest_data(db)
        by_programme = {}
        for s, assessment in rows:
            group = by_programme.setdefault(s.programme, {'total': 0, 'high': 0, 'moderate': 0})
            group['total'] += 1
            if assessment and assessment.band == 'High': group['high'] += 1
            if assessment and assessment.band == 'Moderate': group['moderate'] += 1
        # Do not show aggregate metrics for very small groups.
        by_programme = {name: counts for name, counts in by_programme.items() if counts['total'] >= 5}
        actions = Counter(record[0] for record in db.execute(select(Intervention.action_type)).all())
        audits = db.execute(select(AuditEvent, User.full_name).outerjoin(User, AuditEvent.user_id == User.id)
                            .order_by(AuditEvent.id.desc()).limit(15)).all()
        return render(request, 'reports.html', active='reports', by_programme=by_programme,
                      actions=actions, audits=audits)
