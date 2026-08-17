import json
import os
import re
from datetime import datetime, timedelta

import pytest

TEST_DATA_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.pytest_data'))
os.environ['SRE_DATA_ROOT'] = TEST_DATA_ROOT

from app import (
    APP_STATE_FILE,
    REGISTRATIONS_FILE,
    EMAIL_LOG_FILE,
    RESULTS_FOLDER,
    UPLOAD_FOLDER,
    app as flask_app,
    get_registrations,
    process_registration_notifications,
    reset_persistent_storage,
    save_manual_exam_link,
    save_registrations,
)


@pytest.fixture

def client():
    flask_app.config['TESTING'] = True
    flask_app.config['MAIL_SUPPRESS_SEND'] = True
    with flask_app.test_client() as client:
        yield client


def setup_module(module):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(RESULTS_FOLDER, exist_ok=True)
    for path in [EMAIL_LOG_FILE, REGISTRATIONS_FILE]:
        if os.path.exists(path):
            os.remove(path)
    reset_persistent_storage()
    with open(EMAIL_LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f)
    with open(REGISTRATIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f)


def teardown_module(module):
    for path in [EMAIL_LOG_FILE, REGISTRATIONS_FILE]:
        if os.path.exists(path):
            os.remove(path)
    for filename in os.listdir(RESULTS_FOLDER):
        if filename.endswith('.json'):
            os.remove(os.path.join(RESULTS_FOLDER, filename))


def _reset_files():
    reset_persistent_storage()


def test_register_schedule_and_take_exam_flow(client):
    _reset_files()
    client.post('/login', data={'username': 'admin', 'password': 'admin123'}, follow_redirects=True)

    scheduled_for = (datetime.utcnow() + timedelta(minutes=40)).strftime('%Y-%m-%dT%H:%M')
    response = client.post(
        '/register',
        data={
            'set_name': 'sre_technical',
            'candidate_name': 'Flow Tester',
            'candidate_email': 'flow.tester@example.com',
            'team_name': 'Platform',
            'employee_id': 'FT-001',
            'scheduled_for': scheduled_for,
            'duration_minutes': '60',
        },
        follow_redirects=True,
    )
    assert b'Registration saved' in response.data

    registrations = get_registrations()
    assert len(registrations) == 1
    reg = registrations[0]
    assert reg['candidate_email'] == 'flow.tester@example.com'
    assert reg['status'] == 'registered'

    with open(EMAIL_LOG_FILE, 'r', encoding='utf-8') as f:
        logs = json.load(f)
    assert any(log.get('candidate_email') == 'flow.tester@example.com' and not log.get('exam_link') for log in logs)

    reg['scheduled_for'] = (datetime.utcnow() + timedelta(minutes=29)).strftime('%Y-%m-%dT%H:%M:%SZ')
    save_registrations(registrations)
    process_registration_notifications()

    registrations = get_registrations()
    reg = registrations[0]
    assert reg['reminder_sent'] is True
    assert reg['status'] == 'reminder_sent'

    with open(EMAIL_LOG_FILE, 'r', encoding='utf-8') as f:
        logs = json.load(f)
    assert any(log.get('candidate_email') == 'flow.tester@example.com' and log.get('exam_link') for log in logs)

    reg['scheduled_for'] = (datetime.utcnow() + timedelta(minutes=4)).strftime('%Y-%m-%dT%H:%M:%SZ')
    save_registrations(registrations)
    process_registration_notifications()

    registrations = get_registrations()
    reg = registrations[0]
    assert reg['exam_link_sent'] is True

    exam_url = f"/exam/sre_technical?registration_id={reg['id']}"
    exam_response = client.get(exam_url)
    assert exam_response.status_code == 200
    assert b'Question 1 of 60' in exam_response.data
    assert b'Time remaining' in exam_response.data
    assert b'Suspicious activity' not in exam_response.data
    assert b'Previous' not in exam_response.data
    assert b'cannot return to a previous question' in exam_response.data

    html = exam_response.data.decode('utf-8')
    first_card = re.search(r'Question 1 of 60</h5>.*?<p class="card-text lead mb-4">(.*?)</p>', html, re.S)
    assert first_card is not None
    question_text = first_card.group(1).strip()
    qid = re.search(r'<input type="radio" id="q([^"]+)opt1" name="([^"]+)" value="([^"]+)" class="custom-control-input">', html)
    assert qid is not None
    candidate_qid = qid.group(2)

    with open(os.path.join(UPLOAD_FOLDER, 'sre_technical.json'), 'r', encoding='utf-8') as f:
        questions = json.load(f)
    source_question = next(item for item in questions if item['question'] == question_text)
    answer = source_question['answer']
    assert candidate_qid
    assert answer

    submit_response = client.post(
        '/submit/sre_technical',
        data={
            'exam_token': re.search(r'name="exam_token" value="([^"]+)"', html).group(1),
            'candidate_name': 'Flow Tester',
            'candidate_email': 'flow.tester@example.com',
            'team_name': 'Platform',
            'employee_id': 'FT-001',
            'cheat_count': '0',
            'responses_data': json.dumps({candidate_qid: answer}),
            'registration_id': reg['id'],
        },
        follow_redirects=True,
    )
    assert b'Exam Result' in submit_response.data
    assert b'Flow Tester' in submit_response.data
    assert b'flow.tester@example.com' in submit_response.data
    assert b'60' in submit_response.data

    results = [f for f in os.listdir(RESULTS_FOLDER) if f.endswith('.json')]
    assert results
    with open(os.path.join(RESULTS_FOLDER, results[0]), 'r', encoding='utf-8') as f:
        stored = json.load(f)
    assert stored['candidate_email'] == 'flow.tester@example.com'
    assert stored['registration_id'] == reg['id']
    assert stored['total'] == 60
    assert stored['score'] >= 1

    client.post('/login', data={'username': 'admin', 'password': 'admin123'}, follow_redirects=True)
    dashboard = client.get('/dashboard')
    assert b'Flow Tester' in dashboard.data
    assert b'completed' in dashboard.data.lower()
    dashboard_filtered = client.get('/dashboard?search=FT-001')
    assert b'Flow Tester' in dashboard_filtered.data
    registrations_page = client.get('/registrations')
    assert b'FT-001' in registrations_page.data
    assert b'1/' in registrations_page.data or b'1 /' in registrations_page.data
    registrations_filtered = client.get('/registrations?search=FT-001')
    assert b'Flow Tester' in registrations_filtered.data


def test_restart_state_and_manual_link_persist(client):
    _reset_files()
    client.post('/login', data={'username': 'admin', 'password': 'admin123'}, follow_redirects=True)

    reg = {
        'id': 'persist-001',
        'candidate_name': 'Persist Tester',
        'candidate_email': 'persist.tester@example.com',
        'team_name': 'Platform',
        'employee_id': 'PT-001',
        'set_name': 'sre_technical',
        'scheduled_for': (datetime.utcnow() + timedelta(minutes=15)).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'duration_minutes': 60,
        'status': 'registered',
        'attempt_count': 0,
        'created_at': datetime.utcnow().isoformat() + 'Z',
        'reminder_sent': False,
        'exam_link_sent': False,
        'last_notification': '',
        'exam_started_at': '',
        'last_completed_at': '',
        'last_score': '',
        'last_total': '',
        'last_percentage': '',
    }
    save_registrations([reg])
    link = save_manual_exam_link(registration=reg, set_name='sre_technical')
    assert '/exam/sre_technical?registration_id=persist-001' in link

    with flask_app.test_client() as restarted_client:
        restarted_client.post('/login', data={'username': 'admin', 'password': 'admin123'}, follow_redirects=True)
        dashboard = restarted_client.get('/dashboard')
    assert b'Persist Tester' in dashboard.data
    assert b'Manual Exam Links Generated' in dashboard.data
    assert b'Server restarts:' in dashboard.data

    with open(APP_STATE_FILE, 'r', encoding='utf-8') as f:
        state = json.load(f)
    assert state['boot_count'] >= 1


def test_generate_manual_link_for_existing_registration(client):
    _reset_files()
    client.post('/login', data={'username': 'admin', 'password': 'admin123'}, follow_redirects=True)

    reg = {
        'id': 'manual-001',
        'candidate_name': 'Manual Link User',
        'candidate_email': 'manual.link@example.com',
        'team_name': 'Operations',
        'employee_id': 'ML-001',
        'set_name': 'sre_technical',
        'scheduled_for': (datetime.utcnow() + timedelta(minutes=20)).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'duration_minutes': 60,
        'status': 'registered',
        'attempt_count': 0,
        'created_at': datetime.utcnow().isoformat() + 'Z',
        'reminder_sent': False,
        'exam_link_sent': False,
        'last_notification': '',
        'exam_started_at': '',
        'last_completed_at': '',
        'last_score': '',
        'last_total': '',
        'last_percentage': '',
    }
    save_registrations([reg])

    response = client.post('/generate_manual_link', data={'registration_id': 'manual-001'}, follow_redirects=True)
    assert b'Manual exam link generated for the registered candidate.' in response.data

    registrations = get_registrations()
    assert registrations[0]['manual_link_ready'] is True
    assert registrations[0]['manual_link_url'].startswith('http://localhost')
    assert '/exam/sre_technical?registration_id=manual-001' in registrations[0]['manual_link_url']

    dashboard = client.get('/dashboard')
    assert b'Manual Link User' in dashboard.data
    assert b'Manual Exam Links Generated' in dashboard.data

    with open(EMAIL_LOG_FILE, 'r', encoding='utf-8') as f:
        logs = json.load(f)
    assert any(log.get('candidate_email') == 'manual.link@example.com' and log.get('last_status') == 'manual-generated' for log in logs)


def test_registration_backup_restores_after_file_loss(client):
    _reset_files()
    reg = {
        'id': 'backup-001',
        'candidate_name': 'Backup User',
        'candidate_email': 'backup.user@example.com',
        'team_name': 'Infra',
        'employee_id': 'BKP-001',
        'set_name': 'sre_technical',
        'scheduled_for': datetime.utcnow().isoformat() + 'Z',
        'duration_minutes': 60,
        'status': 'registered',
        'attempt_count': 0,
        'created_at': datetime.utcnow().isoformat() + 'Z',
        'reminder_sent': False,
        'exam_link_sent': False,
        'last_notification': '',
        'exam_started_at': '',
        'last_completed_at': '',
        'last_score': '',
        'last_total': '',
        'last_percentage': '',
    }
    save_registrations([reg])

    assert os.path.exists(REGISTRATIONS_FILE)
    os.remove(REGISTRATIONS_FILE)

    restored = get_registrations()
    assert len(restored) == 1
    assert restored[0]['candidate_email'] == 'backup.user@example.com'
