# Getting Started

**Author: Chong Kiat Lim**

This guide walks you through installing, configuring, and launching the Job Application AI Agent for the first time.

## System Requirements

| Requirement | Details |
|-------------|---------|
| Python | **3.11.x** (3.14 is not supported — `python-jobspy` requires `numpy==1.26.3` which has no 3.14 wheels) |
| OS | Windows 10/11 recommended (Task Scheduler integration). Core features work on macOS/Linux. |
| Disk space | ~500 MB for dependencies (PyQt6 + WebEngine are large) |
| API key | OpenAI API key required for AI features (cover letters, ATS optimization, job match scoring) |

## Step 1 — Install Python 3.11

If you don't already have Python 3.11 installed:

- **Windows**: Download from [python.org/downloads](https://www.python.org/downloads/release/python-3119/) or install via `winget install Python.Python.3.11`
- Verify: `py -3.11 --version` should print `Python 3.11.x`

## Step 2 — Clone and Set Up

```bash
# Clone the repository
git clone <repo-url>
cd job-application-ai-agents

# Create virtual environment with Python 3.11
py -3.11 -m venv .job_application_venv

# Activate (PowerShell)
.\.job_application_venv\Scripts\Activate.ps1

# Activate (CMD)
.job_application_venv\Scripts\activate.bat

# Activate (bash/macOS/Linux)
source .job_application_venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
```

> **Note:** The install takes several minutes because PyQt6-Qt6 (~78 MB) and PyQt6-WebEngine-Qt6 (~133 MB) are large packages.

## Step 3 — Configure API Keys

You have two options:

### Option A: Environment file (recommended)

```bash
copy config\.env.template config\.env
```

Edit `config/.env`:

```ini
# Required for AI features
OPENAI_API_KEY=sk-proj-...

# Optional — JSearch: aggregates Google Jobs (LinkedIn, Indeed, Glassdoor, company pages)
# Free: 200 requests/month at https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch
# IMPORTANT: You must Subscribe to the API (even free plan) at the pricing page
JSEARCH_API_KEY=

# Optional — Adzuna: job search across 20+ countries (SG, MY, US, DE — not CN/TW)
# Free: unlimited non-commercial use at https://developer.adzuna.com/
ADZUNA_APP_ID=
ADZUNA_APP_KEY=
```

> **LinkedIn, Indeed, Glassdoor, Google Jobs, and ZipRecruiter** are scraped from public job listings via `python-jobspy` — **no credentials or API keys needed**.

### Option B: In-app Settings dialog

Launch the app first, then go to **File → Settings** (`Ctrl+,`) and enter your keys in the **API Keys** tab. Settings are saved to `settings.json`.

> Environment variables in `config/.env` override values in `settings.json`.

## Step 4 — Launch the Application

```bash
python main.py
```

On first launch, the app will:

1. Create required directories (`data/`, `data/resumes/`, `data/templates/`, `data/applications/`, `user_scrapers/`)
2. Initialize the SQLite database (`job_search.db`)
3. Create four default resume categories:
   - Autonomous Driving
   - AI/ML Applications
   - Data Analytics/Science
   - Geospatial/Map Data
4. Open the main window with six tabs: Pipeline, Job Search, Resumes, Cover Letters, Tracking, and Reports

## Step 5 — First-Time Setup Checklist

After launch, complete these setup steps:

### 1. Verify API keys

Open **File → Settings → API Keys** and confirm your OpenAI key is loaded. Test by going to the Resumes tab and clicking "Analyze Match" on any resume.

### 2. Import your resumes

Go to the **Resumes** tab:

1. Select a category from the left panel (or create a new one)
2. Click **📁 Import .docx/.pdf**
3. Browse to your resume file — the app copies it to `data/resumes/` and extracts the text
4. Click **Set as Default** to mark your primary resume for that category

### 3. Configure search keywords

Open **File → Settings → Search** tab:

- Each resume category has its own keyword list (one keyword per line)
- These are used when you select a category in the Job Search tab
- Add or remove keywords to match your target roles

### 4. Run your first search

Go to the **Job Search** tab:

1. Type keywords in the search box (or select a category to auto-fill)
2. Check the locations you want to search
3. Check the job sources to use
4. Click **🔍 Search Now**

Results appear in real-time as they're found. Click any row to view the full job description.

### 5. Save interesting jobs

Select a job in the results table and click **💾 Save to Tracking** to add it to your pipeline.

## Directory Layout After First Run

```
job-application-ai-agents/
├── config/
│   └── .env                # Your API keys (git-ignored)
├── settings.json           # Saved settings (git-ignored)
├── job_search.db           # SQLite database (git-ignored)
├── data/
│   ├── app.log             # Application log
│   ├── resumes/            # Imported resume files
│   ├── templates/          # Cover letter templates
│   └── applications/       # Organized application folders
│       └── Google/
│           └── SWE_California/
│               ├── job_description.txt
│               ├── cover_letter.docx
│               ├── cover_letter.pdf
│               ├── resume_original.docx
│               ├── resume_original.pdf
│               ├── resume_ats_optimized.docx
│               └── resume_ats_optimized.pdf
└── user_scrapers/          # Custom Python scraper scripts
```

## Next Steps

- [Configuration Guide](configuration.md) — detailed settings reference
- [Features Guide](features.md) — how to use each tab
- [Custom Scrapers](custom-scrapers.md) — add your own job board scrapers
- [Resume & Templates](resume-templates.md) — ATS optimization and cover letter templates
