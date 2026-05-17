# Troubleshooting

**Author: Chong Kiat Lim**

## Installation Issues

### `numpy==1.26.3` fails to install

**Symptom**: pip tries to build numpy from source and either hangs or fails with compilation errors.

**Cause**: Your Python version is too new. `python-jobspy` pins `numpy==1.26.3`, which only has pre-built wheels for Python 3.9–3.12.

**Fix**: Use Python 3.11:

```bash
# Check available Python versions
py -0             # Windows
python3 --version # macOS/Linux

# Create venv with Python 3.11
py -3.11 -m venv .job_application_venv
```

### pip install takes a very long time

**Symptom**: The install hangs at "Installing collected packages..." for 10+ minutes.

**Cause**: PyQt6-Qt6 (78 MB) and PyQt6-WebEngine-Qt6 (133 MB) are large packages with thousands of files to extract. Windows Defender real-time scanning makes this slower.

**Fix**: Wait — this is normal. On a typical machine it can take 5–15 minutes. You can temporarily exclude the venv folder from antivirus scanning to speed it up.

### `pyspark-client` dependency conflict warnings

**Symptom**: Warning about `googleapis-common-protos`, `grpcio`, `pyarrow` not installed.

**Cause**: Pre-existing pyspark packages in your base Python. This does not affect the app.

**Fix**: Ignore these warnings. They are unrelated to this project.

---

## Launch Issues

### `ModuleNotFoundError: No module named 'PyQt6'`

**Cause**: Virtual environment is not activated or dependencies were installed in a different venv.

**Fix**:
```bash
# Activate the venv first
.\.job_application_venv\Scripts\Activate.ps1   # PowerShell
# or
.job_application_venv\Scripts\activate.bat      # CMD

# Verify
python -c "import PyQt6; print('OK')"
```

### App launches but window is blank/crashes immediately

**Cause**: PyQt6-WebEngine may not be installed correctly, or there's a GPU driver conflict.

**Fix**:
```bash
# Reinstall WebEngine
pip install --force-reinstall PyQt6-WebEngine

# If GPU issues, try software rendering
set QT_QUICK_BACKEND=software
python main.py
```

### `sqlite3.OperationalError: database is locked`

**Cause**: Multiple instances of the app or background_search.py are running simultaneously.

**Fix**: Close all instances. The database uses WAL mode for concurrent reads but only supports one writer at a time.

---

## API Issues

### OpenAI: "API key is required" error

**Cause**: No API key configured.

**Fix**: Set `OPENAI_API_KEY` in your `config/.env` file or enter it in **Settings → API Keys**. The key should start with `sk-`.

### OpenAI: Rate limit or quota errors

**Cause**: You've exceeded your OpenAI API usage limits.

**Fix**: Check your usage at [platform.openai.com/usage](https://platform.openai.com/usage). The app uses `gpt-4o` which costs ~$0.01–0.05 per operation.

### LinkedIn: No results

**Cause**: LinkedIn public scraping may be temporarily rate-limited or blocked in your region.

**Fix**:
1. Try again after a few minutes
2. Use a proxy (Settings → Search → Proxy URL)
3. LinkedIn scraping is done via `python-jobspy` from public job listings — no credentials are needed
4. If LinkedIn consistently returns no results, use other sources (Indeed, Google, JSearch) which aggregate LinkedIn postings too

### JSearch: "403 — You are not subscribed to this API"

**Cause**: You have a RapidAPI key but haven't subscribed to the JSearch API.

**Fix**: Go to the [JSearch pricing page](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch/pricing) and click **Subscribe** on the Basic (free) plan. Your existing API key will then work immediately.

### JSearch: "402 Payment Required" or empty results

**Cause**: JSearch free tier has 200 requests/month.

**Fix**: Check your usage at [rapidapi.com/developer/dashboard](https://rapidapi.com/developer/dashboard). Consider upgrading or reducing search frequency.

### Adzuna: No results for China/Taiwan

**Cause**: Adzuna does not cover China (CN) or Taiwan (TW).

**Fix**: Use other sources (LinkedIn, JSearch, Greenhouse) for those locations. Adzuna works for Singapore, Malaysia, US, Germany, and 20+ other countries.

---

## Search Issues

### No results found

**Possible causes**:
1. **Keywords too specific**: Try broader terms (e.g., "software engineer" instead of "senior autonomous driving perception engineer")
2. **No sources selected**: Check that at least one source checkbox is enabled
3. **All results filtered**: Uncheck "Hide citizen/PR-only jobs" to see all results
4. **API credentials missing**: Check status messages in the progress bar — the app reports skipped sources
5. **Proxy issues**: If using a proxy, verify it's working

### Duplicate jobs appearing

**Cause**: The same job posted on different sources has different URLs.

**Fix**: Deduplication is URL-based. The same job from different sources will appear as separate entries. You can filter or sort by company to spot duplicates manually.

### Visa detection seems wrong

**Cause**: The regex-based detection looks for specific phrases. Some job postings use unusual wording.

**Fix**:
1. Click the job to view its full description
2. Check the visa notes in the detail panel
3. For ambiguous cases, you can use the GPT-based visa analysis (requires OpenAI API key)

---

## Resume Issues

### "Could not extract text from resume" or empty preview

**Cause**: Your `.docx` resume uses text boxes or shapes for layout. The standard `python-docx` paragraph reader can’t access content inside text boxes.

**Fix**: The app now extracts text from the raw XML inside the `.docx` zip. If you still see an empty preview:
1. Select the resume in the Resumes tab
2. Click **🔄 Re-extract Text**
3. The text should now appear

This was fixed in the latest version — new imports auto-extract text boxes.

---

## Cover Letter Issues

### "No resume text available" error

**Cause**: The selected resume's text wasn't extracted during import.

**Fix**:
1. Delete and re-import the resume
2. Make sure the file is a valid `.docx` or `.pdf`
3. Check `data/app.log` for extraction errors

### Template placeholders not replaced

**Cause**: Word may split placeholders across multiple formatting runs (e.g., `{{` in one run, `BODY` in another, `}}` in a third).

**Fix**: The app handles this by merging runs. If it still doesn't work:
1. Select the entire placeholder text in Word
2. Clear all formatting (Ctrl+Space)
3. Retype the placeholder as continuous text
4. Re-apply formatting
5. Save and re-import

### Generated cover letter is too generic

**Fix**:
1. Make sure a specific resume is selected (not just the category)
2. Ensure the resume has rich, detailed content for GPT to reference
3. The quality depends on how detailed your resume text is

---

## Reports Issues

### Charts not displaying (blank area)

**Cause**: PyQt6-WebEngine not installed or not working.

**Fix**:
```bash
pip install PyQt6-WebEngine
```

If already installed, the app falls back to a "WebEngine not available" label. Try:
```bash
pip install --force-reinstall PyQt6-WebEngine PyQt6-WebEngine-Qt6
```

### Sankey diagram is empty

**Cause**: No status transitions recorded yet.

**Fix**: The Sankey diagram requires applications that have changed status at least once. Save some jobs to tracking and update their status.

---

## Scheduling Issues

### Windows Task Scheduler: "Access denied"

**Cause**: Creating scheduled tasks requires elevated permissions.

**Fix**: Run the app as Administrator, or manually create the task in Task Scheduler:
1. Open Task Scheduler
2. Create Basic Task → name it `JobApplicationAI_DailySearch`
3. Trigger: Daily or at your preferred interval
4. Action: Start a program
   - Program: `C:\path\to\.job_application_venv\Scripts\python.exe`
   - Arguments: `C:\path\to\scripts\background_search.py`
   - Start in: `C:\path\to\job-application-ai-agents`

### Background search not finding jobs

**Cause**: No active search queries saved in the database.

**Fix**: The background search uses saved search queries from the database. Run at least one manual search first, which saves the query automatically.

---

## Log Files

The app logs to `data/app.log`. Background searches log to `data/background_search.log`.

Check these files for detailed error messages:

```bash
# View recent log entries
Get-Content data\app.log -Tail 50
```
