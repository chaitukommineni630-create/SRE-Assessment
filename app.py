import copy
import io
import json
import os
import random
import re
import secrets
import threading
import time
from datetime import datetime, timedelta
from functools import wraps
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from flask_mail import Mail, Message
from fpdf import FPDF
from openpyxl import Workbook
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(24))

ADMIN_USER = os.environ.get('ADMIN_USER', 'admin')
ADMIN_PASS = os.environ.get('ADMIN_PASS', 'admin123')

UPLOAD_FOLDER = os.path.join(app.root_path, 'question_sets')
RESULTS_FOLDER = os.path.join(app.root_path, 'results')
EMAIL_LOG_FILE = os.path.join(app.root_path, 'email_log.json')
ALLOWED_EXTENSIONS = {'json'}

app.config.update(
    MAIL_SERVER=os.environ.get('MAIL_SERVER', 'smtp.example.com'),
    MAIL_PORT=int(os.environ.get('MAIL_PORT', '587')),
    MAIL_USE_TLS=os.environ.get('MAIL_USE_TLS', 'True').lower() in ('true', '1', 'yes'),
    MAIL_USE_SSL=os.environ.get('MAIL_USE_SSL', 'False').lower() in ('true', '1', 'yes'),
    MAIL_USERNAME=os.environ.get('MAIL_USERNAME', ''),
    MAIL_PASSWORD=os.environ.get('MAIL_PASSWORD', ''),
    MAIL_DEFAULT_SENDER=os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@example.com'),
    MAIL_SUPPRESS_SEND=os.environ.get('MAIL_SUPPRESS_SEND', 'False').lower() in ('true', '1', 'yes'),
)
mail = Mail(app)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)
if not os.path.exists(EMAIL_LOG_FILE):
    with open(EMAIL_LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def load_json_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_json_file(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def get_question_sets():
    return sorted(
        [
            os.path.splitext(f)[0]
            for f in os.listdir(UPLOAD_FOLDER)
            if allowed_file(f)
        ]
    )


def read_question_set(set_name):
    file_path = os.path.join(UPLOAD_FOLDER, f'{set_name}.json')
    if not os.path.exists(file_path):
        return None
    return load_json_file(file_path)


def get_all_results():
    results = []
    for filename in os.listdir(RESULTS_FOLDER):
        if filename.endswith('.json'):
            try:
                results.append(load_json_file(os.path.join(RESULTS_FOLDER, filename)))
            except Exception:
                continue
    return sorted(results, key=lambda item: item.get('timestamp', ''), reverse=True)


def get_email_logs():
    return load_json_file(EMAIL_LOG_FILE)


def save_email_logs(logs):
    save_json_file(EMAIL_LOG_FILE, logs)


def sanitize_filename(value):
    return re.sub(r'[^A-Za-z0-9_.-]', '_', value)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('login'))
        return view(*args, **kwargs)

    return wrapped_view


def build_exam_url(set_name):
    return url_for('exam', set_name=set_name, _external=True)


def attempt_exists(email):
    if not email:
        return False
    return any(result.get('candidate_email', '').lower() == email.lower() for result in get_all_results())


def get_pending_email_logs():
    logs = get_email_logs()
    pending = []
    for entry in logs:
        if not attempt_exists(entry.get('candidate_email', '')):
            entry['attempted'] = False
            pending.append(entry)
    return pending


def get_admin_email():
    return os.environ.get('ADMIN_EMAIL') or app.config.get('MAIL_DEFAULT_SENDER')


def has_smtp_config():
    return bool(app.config['MAIL_USERNAME'] and app.config['MAIL_PASSWORD'] and not app.config.get('MAIL_SUPPRESS_SEND', False))


def save_debug_email(candidate_email, set_name, subject, body, note, team_name='', employee_id='', status='suppressed'):
    debug_email_dir = os.path.join(app.root_path, 'email_debug')
    os.makedirs(debug_email_dir, exist_ok=True)
    debug_path = os.path.join(debug_email_dir, f'{sanitize_filename(candidate_email)}_{set_name}_{int(datetime.utcnow().timestamp())}.json')
    save_json_file(
        debug_path,
        {
            'recipient': candidate_email,
            'team_name': team_name,
            'employee_id': employee_id,
            'set_name': set_name,
            'subject': subject,
            'body': body,
            'note': note,
            'created_at': datetime.utcnow().isoformat() + 'Z',
            'smtp_status': status,
        },
    )


def send_message_with_retries(message, max_retries=2, delay_seconds=2):
    last_error = None
    for attempt in range(1, max_retries + 2):
        try:
            mail.send(message)
            return True, attempt, None
        except Exception as exc:
            last_error = str(exc)
            if attempt <= max_retries:
                time.sleep(delay_seconds)
            else:
                break
    return False, max_retries + 1, last_error


def generate_result_pdf(result):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font('Arial', 'B', 16)
    pdf.cell(0, 10, 'SRE Assessment Result', ln=True, align='C')
    pdf.ln(8)
    pdf.set_font('Arial', '', 12)
    data_rows = [
        ('Candidate Name:', result.get('candidate_name', '')),
        ('Candidate Email:', result.get('candidate_email', '')),
        ('Team Name:', result.get('team_name', '')),
        ('Employee ID:', result.get('employee_id', '')),
        ('Assessment:', result.get('set_name', '')),
        ('Score:', f"{result.get('score', 0)} / {result.get('total', 0)}"),
        ('Percentage:', f"{result.get('percentage', 0)}%"),
        ('Level:', result.get('level', '')),
        ('Cheat Events:', str(result.get('cheat_count', 0))),
        ('Completed At:', result.get('timestamp', '')),
    ]
    for label, value in data_rows:
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(45, 10, label)
        pdf.set_font('Arial', '', 12)
        pdf.multi_cell(0, 10, value)
    return pdf.output(dest='S').encode('latin-1')


def create_result_excel_bytes(results):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Assessment Results'
    headers = [
        'Timestamp',
        'Candidate Name',
        'Candidate Email',
        'Team Name',
        'Employee ID',
        'Assessment',
        'Score',
        'Total',
        'Percentage',
        'Level',
        'Cheat Events',
    ]
    sheet.append(headers)
    for result in results:
        sheet.append(
            [
                result.get('timestamp', ''),
                result.get('candidate_name', ''),
                result.get('candidate_email', ''),
                result.get('team_name', ''),
                result.get('employee_id', ''),
                result.get('set_name', ''),
                result.get('score', 0),
                result.get('total', 0),
                result.get('percentage', 0),
                result.get('level', ''),
                result.get('cheat_count', 0),
            ]
        )
    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)
    return output.read()


def record_email_log(candidate_email, candidate_name, set_name, team_name='', employee_id='', message='', exam_link='', last_status='', delivery_attempts=0, reminder_sent=False):
    logs = get_email_logs()
    existing = next(
        (entry for entry in logs if entry['candidate_email'].lower() == candidate_email.lower() and entry['set_name'] == set_name),
        None,
    )
    now = datetime.utcnow().isoformat() + 'Z'
    if existing:
        existing['last_sent_at'] = now
        existing['message'] = message
        existing['candidate_name'] = candidate_name
        existing['team_name'] = team_name
        existing['employee_id'] = employee_id
        existing['exam_link'] = exam_link or existing.get('exam_link', '')
        existing['last_status'] = last_status
        existing['delivery_attempts'] = delivery_attempts
        if reminder_sent:
            existing['reminder_sent'] = True
    else:
        logs.append(
            {
                'candidate_email': candidate_email,
                'candidate_name': candidate_name,
                'team_name': team_name,
                'employee_id': employee_id,
                'set_name': set_name,
                'message': message,
                'sent_at': now,
                'last_sent_at': now,
                'exam_link': exam_link,
                'last_status': last_status,
                'delivery_attempts': delivery_attempts,
                'reminder_sent': reminder_sent,
            }
        )
    save_email_logs(logs)


def build_admin_summary_email():
    admin_email = get_admin_email()
    if not admin_email:
        return None

    results = get_all_results()
    pending = get_pending_email_logs()
    total_results = len(results)
    total_pending = len(pending)
    avg_percentage = round(sum(attempt.get('percentage', 0) for attempt in results) / max(1, total_results), 2)
    body = (
        f'Daily SRE Assessment Summary:\n\n'
        f'Total completed assessments: {total_results}\n'
        f'Total pending candidates: {total_pending}\n'
        f'Average percentage of completed assessments: {avg_percentage}%\n\n'
        'Completed Results:\n'
    )
    for attempt in results[:10]:
        body += (
            f'- {attempt.get("candidate_email", "-")} | {attempt.get("set_name", "-")} | '
            f'{attempt.get("percentage", 0)}% | {attempt.get("level", "-")}\n'
        )
    body += '\nPending Candidates:\n'
    for entry in pending[:10]:
        body += (
            f'- {entry.get("candidate_email", "-")} | {entry.get("set_name", "-")} | '
            f'Team: {entry.get("team_name", "-")} | Employee ID: {entry.get("employee_id", "-")}\n'
        )
    return admin_email, body


def send_admin_daily_summary():
    summary = build_admin_summary_email()
    if not summary:
        return
    admin_email, body = summary
    msg = Message(subject='Daily SRE Assessment Summary', recipients=[admin_email], body=body)
    send_message_with_retries(msg)


def send_pending_followup_emails():
    pending = get_pending_email_logs()
    successes = 0
    debug_saves = 0
    failures = 0
    for entry in pending:
        try:
            sent = send_assessment_email(
                entry['candidate_email'],
                entry.get('candidate_name', ''),
                entry['set_name'],
                note='Follow-up reminder: please complete your assessment.',
                team_name=entry.get('team_name', ''),
                employee_id=entry.get('employee_id', ''),
            )
            if sent:
                successes += 1
            else:
                debug_saves += 1
            record_email_log(
                entry['candidate_email'],
                entry.get('candidate_name', ''),
                entry['set_name'],
                team_name=entry.get('team_name', ''),
                employee_id=entry.get('employee_id', ''),
                message='Follow-up reminder attempted',
                last_status='sent' if sent else 'debug-saved',
                delivery_attempts=1,
                reminder_sent=True,
            )
        except Exception:
            failures += 1

    return successes, debug_saves, failures


def schedule_daily_admin_summary():
    if getattr(app, '_daily_summary_thread_started', False):
        return

    if not has_smtp_config() or not get_admin_email():
        app._scheduler_status = 'disabled'
        app._daily_summary_thread_started = False
        return

    def worker():
        app._scheduler_status = 'started'
        while True:
            now = datetime.utcnow()
            next_run = now.replace(hour=23, minute=59, second=0, microsecond=0)
            if next_run <= now:
                next_run = next_run + timedelta(days=1)
            sleep_seconds = (next_run - now).total_seconds()
            time.sleep(max(0, sleep_seconds))
            try:
                send_admin_daily_summary()
                send_pending_followup_emails()
            except Exception:
                pass

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    app._daily_summary_thread_started = True
    app._scheduler_status = 'scheduled'


def send_assessment_email(candidate_email, candidate_name, set_name, note='', team_name='', employee_id=''):
    if not candidate_email:
        raise ValueError('Missing recipient email')
    exam_url = build_exam_url(set_name)
    subject = f'SRE Assessment: {set_name.replace("_", " ").title()}'
    body = (
        f'Hello {candidate_name or "Team Member"},\n\n'
        f'You have been invited to complete the SRE assessment.\n'
        f'Assessment link: {exam_url}\n\n'
        'Please complete the exam on the device you received this message on. Avoid switching tabs, copying text, or opening new windows during the assessment.\n'
    )
    if note:
        body += f'\nNote from the administrator: {note}\n'
    body += '\nThank you.\n'

    debug_email_dir = os.path.join(app.root_path, 'email_debug')
    os.makedirs(debug_email_dir, exist_ok=True)

    msg = Message(subject=subject, recipients=[candidate_email], body=body)
    if not has_smtp_config():
        save_debug_email(candidate_email, set_name, subject, body, note, team_name=team_name, employee_id=employee_id, status='suppressed')
        record_email_log(
            candidate_email,
            candidate_name,
            set_name,
            team_name=team_name,
            employee_id=employee_id,
            exam_link=exam_url,
            message='Email suppressed or missing SMTP config',
            last_status='suppressed',
            delivery_attempts=0,
        )
        return False

    sent, attempts, error = send_message_with_retries(msg)
    last_status = 'sent' if sent else f'failed: {error}'
    if not sent:
        save_debug_email(candidate_email, set_name, subject, body, note, team_name=team_name, employee_id=employee_id, status=last_status)
    record_email_log(
        candidate_email,
        candidate_name,
        set_name,
        team_name=team_name,
        employee_id=employee_id,
        exam_link=exam_url,
        message=note if sent else f'Email failed: {error}',
        last_status=last_status,
        delivery_attempts=attempts,
    )
    return sent


@app.route('/')
def index():
    question_files = get_question_sets()
    return render_template('index.html', question_files=question_files)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USER and password == ADMIN_PASS:
            session['admin_logged_in'] = True
            flash('Admin login successful')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    flash('Logged out')
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    email_filter = request.args.get('email', '').strip().lower()
    attempts = get_all_results()
    if email_filter:
        attempts = [
            attempt
            for attempt in attempts
            if email_filter in attempt.get('candidate_email', '').lower()
            or email_filter in attempt.get('candidate_name', '').lower()
            or email_filter in attempt.get('team_name', '').lower()
            or email_filter in attempt.get('employee_id', '').lower()
        ]
    pending_candidates = get_pending_email_logs()
    stats = {
        'total_attempts': len(attempts),
        'avg_percentage': round(sum(attempt.get('percentage', 0) for attempt in attempts) / max(1, len(attempts)), 2),
        'pending_reminders': len(pending_candidates),
    }
    email_logs = get_email_logs()[-10:][::-1]
    smtp_status = 'Configured' if has_smtp_config() else 'Not configured'
    scheduler_status = getattr(app, '_scheduler_status', 'Not started')
    return render_template(
        'dashboard.html',
        stats=stats,
        attempts=attempts,
        pending_candidates=pending_candidates,
        email_logs=email_logs,
        smtp_status=smtp_status,
        scheduler_status=scheduler_status,
    )


@app.route('/send_summary_now', methods=['POST'])
@login_required
def send_summary_now():
    if not has_smtp_config() or not get_admin_email():
        flash('Cannot send summary: SMTP or admin email not configured.')
        return redirect(url_for('dashboard'))
    send_admin_daily_summary()
    flash('Daily summary email sent to admin now.')
    return redirect(url_for('dashboard'))


@app.route('/notification_logs')
@login_required
def notification_logs():
    logs = get_email_logs()
    return render_template('notification_logs.html', logs=logs)


@app.route('/results')
@login_required
def results():
    attempts = get_all_results()
    return render_template('results.html', attempts=attempts)


@app.route('/pending')
@login_required
def pending():
    filter_query = request.args.get('filter', '').strip().lower()
    pending_candidates = get_pending_email_logs()
    if filter_query:
        pending_candidates = [
            entry
            for entry in pending_candidates
            if filter_query in entry.get('candidate_email', '').lower()
            or filter_query in entry.get('candidate_name', '').lower()
            or filter_query in entry.get('team_name', '').lower()
            or filter_query in entry.get('employee_id', '').lower()
            or filter_query in entry.get('set_name', '').lower()
        ]
    return render_template('pending.html', pending=pending_candidates)


@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload_question_set():
    if request.method == 'POST':
        file = request.files.get('file')
        if not file or not file.filename:
            flash('Select a JSON file to upload')
            return redirect(request.url)

        filename = secure_filename(file.filename)
        if not allowed_file(filename):
            flash('Only JSON uploads are allowed')
            return redirect(request.url)

        file.save(os.path.join(UPLOAD_FOLDER, filename))
        flash(f'Uploaded question set {filename}')
        return redirect(url_for('dashboard'))

    return render_template('upload.html')


@app.route('/send_links', methods=['GET', 'POST'])
@login_required
def send_links():
    question_files = get_question_sets()
    if request.method == 'POST':
        set_name = request.form.get('set_name')
        raw_contacts = request.form.get('contacts', '')
        note = request.form.get('note', '').strip()
        contacts = []

        for line in raw_contacts.splitlines():
            if not line.strip():
                continue
            emails = re.findall(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', line)
            if not emails:
                continue
            name = ''
            team_name = ''
            employee_id = ''
            parts = [value.strip() for value in line.split(',') if value.strip()]
            if len(parts) >= 2 and '@' in parts[-1]:
                email = parts[-1]
                if len(parts) >= 3:
                    employee_id = parts[-2]
                if len(parts) >= 4:
                    team_name = parts[-3]
                if len(parts) >= 5:
                    name = parts[-4]
                else:
                    name = ' '.join(parts[:-1])
            else:
                email = emails[0]
            contacts.append({'name': name, 'email': email, 'team_name': team_name, 'employee_id': employee_id})

        if not set_name or set_name not in question_files:
            flash('Select a valid assessment set')
            return redirect(request.url)

        successes = 0
        debug_saves = 0
        failures = 0
        failure_details = []
        for candidate in contacts:
            try:
                sent = send_assessment_email(
                    candidate['email'],
                    candidate['name'],
                    set_name,
                    note,
                    team_name=candidate['team_name'],
                    employee_id=candidate['employee_id'],
                )
                if sent:
                    successes += 1
                else:
                    debug_saves += 1
            except Exception as exc:
                failures += 1
                failure_details.append(f"{candidate['email']}: {exc}")

        message = f'Sent {successes} exam link emails. {debug_saves} debug-saved emails. {failures} failures.'
        if failure_details:
            message += ' ' + '; '.join(failure_details[:3])
        if debug_saves > 0:
            message += ' Check email_debug directory for saved payloads.'
        flash(message)
        return redirect(url_for('dashboard'))

    return render_template('send_links.html', question_files=question_files)


@app.route('/send_reminder', methods=['POST'])
@login_required
def send_reminder():
    candidate_email = request.form.get('candidate_email', '').strip()
    logs = get_email_logs()
    target = next((entry for entry in logs if entry['candidate_email'] == candidate_email), None)
    if not target:
        flash('No scheduled assessment found for that email')
        return redirect(url_for('dashboard'))

    try:
        sent = send_assessment_email(candidate_email, target.get('candidate_name', ''), target['set_name'], note='Reminder: please complete your assessment.')
        logs = get_email_logs()
        for entry in logs:
            if entry['candidate_email'] == candidate_email and entry['set_name'] == target['set_name']:
                entry['reminder_sent'] = True
        save_email_logs(logs)
        if sent:
            flash('Reminder email sent')
        else:
            flash('Reminder saved to email_debug payloads because SMTP is not configured.')
    except Exception as exc:
        flash(f'Failed to send reminder email. {exc}')

    return redirect(url_for('dashboard'))


@app.route('/send_followup', methods=['POST'])
@login_required
def send_followup():
    successes, debug_saves, failures = send_pending_followup_emails()
    message = f'Follow-up emails: {successes} sent, {debug_saves} debug-saved, {failures} failed.'
    if debug_saves > 0:
        message += ' Review email_debug for unsent payloads.'
    flash(message)
    return redirect(url_for('dashboard'))


@app.route('/exam/<set_name>')
def exam(set_name):
    questions = read_question_set(set_name)
    if questions is None:
        flash('Assessment not found')
        return redirect(url_for('index'))

    served_questions = []
    for question in questions:
        question_copy = copy.deepcopy(question)
        if isinstance(question_copy.get('options'), list):
            random.shuffle(question_copy['options'])
        served_questions.append(question_copy)

    random.shuffle(served_questions)
    exam_token = secrets.token_urlsafe(16)
    exam_state = session.get('exam_state', {})
    exam_state[exam_token] = {'set_name': set_name, 'questions': served_questions}
    session['exam_state'] = exam_state

    return render_template('new_exam.html', questions=served_questions, set_name=set_name, exam_token=exam_token)


@app.route('/submit/<set_name>', methods=['POST'])
def submit_exam(set_name):
    exam_token = request.form.get('exam_token', '')
    exam_state = session.get('exam_state', {})
    exam_payload = exam_state.pop(exam_token, None)
    session['exam_state'] = exam_state

    if exam_payload is None or exam_payload.get('set_name') != set_name:
        flash('Exam session expired or invalid. Please refresh and try again.')
        return redirect(url_for('exam', set_name=set_name))

    questions = exam_payload['questions']
    candidate_name = request.form.get('candidate_name', '').strip() or 'Unknown'
    candidate_email = request.form.get('candidate_email', '').strip().lower() or 'unknown@example.com'
    team_name = request.form.get('team_name', '').strip()
    employee_id = request.form.get('employee_id', '').strip()
    responses_data = request.form.get('responses_data', '{}')
    try:
        answer_map = json.loads(responses_data)
    except json.JSONDecodeError:
        answer_map = {}

    answers = {}
    score = 0

    for q in questions:
        qid = str(q.get('id'))
        answer = answer_map.get(qid, '')
        answers[qid] = answer
        if q.get('answer') and answer.strip().lower() == q['answer'].strip().lower():
            score += 1

    cheat_count = int(request.form.get('cheat_count', '0') or 0)
    percentage = round((score / len(questions)) * 100, 2) if questions else 0
    level = 'Beginner'
    if percentage >= 80:
        level = 'Advanced'
    elif percentage >= 60:
        level = 'Intermediate'

    result = {
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'candidate_name': candidate_name,
        'candidate_email': candidate_email,
        'team_name': team_name,
        'employee_id': employee_id,
        'set_name': set_name,
        'score': score,
        'total': len(questions),
        'percentage': percentage,
        'level': level,
        'cheat_count': cheat_count,
        'answers': answers,
    }

    safe_email = sanitize_filename(candidate_email)
    filename = f'{safe_email}_{set_name}_{int(datetime.utcnow().timestamp())}.json'
    save_json_file(os.path.join(RESULTS_FOLDER, filename), result)

    # Send result PDF and summary to candidate if SMTP is available
    if has_smtp_config():
        pdf_bytes = generate_result_pdf(result)
        pdf_name = f'result_{safe_email}_{set_name}.pdf'
        notes = 'Your assessment has been completed. Attached is your score summary.'
        candidate_msg = Message(
            subject=f'SRE Assessment Results: {set_name.replace("_", " ").title()}',
            recipients=[candidate_email],
            body=(
                f'Hello {candidate_name},\n\n'
                f'Your assessment for {set_name.replace("_", " ").title()} is complete.\n'
                f'Score: {result["score"]}/{result["total"]} ({result["percentage"]}%)\n\n'
                'Please find your detailed result attached as a PDF.\n\n'
                'Thank you.\n'
            ),
        )
        candidate_msg.attach(pdf_name, 'application/pdf', pdf_bytes)
        send_message_with_retries(candidate_msg)

    # Notify admin daily via background thread scheduler if SMTP configured
    if has_smtp_config() and get_admin_email():
        schedule_daily_admin_summary()

    return render_template('result.html', result=result)


@app.route('/download_excel')
@login_required
def download_excel():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Assessment Results'
    headers = [
        'Timestamp',
        'Candidate Name',
        'Candidate Email',
        'Team Name',
        'Employee ID',
        'Assessment',
        'Score',
        'Total',
        'Percentage',
        'Level',
        'Cheat Events',
    ]
    sheet.append(headers)
    for result in get_all_results():
        sheet.append(
            [
                result.get('timestamp', ''),
                result.get('candidate_name', ''),
                result.get('candidate_email', ''),
                result.get('team_name', ''),
                result.get('employee_id', ''),
                result.get('set_name', ''),
                result.get('score', 0),
                result.get('total', 0),
                result.get('percentage', 0),
                result.get('level', ''),
                result.get('cheat_count', 0),
            ]
        )

    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)
    return send_file(
        output,
        download_name='assessment_report.xlsx',
        as_attachment=True,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


if __name__ == '__main__':
    app.run(debug=True)
