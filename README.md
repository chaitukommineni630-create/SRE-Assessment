# SRE Assessment Framework

A minimal Python monolithic exam application for SRE process and technical assessment.

## Features

- Upload question sets in JSON format
- Take exams via unique URL per set
- Anti-cheating browser protections (tab switch, copy/paste, right-click disabled)
- Store results per attempt with percentage and understanding level
- Download all results as a zip archive
- Placeholder follow-up email integration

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

## Question set format

Upload a JSON file with an array of questions:

```json
[
  {
    "id": 1,
    "question": "What does SRE stand for?",
    "options": ["Site Reliability Engineering", "System Reliability Engineering"],
    "answer": "Site Reliability Engineering"
  }
]
```

## Next steps

- Add authentication/email exam link generation
- Integrate real email follow-up for non-attempted users
- Harden cheating detection/reporting for desktop/mobile browsers
- Deploy to cloud once local tests pass
