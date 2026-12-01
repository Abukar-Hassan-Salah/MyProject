"""End-to-end route tests with a throwaway database of fictional records."""
import os
import re
import tempfile
from pathlib import Path

DB_DIR = Path(tempfile.mkdtemp(prefix='edu_support_test_'))
os.environ['DATABASE_URL'] = 'sqlite:///' + str(DB_DIR / 'test.sqlite3')
os.environ['IDSS_SECRET_KEY'] = 'unit-test-session-secret-2026'

from fastapi.testclient import TestClient  # noqa: E402
from app import app  # noqa: E402


def csrf_from(html):
    found = re.search(r'name="csrf" value="([^"]+)"', html)
    assert found, 'Missing csrf input'
    return found.group(1)


def login(client, username='advisor'):
    csrf = csrf_from(client.get('/login').text)
    response = client.post('/login', data={'csrf': csrf, 'username': username, 'password': 'DemoPass!2026'},
                           follow_redirects=False)
    assert response.status_code == 303
    return csrf_from(client.get('/dashboard').text) if 'name="csrf"' in client.get('/dashboard').text else None


def test_protected_routes_and_authentication():
    with TestClient(app) as c:
        r = c.get('/dashboard', follow_redirects=False)
        assert r.status_code == 303 and r.headers['location'] == '/login'
        bad = c.post('/login', data={'username': 'advisor', 'password': 'wrong', 'csrf': 'wrong'})
        assert bad.status_code == 403
        login(c)
        assert 'Student overview' in c.get('/dashboard').text
        assert c.get('/reports').status_code == 403


def test_student_details_and_model():
    with TestClient(app) as c:
        login(c)
        page = c.get('/students/1')
        assert page.status_code == 200
        assert 'Advisor-approved intervention' in page.text
        token = re.search(r'<meta name="csrf-token" content="([^"]+)', page.text).group(1)
        payload = dict(attendance_pct=45, assessment_avg=40, missing_assignments=5,
                       lms_active_days_14=1, course_progress_pct=40)
        result = c.post('/api/analyze', json=payload, headers={'X-CSRF-Token': token})
        assert result.status_code == 200
        data = result.json()
        assert data['band'] == 'High'
        assert data['probability'] is not None
        assert data['factors'] and data['recommendations']
        incomplete = c.post('/api/analyze', json={**payload, 'attendance_pct': None},
                            headers={'X-CSRF-Token': token})
        assert incomplete.status_code == 200
        assert incomplete.json()['band'] == 'Insufficient data'
        assert incomplete.json()['probability'] is None
        assert c.post('/api/analyze', json=payload).status_code == 403
        assert c.post('/api/analyze', json={**payload, 'attendance_pct': 101}, headers={'X-CSRF-Token': token}).status_code == 422


def test_new_student_and_human_approved_action():
    with TestClient(app) as c:
        login(c)
        new_page = c.get('/students/new')
        token = csrf_from(new_page.text)
        response = c.post('/students/new', data={
            'csrf': token, 'student_code': 'DEMO-TEST99', 'full_name': 'Sample Learner',
            'programme': 'Education', 'cohort': '2026',
            'attendance_pct': '55', 'assessment_avg': '54', 'missing_assignments': '3',
            'lms_active_days_14': '2', 'course_progress_pct': '50'
        }, follow_redirects=False)
        assert response.status_code == 303, response.text[:500]
        uri = response.headers['location']
        assert uri.startswith('/students/')
        details = c.get(uri)
        assert 'Sample Learner' in details.text
        token = csrf_from(details.text)
        created = c.post(uri+'/interventions', data={
            'csrf': token, 'action_type': 'Academic advising check-in',
            'notes': '<script>alert(1)</script> Conversation and supportive referral.',
            'follow_up_date': '2026-12-10'
        }, follow_redirects=False)
        assert created.status_code == 303
        updated = c.get(uri)
        assert '&lt;script&gt;' in updated.text  # HTML escaping
        assert '<script>alert(1)</script>' not in updated.text
        assert 'Academic advising check-in' in updated.text
        from database import SessionLocal, Intervention
        from sqlalchemy import select
        with SessionLocal() as db:
            latest = db.scalar(select(Intervention).order_by(Intervention.id.desc()).limit(1))
            assert latest and latest.status == 'open'
            mark = c.post('/interventions/'+str(latest.id)+'/complete', data={'csrf': token}, follow_redirects=False)
            assert mark.status_code == 303
        with SessionLocal() as db:
            assert db.get(Intervention, latest.id).status == 'complete'


def test_admin_reports_and_logout():
    with TestClient(app) as c:
        login(c, username='admin')
        r = c.get('/reports')
        assert r.status_code == 200
        assert 'Programme-level overview' in r.text
        token = csrf_from(r.text)
        logout = c.post('/logout', data={'csrf': token}, follow_redirects=False)
        assert logout.status_code == 303
        assert c.get('/reports', follow_redirects=False).status_code == 303
