import os
import json
import sys
import pytest
from datetime import datetime, timedelta

TEST_DATA_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.pytest_data'))
os.environ['SRE_DATA_ROOT'] = TEST_DATA_ROOT

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from app import app as flask_app, get_registrations, get_all_results, reset_persistent_storage, UPLOAD_FOLDER, RESULTS_FOLDER, EMAIL_LOG_FILE


def setup_module(module):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(RESULTS_FOLDER, exist_ok=True)
    reset_persistent_storage()
    if not os.path.exists(EMAIL_LOG_FILE):
        with open(EMAIL_LOG_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f)


@pytest.fixture
def client():
    flask_app.config['TESTING'] = True
    flask_app.config['MAIL_SUPPRESS_SEND'] = True
    with flask_app.test_client() as client:
        yield client


def test_production_support_question_set_validity():
    set_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'question_sets', 'production_support.json'))
    assert os.path.exists(set_path), "production_support.json must exist"
    
    with open(set_path, 'r', encoding='utf-8') as f:
        questions = json.load(f)
        
    assert len(questions) >= 50, f"Expected at least 50 questions, found {len(questions)}"
    
    types = {q.get('type') for q in questions}
    expected_types = {'mcq', 'scenario', 'coding', 'splunk', 'genai_prompt'}
    assert expected_types.issubset(types), f"Missing question types in pool. Found: {types}"


def test_registration_immediate_exam_link_generation(client):
    reset_persistent_storage()
    scheduled_for = (datetime.utcnow() + timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M')
    
    response = client.post(
        '/register',
        data={
            'force_rebook': '1',
            'set_name': 'production_support',
            'experience_level': 'senior',
            'candidate_name': 'Corporate Production Engineer',
            'candidate_email': 'prodsup.engineer@corporate.com',
            'team_name': 'L3-Support-Ops',
            'employee_id': 'EMP-8840',
            'scheduled_for': scheduled_for,
            'duration_minutes': '60',
        },
        follow_redirects=True
    )
    
    assert response.status_code == 200
    assert b'Registration Complete' in response.data or b'Registration saved' in response.data
    assert b'Exam' in response.data
    
    registrations = get_registrations()
    reg = next(r for r in registrations if r['candidate_email'] == 'prodsup.engineer@corporate.com')
    assert reg['set_name'] == 'production_support'
    assert reg.get('manual_link_ready') is True
    assert '/exam/production_support?registration_id=' in reg.get('manual_link_url', '')


def test_full_production_support_exam_flow(client):
    reset_persistent_storage()
    scheduled_for = (datetime.utcnow() + timedelta(minutes=15)).strftime('%Y-%m-%dT%H:%M')
    
    # 1. Candidate Registration
    reg_response = client.post(
        '/register',
        data={
            'force_rebook': '1',
            'set_name': 'production_support',
            'candidate_name': 'Alex Prodsup',
            'candidate_email': 'alex.prodsup@enterprise.com',
            'team_name': 'Reliability-Support',
            'employee_id': 'EMP-9921',
            'scheduled_for': scheduled_for,
            'duration_minutes': '60',
        },
        follow_redirects=True
    )
    assert reg_response.status_code == 200
    
    registrations = get_registrations()
    reg = next(r for r in registrations if r['candidate_email'] == 'alex.prodsup@enterprise.com')
    registration_id = reg['id']
    
    # 2. Access Exam via Immediate Link
    exam_url = f"/exam/production_support?registration_id={registration_id}"
    exam_page = client.get(exam_url)
    assert exam_page.status_code == 200
    assert b'Production Support' in exam_page.data
    assert b'Question 1 of' in exam_page.data
    assert b'cannot return to a previous question' in exam_page.data
    assert b'exam_token' in exam_page.data
    
    # Extract exam token from form HTML
    html_content = exam_page.data.decode('utf-8')
    token_marker = 'name="exam_token" value="'
    start_idx = html_content.find(token_marker) + len(token_marker)
    end_idx = html_content.find('"', start_idx)
    exam_token = html_content[start_idx:end_idx]
    assert len(exam_token) > 5
    
    from app import get_exam_payload
    payload = get_exam_payload(exam_token)
    assert payload is not None
    questions_in_session = payload.get("questions", [])
    
    answer_map = {}
    for q in questions_in_session:
        q_id = str(q.get('id'))
        if q.get('options'):
            answer_map[q_id] = q.get('answer', q['options'][0])
        elif q.get('expected_keywords'):
            answer_map[q_id] = " ".join(q.get('expected_keywords', []))
        else:
            answer_map[q_id] = "production support response"
    
    submit_response = client.post(
        '/submit/production_support',
        data={
            'exam_token': exam_token,
            'responses_data': json.dumps(answer_map),
            'candidate_name': 'Alex Prodsup',
            'candidate_email': 'alex.prodsup@enterprise.com',
            'team_name': 'Reliability-Support',
            'employee_id': 'EMP-9921',
            'cheat_count': '1'
        },
        follow_redirects=True
    )
    
    assert submit_response.status_code == 200
    assert b'Exam Result' in submit_response.data
    
    # 4. Check Persistent Storage Results
    results = get_all_results()
    assert len(results) >= 1
    latest_result = results[0]
    assert latest_result['candidate_email'] == 'alex.prodsup@enterprise.com'
    assert latest_result['set_name'] == 'production_support'
    assert latest_result['cheat_count'] == 1
    assert latest_result['score'] > 0
