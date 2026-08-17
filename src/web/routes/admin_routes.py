from __future__ import annotations

import json
import os
import re

from flask import flash, redirect, render_template, request, send_file, session, url_for
from openpyxl import Workbook
from werkzeug.utils import secure_filename


def register_admin_routes(app, deps):
    ADMIN_USER = deps["ADMIN_USER"]
    ADMIN_PASS = deps["ADMIN_PASS"]
    login_required = deps["login_required"]
    process_registration_notifications = deps["process_registration_notifications"]
    get_all_results = deps["get_all_results"]
    enrich_results_with_stats = deps["enrich_results_with_stats"]
    get_pending_email_logs = deps["get_pending_email_logs"]
    get_registrations = deps["get_registrations"]
    get_email_logs = deps["get_email_logs"]
    filter_records = deps["filter_records"]
    get_manual_exam_links = deps["get_manual_exam_links"]
    get_app_state = deps["get_app_state"]
    has_smtp_config = deps["has_smtp_config"]
    get_admin_email = deps["get_admin_email"]
    send_admin_daily_summary = deps["send_admin_daily_summary"]
    send_pending_followup_emails = deps["send_pending_followup_emails"]
    get_results_for_candidate = deps["get_results_for_candidate"]
    get_question_sets = deps["get_question_sets"]
    allowed_file = deps["allowed_file"]
    load_json_file = deps["load_json_file"]
    validate_question_set_payload = deps["validate_question_set_payload"]
    UPLOAD_FOLDER = deps["UPLOAD_FOLDER"]
    save_manual_exam_link = deps["save_manual_exam_link"]
    get_registration = deps["get_registration"]
    send_assessment_email = deps["send_assessment_email"]
    save_email_logs = deps["save_email_logs"]
    get_local_ip = deps["get_local_ip"]

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username")
            password = request.form.get("password")
            if username == ADMIN_USER and password == ADMIN_PASS:
                session["admin_logged_in"] = True
                flash("Admin login successful")
                return redirect(url_for("dashboard"))
            flash("Invalid credentials")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.pop("admin_logged_in", None)
        flash("Logged out")
        return redirect(url_for("index"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        process_registration_notifications()
        search_query = request.args.get("search", request.args.get("email", "")).strip()
        attempts = enrich_results_with_stats(get_all_results())
        pending_candidates = get_pending_email_logs()
        registrations = get_registrations()
        email_logs = get_email_logs()[-10:][::-1]

        attempts = filter_records(attempts, search_query, ["candidate_email", "candidate_name", "team_name", "employee_id", "set_name", "level"])
        pending_candidates = filter_records(pending_candidates, search_query, ["candidate_email", "candidate_name", "team_name", "employee_id", "set_name", "last_status"])
        registrations = filter_records(registrations, search_query, ["candidate_email", "candidate_name", "team_name", "employee_id", "set_name", "status", "scheduled_for"])
        email_logs = filter_records(email_logs, search_query, ["candidate_email", "candidate_name", "team_name", "employee_id", "set_name", "last_status", "message"])

        stats = {
            "total_attempts": len(attempts),
            "avg_percentage": round(sum(attempt.get("percentage", 0) for attempt in attempts) / max(1, len(attempts)), 2),
            "pending_reminders": len(pending_candidates),
            "registered_candidates": len(registrations),
        }
        manual_links = session.pop("manual_exam_links", []) or get_manual_exam_links()
        app_state = get_app_state()
        smtp_status = "Configured" if has_smtp_config() else "Not configured"
        scheduler_status = getattr(app, "_scheduler_status", "Not started")
        share_url = os.environ.get("EXTERNAL_BASE_URL", "")
        return render_template(
            "dashboard.html",
            stats=stats,
            attempts=attempts,
            pending_candidates=pending_candidates,
            registrations=registrations,
            email_logs=email_logs,
            manual_links=manual_links,
            app_state=app_state,
            smtp_status=smtp_status,
            scheduler_status=scheduler_status,
            search_query=search_query,
            share_url=share_url,
        )

    @app.route("/send_summary_now", methods=["POST"])
    @login_required
    def send_summary_now():
        if not has_smtp_config() or not get_admin_email():
            flash("Cannot send summary: SMTP or admin email not configured.")
            return redirect(url_for("dashboard"))
        send_admin_daily_summary()
        flash("Daily summary email sent to admin now.")
        return redirect(url_for("dashboard"))

    @app.route("/notification_logs")
    @login_required
    def notification_logs():
        search_query = request.args.get("search", "").strip()
        logs = filter_records(get_email_logs(), search_query, ["candidate_email", "candidate_name", "team_name", "employee_id", "set_name", "last_status", "message"])
        return render_template("notification_logs.html", logs=logs, search_query=search_query)

    @app.route("/results")
    @login_required
    def results():
        search_query = request.args.get("search", "").strip()
        all_results = enrich_results_with_stats(get_all_results())
        attempts = filter_records(all_results, search_query, ["candidate_email", "candidate_name", "team_name", "employee_id", "set_name", "level"])
        return render_template("results.html", attempts=attempts, search_query=search_query)

    @app.route("/candidate_history")
    def candidate_history():
        email = request.args.get("email", "").strip().lower()
        set_filter = request.args.get("set_name", "").strip()
        if not email:
            flash("Please provide a candidate email to view history.")
            return redirect(url_for("results"))
        raw_results = get_results_for_candidate(email, set_filter or None)
        enriched = enrich_results_with_stats(raw_results)
        from collections import defaultdict

        grouped = defaultdict(list)
        for result in enriched:
            grouped[result.get("set_name", "Unknown")].append(result)
        candidate_name = enriched[0].get("candidate_name", email) if enriched else email
        return render_template(
            "candidate_history.html",
            email=email,
            candidate_name=candidate_name,
            grouped=dict(grouped),
            set_filter=set_filter,
        )

    @app.route("/pending")
    @login_required
    def pending():
        filter_query = request.args.get("search", request.args.get("filter", "")).strip()
        pending_candidates = get_pending_email_logs()
        pending_candidates = filter_records(pending_candidates, filter_query, ["candidate_email", "candidate_name", "team_name", "employee_id", "set_name", "last_status"])
        return render_template("pending.html", pending=pending_candidates, search_query=filter_query)

    @app.route("/upload", methods=["GET", "POST"])
    @login_required
    def upload_question_set():
        if request.method == "POST":
            file = request.files.get("file")
            if not file or not file.filename:
                flash("Select a JSON file to upload")
                return redirect(request.url)

            filename = secure_filename(file.filename)
            if not allowed_file(filename):
                flash("Only JSON uploads are allowed")
                return redirect(request.url)

            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            try:
                uploaded_payload = load_json_file(file_path)
            except Exception:
                os.remove(file_path)
                flash("Uploaded file is not valid JSON")
                return redirect(request.url)

            is_valid, validation_message = validate_question_set_payload(uploaded_payload)
            if not is_valid:
                os.remove(file_path)
                flash(f"Upload rejected: {validation_message}")
                return redirect(request.url)

            flash(f"Uploaded question set {filename}")
            return redirect(url_for("dashboard"))

        return render_template("upload.html")

    @app.route("/send_links", methods=["GET", "POST"])
    @login_required
    def send_links():
        question_files = get_question_sets()
        if request.method == "POST":
            set_name = request.form.get("set_name")
            raw_contacts = request.form.get("contacts", "")
            note = request.form.get("note", "").strip()
            contacts = []

            for line in raw_contacts.splitlines():
                if not line.strip():
                    continue
                emails = re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", line)
                if not emails:
                    continue
                name = ""
                team_name = ""
                employee_id = ""
                parts = [value.strip() for value in line.split(",") if value.strip()]
                if len(parts) >= 2 and "@" in parts[-1]:
                    email = parts[-1]
                    if len(parts) >= 3:
                        employee_id = parts[-2]
                    if len(parts) >= 4:
                        team_name = parts[-3]
                    if len(parts) >= 5:
                        name = parts[-4]
                    else:
                        name = " ".join(parts[:-1])
                else:
                    email = emails[0]
                contacts.append({"name": name, "email": email, "team_name": team_name, "employee_id": employee_id})

            if not set_name or set_name not in question_files:
                flash("Select a valid assessment set")
                return redirect(request.url)

            successes = 0
            debug_saves = 0
            failures = 0
            failure_details = []
            manual_links = []
            for candidate in contacts:
                try:
                    sent = send_assessment_email(
                        candidate["email"],
                        candidate["name"],
                        set_name,
                        note,
                        team_name=candidate["team_name"],
                        employee_id=candidate["employee_id"],
                    )
                    if sent:
                        successes += 1
                    else:
                        debug_saves += 1
                        manual_links.append(
                            {
                                "email": candidate["email"],
                                "name": candidate["name"],
                                "link": save_manual_exam_link(
                                    candidate_email=candidate["email"],
                                    candidate_name=candidate["name"],
                                    set_name=set_name,
                                ),
                            }
                        )
                except Exception as exc:
                    failures += 1
                    failure_details.append(f"{candidate['email']}: {exc}")
                    manual_links.append(
                        {
                            "email": candidate["email"],
                            "name": candidate["name"],
                            "link": save_manual_exam_link(
                                candidate_email=candidate["email"],
                                candidate_name=candidate["name"],
                                set_name=set_name,
                            ),
                        }
                    )

            message = f"Sent {successes} exam link emails. {debug_saves} debug-saved emails. {failures} failures."
            if failure_details:
                message += " " + "; ".join(failure_details[:3])
            if debug_saves > 0:
                message += " Check email_debug directory for saved payloads."
            if manual_links:
                session["manual_exam_links"] = manual_links
                message += " Manual exam links generated for failed deliveries."
            flash(message)
            return redirect(url_for("dashboard"))

        return render_template("send_links.html", question_files=question_files)

    @app.route("/generate_manual_link", methods=["POST"])
    @login_required
    def generate_manual_link():
        registration_id = request.form.get("registration_id", "").strip()
        registration = get_registration(registration_id)
        if not registration:
            flash("Registration not found.")
            return redirect(url_for("dashboard"))

        link = save_manual_exam_link(registration=registration)
        session["manual_exam_links"] = [
            {
                "name": registration.get("candidate_name", ""),
                "email": registration.get("candidate_email", ""),
                "link": link,
            }
        ]
        flash("Manual exam link generated for the registered candidate.")
        return redirect(url_for("dashboard"))

    @app.route("/admin_generate_link", methods=["POST"])
    @login_required
    def admin_generate_link():
        candidate_name = request.form.get("candidate_name", "").strip() or "Candidate"
        candidate_email = request.form.get("candidate_email", "").strip().lower()
        experience_level = request.form.get("experience_level", "associate").strip()
        set_name = "production_support"

        if not candidate_email:
            flash("Candidate email is required to generate an exam link.")
            return redirect(url_for("dashboard"))

        import secrets
        from datetime import datetime
        passcode = str(secrets.randbelow(900000) + 100000)
        registration_id = secrets.token_urlsafe(8)
        scheduled_for = (datetime.utcnow()).strftime("%Y-%m-%dT%H:%M")

        registration = {
            "id": registration_id,
            "candidate_name": candidate_name,
            "candidate_email": candidate_email,
            "passcode": passcode,
            "team_name": "Admin Dispatched",
            "employee_id": "N/A",
            "set_name": set_name,
            "experience_level": experience_level,
            "scheduled_for": scheduled_for,
            "duration_minutes": 60,
            "status": "manual_link_ready",
            "manual_link_ready": True,
            "attempt_count": 0,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "reminder_sent": False,
            "exam_link_sent": False,
            "last_notification": "",
            "exam_started_at": "",
            "last_completed_at": "",
            "last_score": "",
            "last_total": "",
            "last_percentage": "",
        }
        registrations = get_registrations()
        registrations.append(registration)
        exam_link = build_exam_url(set_name, registration_id)
        registration["manual_link_url"] = exam_link
        save_registrations(registrations)

        send_assessment_email(
            candidate_email,
            candidate_name,
            set_name,
            note=f"Your admin-generated exam link: {exam_link} | Security Access Passcode: {passcode}",
            team_name="Admin Dispatched",
            employee_id="N/A",
            exam_url=exam_link,
            include_link=True,
        )

        flash(f"Exam Link & Passcode ({passcode}) generated for {candidate_name} ({candidate_email})!")
        return redirect(url_for("dashboard"))

    @app.route("/send_reminder", methods=["POST"])
    @login_required
    def send_reminder():
        candidate_email = request.form.get("candidate_email", "").strip()
        logs = get_email_logs()
        target = next((entry for entry in logs if entry["candidate_email"] == candidate_email), None)
        if not target:
            flash("No scheduled assessment found for that email")
            return redirect(url_for("dashboard"))

        try:
            sent = send_assessment_email(candidate_email, target.get("candidate_name", ""), target["set_name"], note="Reminder: please complete your assessment.")
            logs = get_email_logs()
            for entry in logs:
                if entry["candidate_email"] == candidate_email and entry["set_name"] == target["set_name"]:
                    entry["reminder_sent"] = True
            save_email_logs(logs)
            if sent:
                flash("Reminder email sent")
            else:
                flash("Reminder saved to email_debug payloads because SMTP is not configured.")
        except Exception as exc:
            flash(f"Failed to send reminder email. {exc}")

        return redirect(url_for("dashboard"))

    @app.route("/send_followup", methods=["POST"])
    @login_required
    def send_followup():
        successes, debug_saves, failures = send_pending_followup_emails()
        message = f"Follow-up emails: {successes} sent, {debug_saves} debug-saved, {failures} failed."
        if debug_saves > 0:
            message += " Review email_debug for unsent payloads."
        flash(message)
        return redirect(url_for("dashboard"))

    @app.route("/download_excel")
    @login_required
    def download_excel():
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Assessment Results"
        headers = [
            "Timestamp",
            "Candidate Name",
            "Candidate Email",
            "Team Name",
            "Employee ID",
            "Assessment",
            "Score",
            "Total",
            "Percentage",
            "Level",
            "Cheat Events",
        ]
        sheet.append(headers)
        for result in get_all_results():
            sheet.append(
                [
                    result.get("timestamp", ""),
                    result.get("candidate_name", ""),
                    result.get("candidate_email", ""),
                    result.get("team_name", ""),
                    result.get("employee_id", ""),
                    result.get("set_name", ""),
                    result.get("score", 0),
                    result.get("total", 0),
                    result.get("percentage", 0),
                    result.get("level", ""),
                    result.get("cheat_count", 0),
                ]
            )

        output = deps["io"].BytesIO()
        workbook.save(output)
        output.seek(0)
        return send_file(
            output,
            download_name="assessment_report.xlsx",
            as_attachment=True,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    @app.route("/registrations")
    @login_required
    def registrations():
        process_registration_notifications()
        search_query = request.args.get("search", "").strip()
        registrations = filter_records(get_registrations(), search_query, ["candidate_email", "candidate_name", "team_name", "employee_id", "set_name", "status", "scheduled_for"])
        return render_template("registrations.html", registrations=registrations, search_query=search_query)

    @app.route("/network_status")
    @login_required
    def network_status():
        share_url = os.environ.get("EXTERNAL_BASE_URL", "") or f"http://{get_local_ip()}:{os.environ.get('APP_PORT', '5000')}"
        bind_host = os.environ.get("APP_HOST", "0.0.0.0")
        bind_port = os.environ.get("APP_PORT", "5000")
        return render_template(
            "network_status.html",
            share_url=share_url,
            bind_host=bind_host,
            bind_port=bind_port,
        )
