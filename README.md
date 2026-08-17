# SRE Assessment Framework

Production-ready SRE interview assessment application for objective and practical skill validation.

## Features

- Admin-managed question set uploads with schema validation
- Scheduled registrations, reminder notifications, and manual link fallback
- Forward-only exam experience with timed submissions
- Weighted scoring across multiple interview skill sections
- Candidate history, attempt stats, and downloadable reports
- SQLite primary persistence with JSON snapshots/backups for resilience

## Project Structure

- `app.py` - application bootstrap, persistence, and service wiring
- `wsgi.py` - production WSGI entrypoint
- `src/config/` - runtime path and mail configuration bootstrap
- `src/assessment/` - interview schema normalization and scoring engine
- `src/repositories/` - question set repository layer
- `src/services/` - assessment result construction and domain services
- `src/web/routes/lifecycle.py` - request lifecycle hooks
- `src/web/routes/assessment_routes.py` - candidate exam and submission routes
- `src/web/routes/admin_routes.py` - admin dashboard, reports, notifications, and upload routes
- `question_sets/` - uploaded and sample question sets
- `templates/` - candidate/admin UI templates
- `tests/` - end-to-end and scheduler tests
- `results/`, `email_debug/`, `backups/` - runtime artifacts

## Setup

1. Create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Run locally:

```powershell
python app.py
```

4. Open `http://127.0.0.1:5000` in your browser.

## Production Run

Use Waitress as the production WSGI server:

```powershell
python -m waitress --host=0.0.0.0 --port=5000 wsgi:app
```

## Interview Question Format

Upload a JSON array. Supported question types:

- `mcq`
- `scenario`
- `coding`
- `splunk`
- `production_support`
- `genai_prompt`

Sample mixed-format question:

```json
[
  {
    "id": "scenario-1",
    "type": "scenario",
    "question": "Production API latency doubled after release. Describe your first 5 triage steps.",
    "expected_keywords": ["rollback", "customer impact", "logs", "metrics", "communication"],
    "min_keyword_matches": 3,
    "weight": 3
  }
]
```

For `mcq`, include `options` and `answer`.
For response-based questions, include `expected_keywords` and optional `min_keyword_matches`.

## Running Tests

```powershell
py -3.12 -m pytest tests/ -q
```

## Starter Interview Set

Use `question_sets/interview_readiness.json` as a baseline for scenario, coding, Splunk, and GenAI prompt evaluation.
