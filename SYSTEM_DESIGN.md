# Production Support & SRE Assessment Platform — System Architecture & Design

## 1. Executive Overview

The **Production Support & SRE Assessment System** is an enterprise-grade evaluation platform designed for interviewing external candidates and assessing internal production engineering teams. It measures real-world competencies across:
- **Incident Triage & Outage Diagnosis** (Live log analysis & triage steps)
- **Python Production Tooling & Automation** (Log parsing, memory profiling, HTTP health checks)
- **Splunk & Observability Analytics** (Log querying, error aggregation, regex field extraction)
- **Generative AI Prompting & Operations** (PIR template generation, stack trace analysis)
- **SRE & DevOps Core Engineering** (SLOs/SLAs, incident response, change control)

---

## 2. Directory & Component Architecture

```
c:\Users\Lenovo\SRE-Assessment\
├── app.py                          # Core Flask Application & Service Layer Wireup
├── SYSTEM_DESIGN.md                # System Architecture & High-Level Design (This document)
├── src/
│   ├── assessment/                 # Assessment Domain Logic
│   │   ├── __init__.py
│   │   ├── question_bank.py        # Question Set Loader & Shuffler
│   │   └── scoring.py              # Evaluator (MCQs & Keyword/AST Matchers)
│   ├── config/                     # Environment & Path Resolution Configuration
│   │   ├── __init__.py
│   │    load_mail_settings.py
│   │   └── runtime.py
│   ├── repositories/               # Data Repositories
│   │   ├── __init__.py
│   │   └── question_repository.py  # Repository pattern for JSON question pools
│   ├── services/                   # Business Services
│   │   ├── __init__.py
│   │   └── submission_service.py   # Exam Attempt Builder & Score Aggregator
│   └── web/
│       └── routes/                 # Blueprint Route Modularization
│           ├── admin_routes.py     # Admin Portal, Roster & Analytics
│           ├── assessment_routes.py# Candidate Registration & Exam Execution
│           └── lifecycle.py        # Background Monitoring Hooks
├── question_sets/                  # Assessment Question Pools (JSON)
│   ├── production_support.json     # 60-Question Production Support Assessment
│   ├── sre_technical.json          # SRE Technical Pool
│   └── interview_readiness.json    # Behavioral & System Readiness Pool
├── templates/                      # Jinja2 Corporate Exam Portal Templates
│   ├── layout.html                 # Master Glassmorphism Layout
│   ├── register.html               # Candidate Registration & Instant Exam Link Panel
│   ├── new_exam.html               # Production Support Corporate Assessment Console
│   ├── result.html                 # Score Breakdown & Section Performance View
│   └── dashboard.html              # Admin Control Dashboard
├── results/                        # JSON Persistent Result Records
├── tests/                          # Automated Pytest Suite
│   └── test_production_support_e2e.py # Full End-to-End Pipeline Integration Test
└── assessment_data.sqlite3         # SQLite Operational & State Store (WAL Mode)
```

---

## 3. Data Flow Architecture

```mermaid
sequenceDiagram
    autonumber
    actor Admin / Candidate
    participant FrontEnd as Web UI (Flask Jinja2)
    participant RouteLayer as Route Layer (assessment_routes)
    participant Repo as Question Repository
    participant SecurityGuard as Anti-Cheat Guard (JS/Session)
    participant ScoringEngine as Scoring Engine (scoring.py)
    participant Store as SQLite WAL & JSON Filesystem

    Admin / Candidate->>FrontEnd: Fill Candidate Registration Form
    FrontEnd->>RouteLayer: POST /register
    RouteLayer->>Store: Create Registration Record
    RouteLayer-->>FrontEnd: Return Immediate Exam Link + Trigger Email Notification
    Candidate->>RouteLayer: GET /exam/production_support?registration_id=X
    RouteLayer->>Repo: Fetch & Shuffle Question Pool (60 items)
    RouteLayer-->>FrontEnd: Hydrate Corporate Portal (new_exam.html)
    SecurityGuard->>FrontEnd: Enforce Fullscreen, Disable Copy/Paste, Monitor Tab Switch
    Candidate->>FrontEnd: Submit Answers (MCQs + Textareas)
    FrontEnd->>RouteLayer: POST /submit/production_support
    RouteLayer->>ScoringEngine: Evaluate Responses (MCQ + Keyword Ratio)
    ScoringEngine->>Store: Persist Results JSON & SQLite DB
    RouteLayer-->>FrontEnd: Display Scored Result Card & Generate PDF
```

---

## 4. Key Subsystem Specifications

### A. Instant Exam Link Subsystem
- **Goal**: Enable admins and self-registering candidates to get a functional, active exam link immediately upon registration without relying strictly on background email delivery.
- **Implementation**: The `/register` endpoint constructs a tokenized `exam_url` and returns it directly in the response payload to render an interactive "Copy Link" and "Launch Exam Now" card.

### B. Interactive Anti-Cheat Guard
- **Visibility Detection**: `visibilitychange` and `blur` events track when candidate switches windows or tabs.
- **Copy/Paste Block**: Listens to `copy`, `cut`, `paste`, and `contextmenu` events and invokes `e.preventDefault()`.
- **Strike Counter**: Increments `cheat_count` hidden field. Upon 3 violations, triggers an immediate alert and auto-submits the exam payload.

### C. Evaluation & Scoring Pipeline
- **MCQ Evaluation**: Exact matching against single or alternate correct choices.
- **Textual / Coding Evaluation**: Keyword & token subset matching via `_tokens(text)` normalized string analysis. Returns weighted sectional percentages for `core_sre`, `scenario_response`, `coding`, `splunk_query`, and `genai_prompting`.

---

## 5. Security & Reliability Principles
1. **Thread-Safe Storage**: SQLite engine wrapped with `threading.RLock()` and WAL journal mode.
2. **Atomic Backups**: System maintains rolling JSON backups in `backups/` to recover from hardware interruptions.
3. **Session Tokens**: Unique URL-safe tokens ensure exam sessions cannot be replayed or submitted out of sequence.
