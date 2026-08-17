from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timedelta, timezone

from flask import flash, redirect, render_template, request, url_for
from flask_mail import Message


def register_assessment_routes(app, deps):
    get_question_sets = deps["get_question_sets"]
    get_registration = deps["get_registration"]
    parse_registration_time = deps["parse_registration_time"]
    build_exam_url = deps["build_exam_url"]
    get_registrations = deps["get_registrations"]
    save_registrations = deps["save_registrations"]
    build_exam_question_pool = deps["build_exam_question_pool"]
    store_exam_payload = deps["store_exam_payload"]
    remove_exam_payload = deps["remove_exam_payload"]
    build_scored_result = deps["build_scored_result"]
    get_results_for_candidate = deps["get_results_for_candidate"]
    sanitize_filename = deps["sanitize_filename"]
    persist_result = deps["persist_result"]
    has_smtp_config = deps["has_smtp_config"]
    generate_result_pdf = deps["generate_result_pdf"]
    send_message_with_retries = deps["send_message_with_retries"]
    normalize_registration_time = deps["normalize_registration_time"]
    send_assessment_email = deps["send_assessment_email"]

    @app.route("/")
    def index():
        question_files = get_question_sets()
        return render_template("index.html", question_files=question_files)

    @app.route("/exam/<set_name>")
    def exam(set_name):
        registration_id = request.args.get("registration_id")
        registration = None
        if registration_id:
            registration = get_registration(registration_id)
            if registration is None or registration.get("set_name") != set_name:
                flash("Invalid or expired exam link.")
                return redirect(url_for("index"))
            scheduled_for = parse_registration_time(registration.get("scheduled_for"))
            is_manual = registration.get("manual_link_ready", False)
            if scheduled_for and not is_manual:
                now = datetime.now(timezone.utc)
                start_window = scheduled_for - timedelta(minutes=5)
                end_window = scheduled_for + timedelta(minutes=int(registration.get("duration_minutes", 60) or 60))
                if now < start_window:
                    wait_seconds = max(30, int((start_window - now).total_seconds()))
                    return render_template(
                        "waiting.html",
                        registration=registration,
                        exam_url=build_exam_url(set_name, registration_id),
                        scheduled_for=registration.get("scheduled_for", ""),
                        wait_seconds=wait_seconds,
                    )
                if now > end_window and registration.get("status") != "completed":
                    flash("Exam window has expired. Please contact the administrator.")
                    return redirect(url_for("index"))
            if registration:
                registration["status"] = "started"
                registration["exam_started_at"] = datetime.utcnow().isoformat() + "Z"
                registrations = get_registrations()
                for item in registrations:
                    if str(item.get("id")) == str(registration_id):
                        item["status"] = "started"
                        item["exam_started_at"] = registration["exam_started_at"]
                save_registrations(registrations)

        questions = build_exam_question_pool(set_name, target_count=60)
        if not questions:
            flash("Assessment not found")
            return redirect(url_for("index"))

        exam_token = secrets.token_urlsafe(16)
        payload = {
            "set_name": set_name,
            "registration_id": registration_id,
            "questions": questions,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "duration_minutes": (registration or {}).get("duration_minutes", 60),
        }
        store_exam_payload(exam_token, payload)

        return render_template(
            "new_exam.html",
            questions=questions,
            set_name=set_name,
            exam_token=exam_token,
            duration_minutes=payload["duration_minutes"],
            registration_id=registration_id,
            registration=registration,
        )

    @app.route("/submit/<set_name>", methods=["POST"])
    def submit_exam(set_name):
        exam_token = request.form.get("exam_token", "")
        exam_payload = remove_exam_payload(exam_token)

        if exam_payload is None or exam_payload.get("set_name") != set_name:
            flash("Exam session expired or invalid. Please refresh and try again.")
            return redirect(url_for("exam", set_name=set_name))

        questions = exam_payload["questions"]
        candidate_name = request.form.get("candidate_name", "").strip() or "Unknown"
        candidate_email = request.form.get("candidate_email", "").strip().lower() or "unknown@example.com"
        team_name = request.form.get("team_name", "").strip()
        employee_id = request.form.get("employee_id", "").strip()

        registration = None
        if exam_payload.get("registration_id"):
            registration = get_registration(exam_payload.get("registration_id"))
            if registration:
                candidate_name = registration.get("candidate_name", candidate_name)
                candidate_email = registration.get("candidate_email", candidate_email)
                team_name = registration.get("team_name", team_name)
                employee_id = registration.get("employee_id", employee_id)
        responses_data = request.form.get("responses_data", "{}")
        try:
            answer_map = json.loads(responses_data)
        except json.JSONDecodeError:
            answer_map = {}

        cheat_count = int(request.form.get("cheat_count", "0") or 0)

        prior_attempts = get_results_for_candidate(candidate_email, set_name)
        attempt_number = len(prior_attempts) + 1
        prior_best = max((result.get("percentage", 0) for result in prior_attempts), default=None)

        result = build_scored_result(
            set_name=set_name,
            questions=questions,
            answer_map=answer_map if isinstance(answer_map, dict) else {},
            candidate_name=candidate_name,
            candidate_email=candidate_email,
            team_name=team_name,
            employee_id=employee_id,
            cheat_count=cheat_count,
            registration_id=exam_payload.get("registration_id", ""),
            duration_minutes=int(exam_payload.get("duration_minutes", 60) or 60),
            attempt_number=attempt_number,
            prior_best_percentage=prior_best,
        )
        score = result["score"]
        percentage = result["percentage"]

        if exam_payload.get("registration_id"):
            registrations = get_registrations()
            for item in registrations:
                if str(item.get("id")) == str(exam_payload.get("registration_id")):
                    item["attempt_count"] = item.get("attempt_count", 0) + 1
                    item["status"] = "completed"
                    item["last_completed_at"] = result["timestamp"]
                    item["last_score"] = score
                    item["last_total"] = result["total"]
                    item["last_percentage"] = percentage
                    current_best = item.get("best_percentage", None)
                    if current_best is None or percentage > float(current_best):
                        item["best_percentage"] = percentage
                        item["best_score"] = score
                    break
            save_registrations(registrations)

        safe_email = sanitize_filename(candidate_email)
        persist_result(result)

        if has_smtp_config():
            pdf_bytes = generate_result_pdf(result)
            pdf_name = f"result_{safe_email}_{set_name}.pdf"
            candidate_msg = Message(
                subject=f"SRE Assessment Results: {set_name.replace('_', ' ').title()}",
                recipients=[candidate_email],
                body=(
                    f"Hello {candidate_name},\n\n"
                    f"Your assessment for {set_name.replace('_', ' ').title()} is complete.\n"
                    f"Score: {result['score']}/{result['total']} ({result['percentage']}%)\n\n"
                    "Please find your detailed result attached as a PDF.\n\n"
                    "Thank you.\n"
                ),
            )
            candidate_msg.attach(pdf_name, "application/pdf", pdf_bytes)
            send_message_with_retries(candidate_msg)

        return render_template("result.html", result=result)

    @app.route("/register", methods=["GET", "POST"])
    def register_candidate():
        question_files = get_question_sets()
        if request.method == "POST":
            set_name = request.form.get("set_name", "").strip()
            candidate_name = request.form.get("candidate_name", "").strip()
            candidate_email = request.form.get("candidate_email", "").strip().lower()
            team_name = request.form.get("team_name", "").strip()
            employee_id = request.form.get("employee_id", "").strip()
            scheduled_for = request.form.get("scheduled_for", "").strip()
            duration_minutes = int(request.form.get("duration_minutes", "60") or 60)
            scheduled_for = normalize_registration_time(scheduled_for)

            if not set_name or set_name not in question_files:
                flash("Select a valid assessment set")
                return redirect(url_for("register_candidate"))
            if not candidate_email:
                flash("Please provide a valid email address")
                return redirect(url_for("register_candidate"))
            if not scheduled_for:
                flash("Please select an exam time slot")
                return redirect(url_for("register_candidate"))

            force_rebook = request.form.get("force_rebook", "0") == "1"
            if not force_rebook:
                existing_regs = [
                    registration
                    for registration in get_registrations()
                    if registration.get("candidate_email", "").lower() == candidate_email
                    and registration.get("set_name", "") == set_name
                    and registration.get("status", "") not in ("completed",)
                ]
                if existing_regs:
                    return render_template(
                        "register.html",
                        question_files=question_files,
                        already_registered=True,
                        existing_regs=existing_regs,
                        prefill={
                            "set_name": set_name,
                            "candidate_name": candidate_name,
                            "candidate_email": candidate_email,
                            "team_name": team_name,
                            "employee_id": employee_id,
                            "scheduled_for": request.form.get("scheduled_for", ""),
                            "duration_minutes": request.form.get("duration_minutes", "60"),
                        },
                    )

            registration_id = secrets.token_urlsafe(8)
            registration = {
                "id": registration_id,
                "candidate_name": candidate_name or "Unknown",
                "candidate_email": candidate_email,
                "team_name": team_name,
                "employee_id": employee_id,
                "set_name": set_name,
                "scheduled_for": scheduled_for,
                "duration_minutes": duration_minutes,
                "status": "registered",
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
            save_registrations(registrations)

            send_assessment_email(
                candidate_email,
                candidate_name or "Team Member",
                set_name,
                note=f"You are registered for the assessment scheduled for {scheduled_for or 'your selected time'}. A reminder and exam link will be sent before your slot.",
                team_name=team_name,
                employee_id=employee_id,
                include_link=False,
            )
            flash("Registration saved. A confirmation email has been queued.")
            return redirect(url_for("register_candidate"))

        return render_template("register.html", question_files=question_files)
