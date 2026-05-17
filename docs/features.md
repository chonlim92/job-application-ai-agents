# Features Guide

**Author: Chong Kiat Lim**

The application has six main tabs, each serving a different part of the job application workflow.

---

## Tab 1: Pipeline

The automated pipeline combines search, scoring, and document generation into a single workflow.

### Controls

| Control | Description |
|---------|-------------|
| **Resume** | Select which resume to use for scoring and cover letter generation |
| **Keywords** | Override search keywords (leave blank to use category defaults) |
| **Score Threshold** | Minimum AI match score (0–100) for a job to proceed to document generation |
| **Template** | Cover letter template dropdown. Loads `.docx` files from `data/templates/`. Shows "Default (no template)" if none exist. |
| **Locations** | Checkboxes for target locations |
| **Sources** | Job source checkboxes (LinkedIn, Indeed, Google, etc.) |

### Workflow

1. Click **▶ Run Full Pipeline** to:
   - Search all selected sources/locations for jobs
   - Skip jobs that already have an application record or folder
   - Score each new job against your selected resume using GPT-4o
   - For jobs above the score threshold: generate a cover letter and ATS-optimized resume
   - Save everything to organized application folders

2. Or click **▶ Run on Existing Jobs** to skip the search step and process jobs already in the database.

### Results

Results appear in a table showing title, company, score, and status. A dark-themed log browser at the bottom shows real-time progress.

---

## Tab 2: Job Search

The primary interface for discovering new job opportunities across multiple sources.

### Search Controls

| Control | Description |
|---------|-------------|
| **Keywords** | Free-text search query. Press Enter to search. |
| **Category** | Select a resume category to auto-fill keywords from Settings, or choose "All Categories" for manual input. |
| **Locations** | Checkboxes for each target location (Singapore, China, Taiwan, Malaysia, US, Germany). Check the ones you want to search. All are checked by default. |
| **Sources** | Checkboxes for job sources. LinkedIn, Indeed, and Google are checked by default. |
| **Hide citizen/PR-only jobs** | When checked (default), automatically filters out jobs that explicitly require citizenship or permanent residency. |

### Available Sources

| Source | Authentication | Coverage |
|--------|---------------|----------|
| **LinkedIn** | None (public via python-jobspy) | Global, best for professional roles |
| **Indeed** | None (via python-jobspy) | Global |
| **Glassdoor** | None (via python-jobspy) | Global |
| **Google Jobs** | None (via python-jobspy) | Global aggregator |
| **ZipRecruiter** | None (via python-jobspy) | Primarily US |
| **JSearch** | RapidAPI key (must subscribe) | Global aggregator (200 free/month) |
| **Adzuna** | App ID + API key | 20+ countries (not CN/TW) |
| **Greenhouse/Lever** | None (public APIs) | Company-specific boards |
| **Custom** | User-configured | Any website |

> **Note:** LinkedIn, Indeed, Glassdoor, Google Jobs, and ZipRecruiter all use `python-jobspy` to scrape public job listings. No login credentials or API keys are required for any of these sources.

### Results Table

Results appear in real-time as they're found. The table shows:

- **Title** — job title
- **Company** — employer name
- **Location** — city/country
- **Source** — which scraper found it
- **Salary** — extracted salary range (if available)
- **Visa** — ✅ (sponsor available), ❌ (citizen/PR only), 🟡 (unclear)
- **Score** — AI match score (if analyzed)
- **Date** — when the job was found

Click any row to view the full job description in the detail panel on the right. The detail panel shows title, company, location, source, salary, visa status, and a clickable URL.

### Filtering and Sorting

- Type in the **Filter results** box below the table to live-filter by any text
- Click any column header to sort ascending/descending
- Use **Load from DB** to reload previously found jobs from the database

### Saving Jobs

Select a job and click **💾 Save to Tracking** to add it to your application pipeline (starts at "saved" status).

### Deduplication

Jobs are deduplicated by URL. If a job has already been saved in the database (from any previous search), it won't appear as a new result.

---

## Tab 3: Resumes

Manage multiple resume versions organized by category.

### Categories (Left Panel)

- View the list of resume categories
- Click **+ Add Category** to create a new one (enter name + description)
- Select a category to see its resumes
- Click **Delete** to remove a category (removes the category only, not the files)

### Resume Files (Left Panel)

- Click **📁 Import .docx/.pdf** to import a resume file
  - The file is copied to `data/resumes/` and its text is extracted
  - Supported formats: `.docx` and `.pdf`
- Select a resume to preview its extracted text on the right
- Click **Set as Default** to mark a resume as the primary one for that category (shown with ⭐)
- Click **Delete** to remove a resume entry

### Job Match Analysis (Right Panel)

1. Select a resume from the left panel
2. Paste a job description into the text field
3. Click **🤖 Analyze Match**

The AI analysis returns:
- **Match score** (0–100%)
- **Matching skills** — what your resume already covers
- **Missing skills** — gaps you might want to address
- **Summary** — narrative assessment

### ATS Resume Generation

1. With a resume selected and a JD pasted, click **📝 Generate ATS Version**
2. The app:
   - Extracts ATS-critical keywords from the JD
   - Produces an optimized resume text that naturally incorporates those keywords
   - Saves both `.docx` and `.pdf` versions
   - Calculates an ATS friendliness score (0–100)

See [Resume & Templates](resume-templates.md) for details on the ATS scoring criteria.

---

## Tab 4: Cover Letters

Generate, edit, and export AI-powered cover letters tailored to specific jobs.

### Workflow

1. **Select a job** from the dropdown — this loads the job description automatically. Only jobs you've saved to tracking appear here.

2. **Select a resume** — the app recommends a category based on the job description. Pick the resume version you want the cover letter to reference.

3. **Select a template** (optional) — choose "Default Template" for a clean format, or import a custom `.docx` template with `{{PLACEHOLDER}}` variables.

4. **Click 🤖 Generate Cover Letter** — GPT-4o generates 3–4 paragraphs (under 400 words) that:
   - Match your actual skills and experience to the role
   - Use original language (never copies JD text)
   - Include ATS-friendly keywords naturally
   - Avoid fabricating experiences not in your resume

5. **Edit the output** — the generated text appears in an editable text area. Revise as needed.

6. **Export:**
   - **💾 Save as .docx** — standalone Word document
   - **📄 Save as .pdf** — standalone PDF
   - **📁 Save to Application Folder** — creates the full folder structure and saves both formats plus records it in the database

### Cover Letter Template Placeholders

If you use a custom `.docx` template, the following placeholders are replaced:

| Placeholder | Replaced With |
|-------------|--------------|
| `{{COMPANY_NAME}}` | Company name from the job |
| `{{POSITION}}` | Job title |
| `{{LOCATION}}` | Job location |
| `{{DATE}}` | Current date (e.g., "May 16, 2026") |
| `{{BODY}}` | The generated cover letter text |

See [Resume & Templates](resume-templates.md) for template creation details.

---

## Tab 5: Application Tracking

Track the status of all your applications through a 12-stage pipeline.

### Applications Table

| Column | Description |
|--------|-------------|
| Title | Job title |
| Company | Employer |
| Location | City/country |
| Status | Current pipeline stage (color-coded background) |
| Salary | Extracted salary range |
| Visa | ✅ sponsor / ❌ citizen-only / 🟡 unclear |
| Applied Date | When the application was created |
| Last Updated | Most recent status change |

### Filtering

Use the **Status filter** dropdown to show only applications at a specific stage (e.g., show only "interview_1" or "offer"). The stats bar shows counts: Total, Active, Rejected.

### Updating Status

1. Select an application in the table
2. Choose a new status from the **New Status** dropdown
3. Optionally add notes (e.g., "Phone screen scheduled for Monday")
4. Click **✅ Update Status**

Every status change is logged in the **Status History** table below, showing From → To transitions with timestamps and notes.

### Application Folders

Click **📁 Open Application Folder** to open the application's folder in Windows Explorer:

```
data/applications/{Company}/{Position}_{Location}/
├── job_description.txt
├── cover_letter.docx
├── cover_letter.pdf
├── resume_original.docx
├── resume_original.pdf
├── resume_ats_optimized.docx
└── resume_ats_optimized.pdf
```

---

## Tab 6: Reports

Interactive visualizations and daily summaries of your job search activity.

### Chart Types

| Chart | Description |
|-------|-------------|
| **Application Funnel (Sankey)** | Flow diagram showing how applications move between statuses. Width of each flow represents volume. |
| **Status Distribution (Pie)** | Breakdown of current application statuses. |
| **Applications Over Time (Bar)** | Timeline of when applications were created, grouped by date. |
| **Jobs by Country (Bar)** | Distribution of found jobs across target countries. |
| **Jobs by Source (Bar)** | Which scrapers are producing the most results. |

Charts are rendered using **Plotly** in an embedded web view. They are interactive — hover for tooltips, zoom, pan, and export as PNG.

### Daily Report

Click **📝 Generate Daily Report** to:
1. Count new jobs found since the last report
2. Snapshot current application statistics
3. Save the report to the database

The **New Jobs Found** table shows jobs discovered on the selected date.

### Summary Statistics

Always-visible bar at the bottom showing five metrics:

- **Total Jobs** — all jobs in the database
- **Total Applications** — jobs you've actively applied to
- **Active** — applications not in a terminal state (rejected/withdrawn/ghosted/declined)
- **Rejected** — applications with rejected status
- **Response Rate** — percentage of applications that progressed beyond "applied"

---

## Visa Detection

The app automatically analyzes job descriptions for visa/work authorization requirements.

### How It Works

1. **Pattern matching** (fast, runs on every job):
   - Checks for visa-sponsoring phrases (e.g., "visa sponsorship available", "relocation support")
   - Checks for citizen/PR-only phrases (e.g., "must be a citizen", "no visa sponsorship")

2. **Malaysian citizen special handling**:
   - Jobs in Malaysia: automatically marked as visa-friendly (no flag needed)
   - Jobs elsewhere with citizen/PR requirements: auto-excluded by default

3. **GPT fallback** (optional, for ambiguous cases):
   - When pattern matching can't determine visa status, GPT can analyze the JD

### Visa Icons

| Icon | Meaning |
|------|---------|
| ✅ | Visa sponsorship indicated or home country |
| ❌ | Citizen/PR only — auto-excluded if enabled |
| 🟡 | No explicit visa information found |
