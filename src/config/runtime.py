from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class RuntimePaths:
    app_root: str
    data_root: str
    upload_folder: str
    results_folder: str
    email_log_file: str
    registrations_file: str
    app_state_file: str
    backup_folder: str
    database_file: str


def resolve_runtime_paths(app_root: str) -> RuntimePaths:
    data_root = os.path.abspath(os.environ.get("SRE_DATA_ROOT", app_root))
    return RuntimePaths(
        app_root=app_root,
        data_root=data_root,
        upload_folder=os.path.join(app_root, "question_sets"),
        results_folder=os.path.join(data_root, "results"),
        email_log_file=os.path.join(data_root, "email_log.json"),
        registrations_file=os.path.join(data_root, "registrations.json"),
        app_state_file=os.path.join(data_root, "app_state.json"),
        backup_folder=os.path.join(data_root, "backups"),
        database_file=os.path.join(data_root, "assessment_data.sqlite3"),
    )


def load_mail_settings() -> dict:
    return {
        "MAIL_SERVER": os.environ.get("MAIL_SERVER", "smtp.example.com"),
        "MAIL_PORT": int(os.environ.get("MAIL_PORT", "587")),
        "MAIL_USE_TLS": os.environ.get("MAIL_USE_TLS", "True").lower() in ("true", "1", "yes"),
        "MAIL_USE_SSL": os.environ.get("MAIL_USE_SSL", "False").lower() in ("true", "1", "yes"),
        "MAIL_USERNAME": os.environ.get("MAIL_USERNAME", ""),
        "MAIL_PASSWORD": os.environ.get("MAIL_PASSWORD", ""),
        "MAIL_DEFAULT_SENDER": os.environ.get("MAIL_DEFAULT_SENDER") or os.environ.get("MAIL_USERNAME", "noreply@example.com"),
        "MAIL_SUPPRESS_SEND": os.environ.get("MAIL_SUPPRESS_SEND", "False").lower() in ("true", "1", "yes"),
    }
