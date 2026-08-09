import os
import json
from datetime import datetime
import pytest
from app import app, EMAIL_LOG_FILE, get_email_logs, has_smtp_config


def test_smtp_status_badge_and_scheduler_configured():
    app.config['MAIL_SUPPRESS_SEND'] = True
    with app.test_client() as client:
        with client.session_transaction() as sess:
            sess['admin_logged_in'] = True
        response = client.get('/dashboard')
        assert b'SMTP: Not configured' in response.data

    app.config['MAIL_SUPPRESS_SEND'] = False
    app.config['MAIL_USERNAME'] = 'test'
    app.config['MAIL_PASSWORD'] = 'test'
    assert has_smtp_config()
