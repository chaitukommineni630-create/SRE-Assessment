from __future__ import annotations

from flask import Flask, request


def register_lifecycle_hooks(app: Flask, process_registration_notifications):
    @app.before_request
    def _process_due_notifications():
        if request.endpoint == "static":
            return None
        process_registration_notifications()
        return None
