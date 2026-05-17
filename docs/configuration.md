# Configuration Guide

**Author: Chong Kiat Lim**

All settings can be configured via the **Settings dialog** (`File → Settings` or `Ctrl+,`) or through environment variables in a `config/.env` file.

## Settings Priority

1. **Environment variables** (`config/.env` file) — highest priority, overrides everything
2. **`settings.json`** — saved via the Settings dialog
3. **Default values** — built-in fallbacks

## API Keys

### OpenAI (required for AI features)

| Setting | Env Var | Description |
|---------|---------|-------------|
| API Key | `OPENAI_API_KEY` | Your OpenAI API key (starts with `sk-`) |

Used for: cover letter generation, job match scoring, ATS keyword extraction, resume optimization, visa requirement analysis (ambiguous cases).

The app uses the `gpt-4o` model. Typical costs per operation:
- Job match scoring: ~$0.01–0.02
- Cover letter generation: ~$0.02–0.04
- ATS keyword extraction: ~$0.01
- Resume optimization: ~$0.03–0.05

### JSearch (optional)

| Setting | Env Var | Description |
|---------|---------|-------------|
| API Key | `JSEARCH_API_KEY` | RapidAPI key for JSearch |

JSearch is a job search API that aggregates listings from **Google Jobs**, which itself pulls from LinkedIn, Indeed, Glassdoor, and company career pages. It provides broad global coverage in a single source.

**How to get a key:**
1. Go to [rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch)
2. Sign up / log in to RapidAPI
3. **Subscribe** to the **Basic (Free)** plan — **200 requests/month**, no credit card required
4. Copy your `X-RapidAPI-Key` from the API playground

> **Important:** You must click **Subscribe** on the [JSearch pricing page](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch/pricing) even for the free plan. Simply having a RapidAPI key is not enough — without subscribing you will get a `403 "You are not subscribed to this API"` error.

### Adzuna (optional)

| Setting | Env Var | Description |
|---------|---------|-------------|
| App ID | `ADZUNA_APP_ID` | Adzuna application ID |
| API Key | `ADZUNA_APP_KEY` | Adzuna API key |

Adzuna is a job search engine covering **20+ countries** including Singapore, Malaysia, US, Germany, and UK. It does **not** cover China or Taiwan. Useful for broadening search coverage alongside LinkedIn and JSearch.

**How to get a key:**
1. Go to [developer.adzuna.com](https://developer.adzuna.com/)
2. Register for a free account
3. Copy your **App ID** and **App Key** from the dashboard
4. Free tier: **unlimited requests** (non-commercial use only)

## LinkedIn

LinkedIn job search uses **python-jobspy** to scrape LinkedIn's public job listings page. This approach:

- **Does not require any LinkedIn credentials** (no email/password)
- **Does not log in** to any LinkedIn account
- **Carries no risk** of account flagging or banning
- Works the same as browsing LinkedIn job search in an incognito browser

LinkedIn is enabled by default as a source checkbox in the Job Search and Pipeline tabs. No configuration is needed.

> **Note:** The `LINKEDIN_EMAIL`, `LINKEDIN_PASSWORD`, and LinkedIn safety settings in the Settings dialog are **legacy** and no longer used for job searching. They remain available for potential future features but are not required.

## Search Settings

### Keywords per Category

Each resume category has its own set of search keywords. In the Settings dialog, the **Search** tab shows a sub-tab for each category with a text area — enter one keyword/phrase per line.

**Default keywords:**

| Category | Keywords |
|----------|----------|
| Autonomous Driving | autonomous driving engineer, ADAS engineer, self-driving car, sensor fusion engineer, path planning engineer, autonomous vehicle |
| AI/ML Applications | machine learning engineer, AI engineer, deep learning engineer, NLP engineer, computer vision engineer |
| Data Analytics/Science | data scientist, data analyst, data engineer, business intelligence |
| Geospatial/Map Data | GIS analyst, geospatial engineer, map data engineer, HD map engineer, location intelligence |

When you select a category in the Job Search tab, these keywords are automatically used.

### Excluded Companies

Enter company names (one per line) that you want to skip in search results. Useful for filtering out companies you've already rejected or current employers.

### Proxy

Enter a proxy URL (e.g., `http://proxy:port`) if you need to route scraper traffic through a proxy server.

## Scheduling

| Setting | Default | Description |
|---------|---------|-------------|
| Enable scheduled search | Off | Toggle automatic periodic searches |
| Search interval | 4 hours | How often to run searches (1–24 hours) |

### In-App Scheduler

When enabled, the app uses APScheduler to run searches at the configured interval while the app is running. Searches use your saved search queries from the database.

### Windows Task Scheduler (Background)

For searches that run even when the app is closed, register a Windows Task Scheduler task. This runs `scripts/background_search.py` headless using the same Python interpreter and settings.

The task is named `JobApplicationAI_DailySearch` and can be managed via:
- Windows Task Scheduler GUI
- Command line: `schtasks /query /tn JobApplicationAI_DailySearch`

## Target Locations

The following locations are pre-configured with visa requirement flags:

| Location | Code | Visa Needed | Notes |
|----------|------|-------------|-------|
| Singapore | SG | Yes | Employment Pass required |
| China | CN | Yes | Cities: Beijing, Shanghai |
| Taiwan | TW | Yes | Work permit required |
| Malaysia | MY | No | User's home country (Malaysian citizen) |
| United States | US | Yes | Cities: California |
| Germany | DE | No | EU Blue Card / existing work permit |

Jobs in Malaysia are never flagged for visa issues. Jobs in other countries that explicitly require citizenship or PR status are auto-excluded (unless you uncheck "Hide citizen/PR-only jobs").

## Application Status Pipeline

The tracking system uses a 12-stage pipeline:

| Status | Color | Description |
|--------|-------|-------------|
| `saved` | 🔵 Light blue | Job saved for later |
| `applied` | 🟢 Green | Application submitted |
| `screening` | 🟡 Yellow | Under initial review |
| `interview_1` | 🟠 Orange | First interview |
| `interview_2` | 🟠 Coral | Second interview |
| `interview_3` | 🟣 Purple | Third interview |
| `offer` | 🟢 Teal | Offer received |
| `accepted` | 🟢 Green | Offer accepted |
| `rejected` | 🔴 Red | Rejected by company |
| `withdrawn` | ⚪ Grey | Withdrawn by you |
| `ghosted` | ⚪ Light grey | No response after >2 weeks |
| `declined` | 🟤 Brown | You declined the offer |

Every status change is recorded in `status_history` with timestamps and notes, which feeds the Sankey diagram in the Reports tab.

## Files and Storage

| Path | Purpose |
|------|---------|
| `settings.json` | Persisted settings (API keys except LinkedIn password) |
| `job_search.db` | SQLite database (WAL mode, foreign keys enabled) |
| `data/app.log` | Application log file |
| `data/resumes/` | Imported resume files (.docx, .pdf) |
| `data/templates/` | Cover letter .docx templates |
| `data/applications/` | Organized application folders |
| `user_scrapers/` | Custom Python scraper scripts |

All runtime data directories are created automatically on first launch.
