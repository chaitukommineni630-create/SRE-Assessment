import os
import json
import tempfile
import sys
from datetime import datetime
from unittest.mock import patch
from flask import Flask
import pytest

TEST_DATA_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.pytest_data'))
os.environ['SRE_DATA_ROOT'] = TEST_DATA_ROOT

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app as flask_app, UPLOAD_FOLDER, RESULTS_FOLDER, EMAIL_LOG_FILE, reset_persistent_storage


def setup_module(module):
    # Ensure test folders exist and email log file is initialized
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(RESULTS_FOLDER, exist_ok=True)
    reset_persistent_storage()
    if not os.path.exists(EMAIL_LOG_FILE):
        with open(EMAIL_LOG_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f)


def teardown_module(module):
    # Clean up test results and logs after tests
    if os.path.exists(EMAIL_LOG_FILE):
        os.remove(EMAIL_LOG_FILE)
    for filename in os.listdir(RESULTS_FOLDER):
        if filename.endswith('.json'):
            os.remove(os.path.join(RESULTS_FOLDER, filename))


@pytest.fixture
def client():
    flask_app.config['TESTING'] = True
    flask_app.config['MAIL_SUPPRESS_SEND'] = True
    with flask_app.test_client() as client:
        yield client


def test_admin_login_and_dashboard_access(client):
    response = client.post('/login', data={'username': os.environ.get('ADMIN_USER', 'admin'), 'password': os.environ.get('ADMIN_PASS', 'admin123')}, follow_redirects=True)
    assert b'Admin login successful' in response.data
    assert b'Admin Dashboard' in response.data


def test_send_links_and_pending_page(client):
    client.post('/login', data={'username': os.environ.get('ADMIN_USER', 'admin'), 'password': os.environ.get('ADMIN_PASS', 'admin123')}, follow_redirects=True)

    test_questions = [
        {
            'id': 1,
            'question': 'What is uptime?',
            'options': ['Time running', 'Downtime', 'Latency'],
            'answer': 'Time running',
        }
    ]
    set_name = 'test_set'
    file_path = os.path.join(UPLOAD_FOLDER, f'{set_name}.json')
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(test_questions, f)

    response = client.post('/send_links', data={
        'set_name': set_name,
        'contacts': 'QA Tester, Engineering, E001, qa@test.com',
        'note': 'Complete by EOD',
    }, follow_redirects=True)
    assert b'Sent 0 exam link emails. 1 debug-saved emails.' in response.data

    response = client.get('/pending')
    assert b'qa@test.com' in response.data
    assert b'E001' in response.data
    assert b'Engineering' in response.data

    with open(EMAIL_LOG_FILE, 'r', encoding='utf-8') as f:
        logs = json.load(f)
    assert any(log.get('candidate_email') == 'qa@test.com' and log.get('exam_link') for log in logs)


def test_notification_logs_available(client):
    client.post('/login', data={'username': os.environ.get('ADMIN_USER', 'admin'), 'password': os.environ.get('ADMIN_PASS', 'admin123')}, follow_redirects=True)
    response = client.get('/notification_logs')
    assert response.status_code == 200
    assert b'Notification Logs' in response.data


def test_exam_submission_and_result_storage(client):
    reset_persistent_storage()

    response = client.get('/exam/test_set')
    assert response.status_code == 200
    assert b'Question 1 of 60' in response.data

    csrf_data = response.data.decode('utf-8')
    token_start = csrf_data.find('name="exam_token" value="')
    assert token_start != -1
    token_value = csrf_data[token_start:].split('value="')[1].split('"')[0]

    response = client.post('/submit/test_set', data={
        'exam_token': token_value,
        'candidate_name': 'QA Tester',
        'candidate_email': 'qa@test.com',
        'team_name': 'Engineering',
        'employee_id': 'E001',
        'cheat_count': '0',
        'responses_data': json.dumps({'1': 'Time running'}),
    }, follow_redirects=True)
    assert b'Exam Result' in response.data
    assert b'QA Tester' in response.data
    assert b'qa@test.com' in response.data
    assert b'Engineering' in response.data
    assert b'E001' in response.data

    results = [f for f in os.listdir(RESULTS_FOLDER) if f.endswith('.json')]
    assert len(results) >= 1
    with open(os.path.join(RESULTS_FOLDER, results[0]), 'r', encoding='utf-8') as f:
        stored = json.load(f)
    assert stored['candidate_email'] == 'qa@test.com'
    assert stored['team_name'] == 'Engineering'
    assert stored['employee_id'] == 'E001'


def test_results_page_contains_candidate_data(client):
    client.post('/login', data={'username': os.environ.get('ADMIN_USER', 'admin'), 'password': os.environ.get('ADMIN_PASS', 'admin123')}, follow_redirects=True)
    response = client.get('/results')
    assert b'QA Tester' in response.data
    assert b'qa@test.com' in response.data
    assert b'Engineering' in response.data
    assert b'E001' in response.data
