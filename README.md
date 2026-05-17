# Job Application AI Agent

**Author: Chong Kiat Lim**

A PyQt6 desktop application that automates job searching, resume management, cover letter generation, and application tracking — powered by OpenAI GPT-4o.

## Key Features

- **Multi-source job search** — LinkedIn (public), Indeed, Glassdoor, Google Jobs, ZipRecruiter, JSearch, Adzuna, Greenhouse/Lever boards, and user-configurable custom scrapers
- **Visa/work authorization detection** — auto-flags citizen/PR-only postings and visa-sponsoring roles
- **ATS-optimized resume generation** — extracts keywords from job descriptions and produces a tailored resume variant, styled to match your original resume's fonts
- **AI cover letters** — GPT-generated cover letters that match your experience to the job, styled to match your resume's font family
- **Application tracking** — 12-stage pipeline from "saved" to "accepted" with status history
- **Interactive reports** — Sankey diagrams, pie charts, timeline bars, and daily summaries via Plotly
- **Structured folders** — auto-creates `{Company}/{Position}_{Location}/` with JD, cover letter, and both resume versions
- **Automated pipeline** — one-click workflow: search → score → generate cover letter & ATS resume for matching jobs (with duplicate detection and configurable date window)
- **Scheduled searches** — in-app scheduler (APScheduler) or Windows Task Scheduler for background runs

## Quick Start

### Prerequisites

- **Python 3.11** (required — Python 3.14 is not supported due to dependency constraints)
- **Windows 10/11** (for Task Scheduler integration; core features work cross-platform)
- An **OpenAI API key** (for AI features)

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd job-application-ai-agents

# Create a virtual environment with Python 3.11
py -3.11 -m venv .job_application_venv

# Activate it
.\.job_application_venv\Scripts\Activate.ps1   # PowerShell
# or
.job_application_venv\Scripts\activate.bat      # CMD

# Install dependencies
pip install -r requirements.txt
```

### Configuration

```bash
# Copy the environment template
copy config\.env.template config\.env
```

Edit `config/.env` with your API keys:

```ini
OPENAI_API_KEY=sk-...
JSEARCH_API_KEY=your-rapidapi-key
ADZUNA_APP_ID=your-app-id
ADZUNA_APP_KEY=your-api-key
```

| Key | Source | Free Tier | What it does |
|-----|--------|-----------|-------------|
| `OPENAI_API_KEY` | [platform.openai.com](https://platform.openai.com/api-keys) | Pay-as-you-go (~$0.01–0.05/operation) | Cover letter generation, job match scoring, ATS optimization, visa analysis |
| `JSEARCH_API_KEY` | [RapidAPI – JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) | 200 requests/month, no credit card | Aggregates jobs from Google Jobs (LinkedIn, Indeed, Glassdoor, company pages) |
| `ADZUNA_APP_ID/KEY` | [developer.adzuna.com](https://developer.adzuna.com/) | Unlimited (non-commercial) | Job search across 20+ countries (SG, MY, US, DE, UK — not CN/TW) |

> **Note:** LinkedIn, Indeed, Glassdoor, Google Jobs, and ZipRecruiter are scraped via `python-jobspy` from public job listings — **no API keys or login credentials required**.

> **JSearch:** You must **subscribe** to the JSearch API on RapidAPI (even the free Basic plan) before your API key will work. Just having an API key is not enough — visit the [JSearch pricing page](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch/pricing) and click Subscribe.

All keys except OpenAI are **optional**. LinkedIn does **not** require any credentials. Configure everything via the in-app **Settings** dialog (`Ctrl+,`).

### Launch

```bash
python main.py
```

## Documentation

| Guide | Description |
|-------|-------------|
| [Getting Started](docs/getting-started.md) | Installation, first launch, and initial setup walkthrough |
| [Configuration](docs/configuration.md) | API keys, LinkedIn safety settings, search preferences, scheduling |
| [Features Guide](docs/features.md) | Detailed guide for each tab: search, resumes, cover letters, tracking, reports |
| [Custom Scrapers](docs/custom-scrapers.md) | How to add your own job board scrapers (CSS selectors or Python scripts) |
| [Resume & Templates](docs/resume-templates.md) | Resume categories, ATS optimization, cover letter templates |
| [Troubleshooting](docs/troubleshooting.md) | Common issues and solutions |

## Project Structure

```
job-application-ai-agents/
├── main.py                    # Application entry point
├── config.py                  # Settings, paths, constants
├── requirements.txt           # Python dependencies
├── config/
│   └── .env.template          # Environment variable template
├── database/
│   ├── models.py              # SQLite schema (WAL mode)
│   └── queries.py             # Parameterized CRUD operations
├── services/
│   ├── openai_service.py      # GPT-4o wrapper (scoring, generation, ATS)
│   ├── ats_service.py         # ATS keyword injection & resume optimization
│   ├── visa_service.py        # Visa requirement detection
│   ├── job_search_service.py  # Search orchestrator (QThread)
│   ├── pipeline_service.py    # Automated pipeline (search → score → generate)
│   ├── folder_service.py      # Application folder structure
│   ├── pdf_service.py         # PDF read/write (PyMuPDF, reportlab)
│   ├── docx_service.py        # Word document handling
│   ├── scheduler_service.py   # APScheduler + Windows Task Scheduler
│   └── scrapers/
│       ├── base_scraper.py    # Abstract base class + JobResult
│       ├── jobspy_scraper.py  # LinkedIn, Indeed, Glassdoor, Google, ZipRecruiter (public)
│       ├── jsearch_scraper.py
│       ├── adzuna_scraper.py
│       ├── greenhouse_scraper.py  # Greenhouse + Lever boards
│       └── custom_scraper.py  # User-configurable scrapers
├── ui/
│   ├── main_window.py         # Main window with 6 tabs
│   ├── widgets/
│   │   └── log_panel.py       # Collapsible log viewer panel
│   ├── dialogs/
│   │   └── settings_dialog.py # 5-tab settings dialog
│   └── tabs/
│       ├── pipeline_tab.py    # Automated pipeline UI
│       ├── job_search_tab.py
│       ├── resume_tab.py
│       ├── cover_letter_tab.py
│       ├── tracking_tab.py
│       └── reports_tab.py
├── scripts/
│   └── background_search.py   # Headless search for scheduled runs
├── data/                       # Created at runtime
│   ├── resumes/
│   ├── templates/
│   └── applications/
└── user_scrapers/              # Custom Python scraper scripts
```

## Technology Stack

| Component | Technology |
|-----------|-----------|
| GUI | PyQt6 with QWebEngineView |
| AI | OpenAI GPT-4o |
| Database | SQLite (WAL mode) |
| Job Search | python-jobspy (LinkedIn, Indeed, Glassdoor, Google, ZipRecruiter), JSearch, Adzuna, Greenhouse/Lever APIs |
| Documents | python-docx, PyMuPDF, reportlab |
| Charts | Plotly (embedded HTML) |
| Scheduling | APScheduler + Windows Task Scheduler |

## License

This project is for personal use.
