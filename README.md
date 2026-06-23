# AutoApply AI

Autonomous job application agent that finds relevant jobs, evaluates them against your resume, and prepares personalized applications — while keeping you in full control.

## Features

- **Smart Resume Parser** — Extracts structured profiles from PDF/DOCX/TXT
- **Job Analyzer** — Scrapes job postings with JSON-LD, Open Graph, and meta tag extraction
- **5-Dimension Matching** — Weighted scoring (Skills 40%, Experience 25%, Education 15%, Projects 10%, Tech 10%)
- **Content Generator** — ATS-friendly cover letters, structured emails, personalized form answers
- **Application Tracker** — SQLite database with status workflow and duplicate prevention
- **Job Scanner** — Multi-site career page crawler
- **Daily Reports** — Summary statistics and top opportunities
- **Web Dashboard** — Premium dark-mode UI with glassmorphism design

## Project Structure

```
Aijobapply/
├── app/                        # Backend Python package
│   ├── __init__.py             # Package init
│   ├── config.py               # Configuration & constants
│   ├── resume_parser.py        # Resume extraction
│   ├── job_analyzer.py         # Job posting analysis
│   ├── job_scanner.py          # Multi-site crawler
│   ├── matcher.py              # 5-dimension matching engine
│   ├── content_generator.py    # Cover letters, emails, answers
│   ├── email_drafter.py        # Email draft builder
│   ├── form_filler.py          # Form auto-fill payload
│   ├── history_manager.py      # SQLite application tracker
│   ├── scheduler.py            # Workflow orchestrator
│   ├── report_generator.py     # Daily summary reports
│   └── routes.py               # Flask REST API (14 endpoints)
│
├── static/
│   ├── css/style.css           # Dark-mode design system
│   └── js/app.js               # Dashboard interactivity
│
├── templates/
│   └── index.html              # Single-page dashboard
│
├── main.py                     # Entry point (web + CLI)
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── .gitignore                  # Git ignore rules
└── README.md                   # This file
```

## Quick Start

```bash
# Clone the repo
git clone https://github.com/your-username/Aijobapply.git
cd Aijobapply

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env

# Run the dashboard (default)
python main.py
```

The dashboard opens at **http://127.0.0.1:5000**.

## CLI Mode

```bash
# Analyze a job
python main.py --mode analyze --resume resume.pdf --job "https://company.com/jobs/123"

# Generate drafts
python main.py --mode draft --resume resume.pdf --job "https://company.com/jobs/123"

# Prepare form payload
python main.py --mode form --resume resume.pdf --job "https://company.com/jobs/123"
```

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Dashboard |
| `/api/resume/upload` | POST | Upload & parse resume |
| `/api/resume/profile` | GET | Get parsed profile |
| `/api/jobs/analyze` | POST | Analyze single job |
| `/api/jobs/scan` | POST | Scan multiple websites |
| `/api/applications` | GET | All tracked applications |
| `/api/applications/<id>` | GET | Application details |
| `/api/applications/<id>/status` | PUT | Update status |
| `/api/applications/<id>/draft` | GET | Email draft & cover letter |
| `/api/report/daily` | GET | Daily summary report |
| `/api/report/stats` | GET | Dashboard statistics |

## Tech Stack

- **Backend**: Python, Flask, SQLite, BeautifulSoup, Selenium
- **Frontend**: HTML, CSS, JavaScript
- **Design**: Dark-mode, glassmorphism, Inter font, gradient accents

## Safety Rules

- Never submits applications automatically
- Always requires user approval before sending
- Never fabricates skills or experience
- All content sourced strictly from resume data
- Never bypasses CAPTCHA or anti-bot measures

## Contributing

Looking for collaborators! If you want to help improve this tool, open an issue or submit a PR.

## License

MIT
