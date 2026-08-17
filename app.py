import io
import json
import os
import re
import secrets
import socket
import sqlite3
import threading
import time
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
from functools import wraps
from contextlib import contextmanager
from flask import (
    Flask,
    has_request_context,
    redirect,
    request,
    session,
    url_for,
)
from flask_mail import Mail, Message
from fpdf import FPDF
from openpyxl import Workbook
from dotenv import load_dotenv
from src.assessment import validate_question_set_payload
from src.config import load_mail_settings, resolve_runtime_paths
from src.repositories import QuestionRepository
from src.services import build_scored_result
from src.web.routes import register_admin_routes, register_assessment_routes, register_lifecycle_hooks

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(24))

ADMIN_USER = os.environ.get('ADMIN_USER', 'admin')
ADMIN_PASS = os.environ.get('ADMIN_PASS', 'admin123')

RUNTIME_PATHS = resolve_runtime_paths(app.root_path)
DATA_ROOT = RUNTIME_PATHS.data_root
UPLOAD_FOLDER = RUNTIME_PATHS.upload_folder
RESULTS_FOLDER = RUNTIME_PATHS.results_folder
EMAIL_LOG_FILE = RUNTIME_PATHS.email_log_file
REGISTRATIONS_FILE = RUNTIME_PATHS.registrations_file
APP_STATE_FILE = RUNTIME_PATHS.app_state_file
BACKUP_FOLDER = RUNTIME_PATHS.backup_folder
DATABASE_FILE = RUNTIME_PATHS.database_file
ALLOWED_EXTENSIONS = {'json'}
QUESTION_REPOSITORY = QuestionRepository(UPLOAD_FOLDER, ALLOWED_EXTENSIONS)

app.config.update(load_mail_settings())
mail = Mail(app)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DATA_ROOT, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)
os.makedirs(BACKUP_FOLDER, exist_ok=True)
if not os.path.exists(EMAIL_LOG_FILE):
    with open(EMAIL_LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f)
if not os.path.exists(REGISTRATIONS_FILE):
    with open(REGISTRATIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f)
if not os.path.exists(APP_STATE_FILE):
    with open(APP_STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump({'boot_count': 0, 'last_boot_at': ''}, f)

# Ensure the email log exists if the file was removed between imports/tests.
if not os.path.exists(EMAIL_LOG_FILE):
    with open(EMAIL_LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f)


exam_sessions = {}
STORAGE_LOCK = threading.RLock()


def allowed_file(filename):
    return QUESTION_REPOSITORY.allowed_file(filename)


def load_json_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_json_file(path, data):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    temp_fd, temp_path = tempfile.mkstemp(prefix=f'{os.path.basename(path)}.', suffix='.tmp', dir=directory or None)
    with os.fdopen(temp_fd, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    os.replace(temp_path, path)


def backup_json_file(path, prefix):
    if not os.path.exists(path):
        return None
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S_%f')
    backup_path = os.path.join(BACKUP_FOLDER, f'{prefix}_{timestamp}.json')
    shutil.copy2(path, backup_path)
    return backup_path


def restore_latest_backup(target_path, prefix):
    backups = [
        os.path.join(BACKUP_FOLDER, filename)
        for filename in os.listdir(BACKUP_FOLDER)
        if filename.startswith(prefix) and filename.endswith('.json')
    ]
    if not backups:
        return False
    latest_backup = max(backups, key=os.path.getmtime)
    shutil.copy2(latest_backup, target_path)
    return True


def load_latest_backup_data(prefix, expect_type=list, require_non_empty=True):
    backups = sorted(
        [
            os.path.join(BACKUP_FOLDER, filename)
            for filename in os.listdir(BACKUP_FOLDER)
            if filename.startswith(prefix) and filename.endswith('.json')
        ],
        key=os.path.getmtime,
        reverse=True,
    )
    for backup_path in backups:
        try:
            data = load_json_file(backup_path)
        except Exception:
            continue
        if expect_type is dict and isinstance(data, dict):
            if require_non_empty and not data:
                continue
            return data
        if expect_type is list and isinstance(data, list):
            if require_non_empty and not data:
                continue
            return data
    return expect_type()


def load_registration_recovery_data():
    def has_real_users(records):
        emails = [str(item.get('candidate_email', '')).lower() for item in records if isinstance(item, dict)]
        return any(email and not email.endswith('@example.com') and not email.endswith('@test.com') for email in emails)

    snapshot_candidates = []
    if os.path.exists(REGISTRATIONS_FILE):
        try:
            snapshot = load_json_file(REGISTRATIONS_FILE)
            if isinstance(snapshot, list) and snapshot:
                snapshot_candidates = snapshot
        except Exception:
            pass

    preferred_backups = []
    fallback_backups = []
    for filename in os.listdir(BACKUP_FOLDER):
        if not filename.startswith('registrations') or not filename.endswith('.json'):
            continue
        backup_path = os.path.join(BACKUP_FOLDER, filename)
        try:
            records = load_json_file(backup_path)
        except Exception:
            continue
        if not isinstance(records, list) or not records:
            continue
        has_real_user = has_real_users(records)
        bucket = preferred_backups if has_real_user else fallback_backups
        bucket.append((os.path.getmtime(backup_path), records))

    if snapshot_candidates and has_real_users(snapshot_candidates):
        return snapshot_candidates
    if preferred_backups:
        preferred_backups.sort(key=lambda item: item[0], reverse=True)
        return preferred_backups[0][1]
    if snapshot_candidates:
        return snapshot_candidates
    if fallback_backups:
        fallback_backups.sort(key=lambda item: item[0], reverse=True)
        return fallback_backups[0][1]
    return []


def restore_registrations_if_empty():
    recovery_data = load_registration_recovery_data()
    if not recovery_data:
        return False
    save_registrations(recovery_data)
    return True


def make_email_log_key(candidate_email, set_name):
    return f'{(candidate_email or "").strip().lower()}::{(set_name or "").strip()}'


def make_result_key(result):
    return '::'.join(
        [
            str(result.get('candidate_email', '')).strip().lower(),
            str(result.get('set_name', '')).strip(),
            str(result.get('timestamp', '')).strip(),
            str(result.get('registration_id', '')).strip(),
        ]
    )


def get_db_connection():
    connection = sqlite3.connect(DATABASE_FILE, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA journal_mode=WAL')
    connection.execute('PRAGMA synchronous=NORMAL')
    return connection


def initialize_persistent_store():
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            connection.executescript(
                '''
                CREATE TABLE IF NOT EXISTS app_state (
                    state_key TEXT PRIMARY KEY,
                    state_value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS registrations (
                    registration_id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS email_logs (
                    log_key TEXT PRIMARY KEY,
                    candidate_email TEXT NOT NULL,
                    set_name TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS results (
                    result_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    result_key TEXT UNIQUE NOT NULL,
                    candidate_email TEXT NOT NULL,
                    set_name TEXT NOT NULL,
                    result_timestamp TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                '''
            )

            app_state_count = connection.execute('SELECT COUNT(*) FROM app_state').fetchone()[0]
            if app_state_count == 0 and os.path.exists(APP_STATE_FILE):
                try:
                    connection.execute(
                        'INSERT INTO app_state (state_key, state_value) VALUES (?, ?)',
                        ('app_state', json.dumps(load_json_file(APP_STATE_FILE))),
                    )
                except Exception:
                    pass

            registration_count = connection.execute('SELECT COUNT(*) FROM registrations').fetchone()[0]
            if registration_count == 0:
                recovery_registrations = load_registration_recovery_data()
                try:
                    for registration in recovery_registrations:
                        connection.execute(
                            'INSERT OR REPLACE INTO registrations (registration_id, payload, updated_at) VALUES (?, ?, ?)',
                            (
                                str(registration.get('id', secrets.token_urlsafe(8))),
                                json.dumps(registration),
                                registration.get('created_at', datetime.utcnow().isoformat() + 'Z'),
                            ),
                        )
                    if recovery_registrations:
                        export_table_snapshot(REGISTRATIONS_FILE, recovery_registrations, None)
                except Exception:
                    pass

            email_log_count = connection.execute('SELECT COUNT(*) FROM email_logs').fetchone()[0]
            if email_log_count == 0 and os.path.exists(EMAIL_LOG_FILE):
                try:
                    for log in load_json_file(EMAIL_LOG_FILE):
                        connection.execute(
                            'INSERT OR REPLACE INTO email_logs (log_key, candidate_email, set_name, payload, updated_at) VALUES (?, ?, ?, ?, ?)',
                            (
                                make_email_log_key(log.get('candidate_email', ''), log.get('set_name', '')),
                                log.get('candidate_email', ''),
                                log.get('set_name', ''),
                                json.dumps(log),
                                log.get('last_sent_at', log.get('sent_at', datetime.utcnow().isoformat() + 'Z')),
                            ),
                        )
                except Exception:
                    pass

            for filename in os.listdir(RESULTS_FOLDER):
                if not filename.endswith('.json'):
                    continue
                file_path = os.path.join(RESULTS_FOLDER, filename)
                try:
                    result = load_json_file(file_path)
                    connection.execute(
                        '''
                        INSERT OR IGNORE INTO results (result_key, candidate_email, set_name, result_timestamp, payload, created_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ''',
                        (
                            make_result_key(result),
                            result.get('candidate_email', ''),
                            result.get('set_name', ''),
                            result.get('timestamp', ''),
                            json.dumps(result),
                            result.get('timestamp', datetime.utcnow().isoformat() + 'Z'),
                        ),
                    )
                except Exception:
                    continue


def export_table_snapshot(file_path, data, backup_prefix=None):
    save_json_file(file_path, data)
    if backup_prefix:
        backup_json_file(file_path, backup_prefix)


def persist_result(result):
    safe_email = sanitize_filename(result.get('candidate_email', 'unknown@example.com'))
    filename = f"{safe_email}_{result.get('set_name', 'assessment')}_{int(datetime.utcnow().timestamp())}.json"
    file_path = os.path.join(RESULTS_FOLDER, filename)
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            connection.execute(
                '''
                INSERT OR IGNORE INTO results (result_key, candidate_email, set_name, result_timestamp, payload, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ''',
                (
                    make_result_key(result),
                    result.get('candidate_email', ''),
                    result.get('set_name', ''),
                    result.get('timestamp', ''),
                    json.dumps(result),
                    result.get('timestamp', datetime.utcnow().isoformat() + 'Z'),
                ),
            )
    save_json_file(file_path, result)
    return file_path


def reset_persistent_storage():
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            connection.execute('DELETE FROM registrations')
            connection.execute('DELETE FROM email_logs')
            connection.execute('DELETE FROM results')
            connection.execute('DELETE FROM app_state')
    export_table_snapshot(EMAIL_LOG_FILE, [], None)
    export_table_snapshot(REGISTRATIONS_FILE, [], 'registrations')
    save_app_state({'boot_count': 1, 'last_boot_at': ''})
    for filename in os.listdir(RESULTS_FOLDER):
        if filename.endswith('.json'):
            os.remove(os.path.join(RESULTS_FOLDER, filename))


initialize_persistent_store()


def get_app_state():
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            row = connection.execute('SELECT state_value FROM app_state WHERE state_key = ?', ('app_state',)).fetchone()
    if row is None:
        state = {'boot_count': 0, 'last_boot_at': ''}
        save_app_state(state)
        return state
    state = json.loads(row['state_value'])
    if not isinstance(state, dict):
        state = {'boot_count': 0, 'last_boot_at': ''}
    state.setdefault('boot_count', 0)
    state.setdefault('last_boot_at', '')
    export_table_snapshot(APP_STATE_FILE, state, None)
    return state


def save_app_state(state):
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            connection.execute(
                'INSERT OR REPLACE INTO app_state (state_key, state_value) VALUES (?, ?)',
                ('app_state', json.dumps(state)),
            )
    export_table_snapshot(APP_STATE_FILE, state, 'app_state')


def record_app_boot():
    state = get_app_state()
    state['boot_count'] = int(state.get('boot_count', 0) or 0) + 1
    state['last_boot_at'] = datetime.utcnow().isoformat() + 'Z'
    save_app_state(state)
    return state


def get_question_sets():
    return QUESTION_REPOSITORY.list_question_sets()


def read_question_set(set_name):
    return QUESTION_REPOSITORY.read_question_set(set_name)


def get_all_results():
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            rows = connection.execute(
                'SELECT payload FROM results ORDER BY result_timestamp DESC, result_id DESC'
            ).fetchall()
    results = []
    for row in rows:
        try:
            results.append(json.loads(row['payload']))
        except Exception:
            continue
    return results


def get_results_for_candidate(candidate_email, set_name=None):
    """Return all results for a given email, optionally filtered by set_name."""
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            if set_name:
                rows = connection.execute(
                    'SELECT payload FROM results WHERE candidate_email=? AND set_name=? ORDER BY result_timestamp ASC',
                    (candidate_email.lower(), set_name),
                ).fetchall()
            else:
                rows = connection.execute(
                    'SELECT payload FROM results WHERE candidate_email=? ORDER BY result_timestamp ASC',
                    (candidate_email.lower(),),
                ).fetchall()
    results = []
    for row in rows:
        try:
            results.append(json.loads(row['payload']))
        except Exception:
            continue
    return results


def enrich_results_with_stats(results):
    """Add attempt_number and is_best fields to a list of results."""
    # Build per (email, set_name) groups to compute attempt numbers and best score
    from collections import defaultdict
    groups = defaultdict(list)  # key -> list of result indices
    for i, r in enumerate(results):
        key = (r.get('candidate_email', '').lower(), r.get('set_name', ''))
        groups[key].append(i)
    enriched = [dict(r) for r in results]
    for key, indices in groups.items():
        # Sort by timestamp to assign attempt numbers
        sorted_indices = sorted(indices, key=lambda i: enriched[i].get('timestamp', ''))
        best_idx = max(sorted_indices, key=lambda i: enriched[i].get('percentage', 0))
        for rank, i in enumerate(sorted_indices, 1):
            enriched[i]['attempt_number'] = enriched[i].get('attempt_number', rank)
            enriched[i]['is_best'] = (i == best_idx)
    return enriched


def get_email_logs():
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            rows = connection.execute(
                'SELECT payload FROM email_logs ORDER BY updated_at ASC, log_key ASC'
            ).fetchall()
    logs = []
    for row in rows:
        try:
            logs.append(json.loads(row['payload']))
        except Exception:
            continue
    export_table_snapshot(EMAIL_LOG_FILE, logs, None)
    return logs


def save_email_logs(logs):
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            connection.execute('DELETE FROM email_logs')
            for log in logs:
                connection.execute(
                    'INSERT OR REPLACE INTO email_logs (log_key, candidate_email, set_name, payload, updated_at) VALUES (?, ?, ?, ?, ?)',
                    (
                        make_email_log_key(log.get('candidate_email', ''), log.get('set_name', '')),
                        log.get('candidate_email', ''),
                        log.get('set_name', ''),
                        json.dumps(log),
                        log.get('last_sent_at', log.get('sent_at', datetime.utcnow().isoformat() + 'Z')),
                    ),
                )
    export_table_snapshot(EMAIL_LOG_FILE, logs, None)


def get_registrations():
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            rows = connection.execute(
                'SELECT payload FROM registrations ORDER BY rowid ASC'
            ).fetchall()
    if not rows and restore_registrations_if_empty():
        with STORAGE_LOCK:
            with get_db_connection() as connection:
                rows = connection.execute(
                    'SELECT payload FROM registrations ORDER BY rowid ASC'
                ).fetchall()
    registrations = []
    for row in rows:
        try:
            registrations.append(json.loads(row['payload']))
        except Exception:
            continue
    export_table_snapshot(REGISTRATIONS_FILE, registrations, None)
    return registrations


def save_registrations(registrations):
    with STORAGE_LOCK:
        with get_db_connection() as connection:
            connection.execute('DELETE FROM registrations')
            for registration in registrations:
                connection.execute(
                    'INSERT OR REPLACE INTO registrations (registration_id, payload, updated_at) VALUES (?, ?, ?)',
                    (
                        str(registration.get('id', secrets.token_urlsafe(8))),
                        json.dumps(registration),
                        registration.get('last_completed_at')
                        or registration.get('manual_link_generated_at')
                        or registration.get('exam_started_at')
                        or registration.get('created_at')
                        or datetime.utcnow().isoformat() + 'Z',
                    ),
                )
    export_table_snapshot(REGISTRATIONS_FILE, registrations, 'registrations')


def get_registration(registration_id):
    for registration in get_registrations():
        if str(registration.get('id')) == str(registration_id):
            return registration
    return None


def find_registration_by_email_and_set(candidate_email, set_name):
    candidate_email = (candidate_email or '').strip().lower()
    set_name = (set_name or '').strip()
    if not candidate_email or not set_name:
        return None
    for registration in get_registrations():
        if registration.get('candidate_email', '').strip().lower() == candidate_email and registration.get('set_name') == set_name:
            return registration
    return None


def update_registration(registration_id, callback):
    registrations = get_registrations()
    for registration in registrations:
        if str(registration.get('id')) == str(registration_id):
            callback(registration)
            save_registrations(registrations)
            return registration
    return None


def save_manual_exam_link(registration=None, candidate_email='', candidate_name='', set_name=''):
    if registration is None:
        registration = find_registration_by_email_and_set(candidate_email, set_name)

    if registration and not set_name:
        set_name = registration.get('set_name', '')

    registration_id = registration.get('id') if registration else None
    exam_link = build_exam_url(set_name, registration_id)

    if registration:
        registration['manual_link_ready'] = True
        registration['manual_link_url'] = exam_link
        registration['manual_link_generated_at'] = datetime.utcnow().isoformat() + 'Z'
        if registration.get('status') not in {'completed', 'started'}:
            registration['status'] = 'manual_link_ready'
        registrations = get_registrations()
        for item in registrations:
            if str(item.get('id')) == str(registration_id):
                item.update(registration)
                break
        save_registrations(registrations)

    record_email_log(
        candidate_email or (registration or {}).get('candidate_email', ''),
        candidate_name or (registration or {}).get('candidate_name', ''),
        set_name or (registration or {}).get('set_name', ''),
        team_name=(registration or {}).get('team_name', ''),
        employee_id=(registration or {}).get('employee_id', ''),
        exam_link=exam_link,
        message='Manual exam link generated as email fallback',
        last_status='manual-generated',
        delivery_attempts=0,
    )
    return exam_link


def get_manual_exam_links():
    manual_links = []
    seen = set()
    for registration in get_registrations():
        if not registration.get('manual_link_ready'):
            continue
        link = build_exam_url(registration.get('set_name', ''), registration.get('id'))
        key = (registration.get('candidate_email', '').strip().lower(), registration.get('set_name', ''), link)
        if key in seen:
            continue
        seen.add(key)
        manual_links.append(
            {
                'name': registration.get('candidate_name', ''),
                'email': registration.get('candidate_email', ''),
                'passcode': registration.get('passcode', ''),
                'experience_level': registration.get('experience_level', 'associate'),
                'link': link,
                'generated_at': registration.get('manual_link_generated_at', registration.get('created_at', '')),
            }
        )
    manual_links.sort(key=lambda item: item.get('generated_at', ''), reverse=True)
    return manual_links


def build_search_blob(record, fields):
    return ' '.join(str(record.get(field, '') or '').strip().lower() for field in fields)


def filter_records(records, query, fields):
    normalized_query = (query or '').strip().lower()
    if not normalized_query:
        return records
    return [record for record in records if normalized_query in build_search_blob(record, fields)]


def sanitize_filename(value):
    return re.sub(r'[^A-Za-z0-9_.-]', '_', value)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('login'))
        return view(*args, **kwargs)

    return wrapped_view


def build_exam_url(set_name, registration_id=None):
    base_host = os.environ.get('LINK_BASE_URL', '').strip() or os.environ.get('LOCAL_BASE_URL', '').strip()
    if registration_id:
        path = url_for('exam', set_name=set_name, registration_id=registration_id)
    else:
        path = url_for('exam', set_name=set_name)

    if base_host:
        return f"{base_host.rstrip('/')}{path}"

    if has_request_context() and request.host_url:
        host_url = request.host_url.rstrip('/')
        if 'localhost' in host_url or '127.0.0.1' in host_url:
            return f'{host_url}{path}'

    bind_port = os.environ.get('APP_PORT', '5000').strip() or '5000'
    return f'http://localhost:{bind_port}{path}'


def get_local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(('8.8.8.8', 80))
            return sock.getsockname()[0]
    except Exception:
        return '127.0.0.1'


def get_exam_payload(exam_token):
    return exam_sessions.get(exam_token)


def store_exam_payload(exam_token, payload):
    exam_sessions[exam_token] = payload


def remove_exam_payload(exam_token):
    return exam_sessions.pop(exam_token, None)


def build_exam_question_pool(set_name, target_count=60, experience_level='associate'):
    return QUESTION_REPOSITORY.build_exam_question_pool(set_name, target_count, experience_level)


def parse_registration_time(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError:
        return None


def normalize_registration_time(value):
    if not value:
        return ''
    parsed = parse_registration_time(value)
    if parsed is None:
        return value
    return parsed.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')


def process_registration_notifications():
    now = datetime.now(timezone.utc)
    registrations = get_registrations()
    updated = False
    for registration in registrations:
        if registration.get('status') in {'completed', 'started'}:
            continue
        scheduled_for = parse_registration_time(registration.get('scheduled_for'))
        if not scheduled_for:
            continue
        delta = scheduled_for - now
        if delta <= timedelta(minutes=0):
            continue
        if delta <= timedelta(minutes=5) and not registration.get('exam_link_sent'):
            exam_url = build_exam_url(registration.get('set_name'), registration.get('id'))
            send_assessment_email(
                registration.get('candidate_email'),
                registration.get('candidate_name'),
                registration.get('set_name'),
                note='Your exam is starting soon. Please open the link now.',
                team_name=registration.get('team_name', ''),
                employee_id=registration.get('employee_id', ''),
                exam_url=exam_url,
            )
            registration['exam_link_sent'] = True
            registration['status'] = 'exam_link_sent'
            registration['last_notification'] = 'exam_link_sent'
            updated = True
        elif delta <= timedelta(minutes=30) and not registration.get('reminder_sent'):
            exam_url = build_exam_url(registration.get('set_name'), registration.get('id'))
            send_assessment_email(
                registration.get('candidate_email'),
                registration.get('candidate_name'),
                registration.get('set_name'),
                note='Reminder: your exam is scheduled soon. Please be ready.',
                team_name=registration.get('team_name', ''),
                employee_id=registration.get('employee_id', ''),
                exam_url=exam_url,
            )
            registration['reminder_sent'] = True
            registration['status'] = 'reminder_sent'
            registration['last_notification'] = 'reminder_sent'
            updated = True
    if updated:
        save_registrations(registrations)


def start_registration_monitor(interval_seconds=60):
    if getattr(app, '_registration_monitor_thread_started', False):
        return

    def worker():
        app._registration_scheduler_status = 'started'
        while True:
            try:
                process_registration_notifications()
            except Exception:
                pass
            time.sleep(interval_seconds)

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    app._registration_monitor_thread_started = True
    app._registration_scheduler_status = 'scheduled'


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


def is_placeholder_smtp_host(host):
    return not host or host.lower().startswith('smtp.example.com') or host.lower().endswith('.example.com')


def build_smtp_profiles():
    profiles = []
    primary = {
        'MAIL_SERVER': app.config.get('MAIL_SERVER', ''),
        'MAIL_PORT': int(app.config.get('MAIL_PORT', 587)),
        'MAIL_USE_TLS': bool(app.config.get('MAIL_USE_TLS', True)),
        'MAIL_USE_SSL': bool(app.config.get('MAIL_USE_SSL', False)),
    }
    profiles.append(primary)

    outlook_profile = {
        'MAIL_SERVER': 'smtp-mail.outlook.com',
        'MAIL_PORT': 587,
        'MAIL_USE_TLS': True,
        'MAIL_USE_SSL': False,
    }
    if outlook_profile not in profiles and has_smtp_config():
        profiles.append(outlook_profile)

    return profiles


@contextmanager
def temporary_mail_profile(profile):
    original = {
        'MAIL_SERVER': app.config.get('MAIL_SERVER'),
        'MAIL_PORT': app.config.get('MAIL_PORT'),
        'MAIL_USE_TLS': app.config.get('MAIL_USE_TLS'),
        'MAIL_USE_SSL': app.config.get('MAIL_USE_SSL'),
    }
    try:
        app.config.update(profile)
        yield
    finally:
        app.config.update(original)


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
    profiles = build_smtp_profiles() if has_smtp_config() else []
    if not profiles:
        return False, 0, 'SMTP credentials are not configured'

    attempt = 0
    for profile in profiles:
        with temporary_mail_profile(profile):
            for _ in range(1, max_retries + 2):
                attempt += 1
                try:
                    mail.send(message)
                    return True, attempt, None
                except Exception as exc:
                    last_error = str(exc)
                    if attempt % (max_retries + 1) != 0:
                        time.sleep(delay_seconds)
                        continue
                    break
    return False, attempt or (max_retries + 1), last_error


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
        'Registration ID',
        'Team Name',
        'Employee ID',
        'Assessment',
        'Score',
        'Total',
        'Percentage',
        'Level',
        'Duration Minutes',
        'Cheat Events',
    ]
    sheet.append(headers)
    for result in results:
        sheet.append(
            [
                result.get('timestamp', ''),
                result.get('candidate_name', ''),
                result.get('candidate_email', ''),
                result.get('registration_id', ''),
                result.get('team_name', ''),
                result.get('employee_id', ''),
                result.get('set_name', ''),
                result.get('score', 0),
                result.get('total', 0),
                result.get('percentage', 0),
                result.get('level', ''),
                result.get('duration_minutes', 60),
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


def send_assessment_email(candidate_email, candidate_name, set_name, note='', team_name='', employee_id='', exam_url=None, include_link=True):
    if not candidate_email:
        raise ValueError('Missing recipient email')
    exam_url = exam_url or build_exam_url(set_name)
    subject = f'SRE Assessment: {set_name.replace("_", " ").title()}'
    body = (
        f'Hello {candidate_name or "Team Member"},\n\n'
        f'You have been invited to complete the SRE assessment.\n'
    )
    if include_link:
        body += f'Assessment link: {exam_url}\n\n'
    body += 'Please complete the exam on the device you received this message on.\n'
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
            exam_link=exam_url if include_link else '',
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
        exam_link=exam_url if include_link else '',
        message=note if sent else f'Email failed: {error}',
        last_status=last_status,
        delivery_attempts=attempts,
    )
    return sent


register_lifecycle_hooks(app, process_registration_notifications)

register_assessment_routes(
    app,
    {
        'get_question_sets': get_question_sets,
        'get_registration': get_registration,
        'parse_registration_time': parse_registration_time,
        'build_exam_url': build_exam_url,
        'get_registrations': get_registrations,
        'save_registrations': save_registrations,
        'build_exam_question_pool': build_exam_question_pool,
        'store_exam_payload': store_exam_payload,
        'remove_exam_payload': remove_exam_payload,
        'build_scored_result': build_scored_result,
        'get_results_for_candidate': get_results_for_candidate,
        'sanitize_filename': sanitize_filename,
        'persist_result': persist_result,
        'has_smtp_config': has_smtp_config,
        'generate_result_pdf': generate_result_pdf,
        'send_message_with_retries': send_message_with_retries,
        'normalize_registration_time': normalize_registration_time,
        'send_assessment_email': send_assessment_email,
    },
)

register_admin_routes(
    app,
    {
        'ADMIN_USER': ADMIN_USER,
        'ADMIN_PASS': ADMIN_PASS,
        'login_required': login_required,
        'process_registration_notifications': process_registration_notifications,
        'get_all_results': get_all_results,
        'enrich_results_with_stats': enrich_results_with_stats,
        'get_pending_email_logs': get_pending_email_logs,
        'get_registrations': get_registrations,
        'get_email_logs': get_email_logs,
        'filter_records': filter_records,
        'get_manual_exam_links': get_manual_exam_links,
        'get_app_state': get_app_state,
        'has_smtp_config': has_smtp_config,
        'get_admin_email': get_admin_email,
        'send_admin_daily_summary': send_admin_daily_summary,
        'send_pending_followup_emails': send_pending_followup_emails,
        'get_results_for_candidate': get_results_for_candidate,
        'get_question_sets': get_question_sets,
        'allowed_file': allowed_file,
        'load_json_file': load_json_file,
        'validate_question_set_payload': validate_question_set_payload,
        'UPLOAD_FOLDER': UPLOAD_FOLDER,
        'save_manual_exam_link': save_manual_exam_link,
        'get_registration': get_registration,
        'send_assessment_email': send_assessment_email,
        'save_email_logs': save_email_logs,
        'get_local_ip': get_local_ip,
        'io': io,
    },
)


start_registration_monitor()
record_app_boot()


if __name__ == '__main__':
    bind_host = os.environ.get('APP_HOST', '0.0.0.0')
    bind_port = int(os.environ.get('APP_PORT', '5000'))
    if not os.environ.get('LOCAL_BASE_URL'):
        os.environ['LOCAL_BASE_URL'] = f'http://localhost:{bind_port}'
        print(f"Local exam link base URL: {os.environ['LOCAL_BASE_URL']}")
    if not os.environ.get('EXTERNAL_BASE_URL'):
        local_ip = get_local_ip()
        os.environ['EXTERNAL_BASE_URL'] = f'http://{local_ip}:{bind_port}'
        print(f"Shareable base URL: {os.environ['EXTERNAL_BASE_URL']}")
    app.run(debug=True, host=bind_host, port=bind_port)
