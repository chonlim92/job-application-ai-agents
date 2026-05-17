"""
Parameterized database queries for all CRUD operations.
"""
import sqlite3
import json
from datetime import datetime, date
from typing import Optional
from database.models import get_connection


# ── Jobs ─────────────────────────────────────────────────────────────────

def upsert_job(
    url: str,
    title: str,
    company: str,
    location: str = "",
    country: str = "",
    salary_min: Optional[float] = None,
    salary_max: Optional[float] = None,
    salary_currency: str = "",
    description: str = "",
    source: str = "",
    external_id: str = "",
    match_score: Optional[float] = None,
    best_resume_category: str = "",
    visa_friendly: Optional[int] = None,
    visa_notes: str = "",
    citizen_pr_only: int = 0,
) -> Optional[int]:
    """Insert a job or update if URL already exists. Returns job id."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO jobs (
                url, title, company, location, country,
                salary_min, salary_max, salary_currency,
                description, source, external_id,
                match_score, best_resume_category,
                visa_friendly, visa_notes, citizen_pr_only
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                title = excluded.title,
                company = excluded.company,
                location = excluded.location,
                country = excluded.country,
                salary_min = COALESCE(excluded.salary_min, jobs.salary_min),
                salary_max = COALESCE(excluded.salary_max, jobs.salary_max),
                salary_currency = CASE WHEN excluded.salary_currency != '' THEN excluded.salary_currency ELSE jobs.salary_currency END,
                description = CASE WHEN excluded.description != '' THEN excluded.description ELSE jobs.description END,
                source = CASE WHEN excluded.source != '' THEN excluded.source ELSE jobs.source END,
                match_score = COALESCE(excluded.match_score, jobs.match_score),
                best_resume_category = CASE WHEN excluded.best_resume_category != '' THEN excluded.best_resume_category ELSE jobs.best_resume_category END,
                visa_friendly = COALESCE(excluded.visa_friendly, jobs.visa_friendly),
                visa_notes = CASE WHEN excluded.visa_notes != '' THEN excluded.visa_notes ELSE jobs.visa_notes END,
                citizen_pr_only = excluded.citizen_pr_only
            """,
            (url, title, company, location, country,
             salary_min, salary_max, salary_currency,
             description, source, external_id,
             match_score, best_resume_category,
             visa_friendly, visa_notes, citizen_pr_only),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_all_jobs(
    include_archived: bool = False,
    hide_citizen_pr_only: bool = True,
    source: str = "",
    country: str = "",
) -> list[dict]:
    """Get all jobs with optional filters."""
    conn = get_connection()
    try:
        query = "SELECT * FROM jobs WHERE 1=1"
        params = []

        if not include_archived:
            query += " AND is_archived = 0"
        if hide_citizen_pr_only:
            query += " AND citizen_pr_only = 0"
        if source:
            query += " AND source = ?"
            params.append(source)
        if country:
            query += " AND country = ?"
            params.append(country)

        query += " ORDER BY discovered_at DESC"
        cursor = conn.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_job_by_id(job_id: int) -> Optional[dict]:
    """Get a single job by ID."""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_job_urls() -> set[str]:
    """Get all existing job URLs for deduplication."""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT url FROM jobs")
        return {row["url"] for row in cursor.fetchall()}
    finally:
        conn.close()


def archive_job(job_id: int, reason: str = "") -> None:
    """Archive a job (soft delete)."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE jobs SET is_archived = 1, visa_notes = ? WHERE id = ?",
            (reason, job_id),
        )
        conn.commit()
    finally:
        conn.close()


def update_job_visa_info(job_id: int, visa_friendly: Optional[int], visa_notes: str, citizen_pr_only: int) -> None:
    """Update visa/work authorization info for a job."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE jobs SET visa_friendly = ?, visa_notes = ?, citizen_pr_only = ? WHERE id = ?",
            (visa_friendly, visa_notes, citizen_pr_only, job_id),
        )
        conn.commit()
    finally:
        conn.close()


def update_job_match_score(job_id: int, score: float, category: str) -> None:
    """Update match score and best resume category for a job."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE jobs SET match_score = ?, best_resume_category = ? WHERE id = ?",
            (score, category, job_id),
        )
        conn.commit()
    finally:
        conn.close()


# ── Resume Categories ────────────────────────────────────────────────────

def upsert_category(name: str, description: str = "") -> int:
    """Insert or update a resume category. Returns category id."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO resume_categories (name, description)
            VALUES (?, ?)
            ON CONFLICT(name) DO UPDATE SET description = excluded.description""",
            (name, description),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_all_categories() -> list[dict]:
    """Get all resume categories."""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM resume_categories ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def delete_category(category_id: int) -> None:
    """Delete a resume category."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM resume_categories WHERE id = ?", (category_id,))
        conn.commit()
    finally:
        conn.close()


# ── Resumes ──────────────────────────────────────────────────────────────

def add_resume(
    name: str,
    file_path: str,
    category_id: Optional[int] = None,
    pdf_path: str = "",
    parsed_text: str = "",
    is_default: int = 0,
) -> int:
    """Add a new resume. Returns resume id."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO resumes (name, file_path, category_id, pdf_path, parsed_text, is_default)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (name, file_path, category_id, pdf_path, parsed_text, is_default),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_resumes_by_category(category_id: Optional[int] = None) -> list[dict]:
    """Get resumes, optionally filtered by category."""
    conn = get_connection()
    try:
        if category_id is not None:
            cursor = conn.execute(
                "SELECT * FROM resumes WHERE category_id = ? ORDER BY is_default DESC, name",
                (category_id,),
            )
        else:
            cursor = conn.execute("SELECT * FROM resumes ORDER BY category_id, is_default DESC, name")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_resume_by_id(resume_id: int) -> Optional[dict]:
    """Get a single resume by ID."""
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_default_resume_for_category(category_id: int) -> Optional[dict]:
    """Get the default resume for a category."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM resumes WHERE category_id = ? AND is_default = 1",
            (category_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_resume(resume_id: int, **kwargs) -> None:
    """Update resume fields."""
    conn = get_connection()
    try:
        allowed = {"name", "file_path", "pdf_path", "parsed_text", "category_id", "is_default"}
        fields = {k: v for k, v in kwargs.items() if k in allowed}
        if not fields:
            return
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [resume_id]
        conn.execute(f"UPDATE resumes SET {set_clause} WHERE id = ?", values)
        conn.commit()
    finally:
        conn.close()


def delete_resume(resume_id: int) -> None:
    """Delete a resume."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM resumes WHERE id = ?", (resume_id,))
        conn.commit()
    finally:
        conn.close()


# ── Cover Letters ────────────────────────────────────────────────────────

def add_cover_letter(
    job_id: int,
    resume_id: Optional[int] = None,
    template_name: str = "",
    content: str = "",
    file_path: str = "",
) -> int:
    """Add a cover letter. Returns cover letter id."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO cover_letters (job_id, resume_id, template_name, content, file_path)
            VALUES (?, ?, ?, ?, ?)""",
            (job_id, resume_id, template_name, content, file_path),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_cover_letters_for_job(job_id: int) -> list[dict]:
    """Get all cover letters for a job."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM cover_letters WHERE job_id = ? ORDER BY created_at DESC",
            (job_id,),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ── Applications ─────────────────────────────────────────────────────────

def create_application(
    job_id: int,
    resume_id: Optional[int] = None,
    cover_letter_id: Optional[int] = None,
    folder_path: str = "",
) -> int:
    """Create a new application (status = 'saved'). Returns application id."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO applications (job_id, resume_id, cover_letter_id, folder_path)
            VALUES (?, ?, ?, ?)""",
            (job_id, resume_id, cover_letter_id, folder_path),
        )
        app_id = cursor.lastrowid

        # Record initial status history
        conn.execute(
            """INSERT INTO status_history (application_id, from_status, to_status, notes)
            VALUES (?, NULL, 'saved', 'Application created')""",
            (app_id,),
        )
        conn.commit()
        return app_id
    finally:
        conn.close()


def update_application_status(
    application_id: int,
    new_status: str,
    notes: str = "",
) -> None:
    """Update application status and record in history."""
    conn = get_connection()
    try:
        # Get current status
        cursor = conn.execute(
            "SELECT current_status FROM applications WHERE id = ?",
            (application_id,),
        )
        row = cursor.fetchone()
        if not row:
            return
        old_status = row["current_status"]

        now = datetime.utcnow().isoformat()
        update_fields = {"current_status": new_status, "updated_at": now}
        if new_status == "applied":
            update_fields["applied_at"] = now

        set_clause = ", ".join(f"{k} = ?" for k in update_fields)
        values = list(update_fields.values()) + [application_id]
        conn.execute(f"UPDATE applications SET {set_clause} WHERE id = ?", values)

        # Record status history
        conn.execute(
            """INSERT INTO status_history (application_id, from_status, to_status, notes)
            VALUES (?, ?, ?, ?)""",
            (application_id, old_status, new_status, notes),
        )
        conn.commit()
    finally:
        conn.close()


def get_all_applications(status_filter: str = "") -> list[dict]:
    """Get all applications with job details."""
    conn = get_connection()
    try:
        query = """
            SELECT a.*, j.title, j.company, j.location, j.country,
                   j.salary_min, j.salary_max, j.salary_currency,
                   j.visa_friendly, j.source, j.url
            FROM applications a
            JOIN jobs j ON a.job_id = j.id
        """
        params = []
        if status_filter:
            query += " WHERE a.current_status = ?"
            params.append(status_filter)
        query += " ORDER BY a.updated_at DESC"
        cursor = conn.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_application_by_job(job_id: int) -> Optional[dict]:
    """Get application for a specific job."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM applications WHERE job_id = ?", (job_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ── Status History ───────────────────────────────────────────────────────

def get_status_transitions() -> list[dict]:
    """Get aggregated status transitions for Sankey diagram."""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            SELECT from_status, to_status, COUNT(*) as count
            FROM status_history
            WHERE from_status IS NOT NULL
            GROUP BY from_status, to_status
        """)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_status_history_for_application(application_id: int) -> list[dict]:
    """Get full status history for an application."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """SELECT * FROM status_history
            WHERE application_id = ?
            ORDER BY changed_at""",
            (application_id,),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ── Search Queries ───────────────────────────────────────────────────────

def save_search_query(keywords: str, location: str = "", category: str = "", source: str = "") -> int:
    """Save a search query. Returns query id."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO search_queries (keywords, location, category, source)
            VALUES (?, ?, ?, ?)""",
            (keywords, location, category, source),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def update_search_query_last_run(query_id: int) -> None:
    """Update the last_run_at timestamp for a search query."""
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE search_queries SET last_run_at = datetime('now') WHERE id = ?",
            (query_id,),
        )
        conn.commit()
    finally:
        conn.close()


def get_active_search_queries() -> list[dict]:
    """Get all active search queries."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM search_queries WHERE is_active = 1 ORDER BY keywords"
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ── Daily Reports ────────────────────────────────────────────────────────

def create_daily_report(report_date: str, new_jobs_count: int, report_data: dict) -> int:
    """Create a daily report. Returns report id."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO daily_reports (report_date, new_jobs_count, report_json)
            VALUES (?, ?, ?)""",
            (report_date, new_jobs_count, json.dumps(report_data, ensure_ascii=False)),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_daily_report(report_date: str) -> Optional[dict]:
    """Get daily report for a specific date."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM daily_reports WHERE report_date = ?", (report_date,)
        )
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result["report_json"] = json.loads(result["report_json"])
            return result
        return None
    finally:
        conn.close()


def get_new_jobs_since(since_datetime: str) -> list[dict]:
    """Get jobs discovered since a given datetime."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """SELECT * FROM jobs
            WHERE discovered_at > ? AND is_archived = 0
            ORDER BY discovered_at DESC""",
            (since_datetime,),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ── Custom Sources ───────────────────────────────────────────────────────

def add_custom_source(
    name: str,
    base_url: str,
    search_url_pattern: str = "",
    selectors: Optional[dict] = None,
    scraper_script_path: str = "",
) -> int:
    """Add a custom scraping source. Returns source id."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO custom_sources (name, base_url, search_url_pattern, selectors_json, scraper_script_path)
            VALUES (?, ?, ?, ?, ?)""",
            (name, base_url, search_url_pattern, json.dumps(selectors or {}), scraper_script_path),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_active_custom_sources() -> list[dict]:
    """Get all active custom sources."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM custom_sources WHERE is_active = 1 ORDER BY name"
        )
        results = []
        for row in cursor.fetchall():
            d = dict(row)
            d["selectors_json"] = json.loads(d["selectors_json"])
            results.append(d)
        return results
    finally:
        conn.close()


def update_custom_source(source_id: int, **kwargs) -> None:
    """Update custom source fields."""
    conn = get_connection()
    try:
        allowed = {"name", "base_url", "search_url_pattern", "selectors_json", "scraper_script_path", "is_active"}
        fields = {}
        for k, v in kwargs.items():
            if k in allowed:
                if k == "selectors_json" and isinstance(v, dict):
                    fields[k] = json.dumps(v)
                else:
                    fields[k] = v
        if not fields:
            return
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [source_id]
        conn.execute(f"UPDATE custom_sources SET {set_clause} WHERE id = ?", values)
        conn.commit()
    finally:
        conn.close()


def delete_custom_source(source_id: int) -> None:
    """Delete a custom source."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM custom_sources WHERE id = ?", (source_id,))
        conn.commit()
    finally:
        conn.close()


# ── LinkedIn Request Tracking ────────────────────────────────────────────

def get_linkedin_request_count_today() -> int:
    """Get today's LinkedIn request count."""
    conn = get_connection()
    try:
        today = date.today().isoformat()
        cursor = conn.execute(
            "SELECT request_count FROM linkedin_request_log WHERE request_date = ?",
            (today,),
        )
        row = cursor.fetchone()
        return row["request_count"] if row else 0
    finally:
        conn.close()


def increment_linkedin_request_count(count: int = 1) -> None:
    """Increment today's LinkedIn request count."""
    conn = get_connection()
    try:
        today = date.today().isoformat()
        conn.execute(
            """INSERT INTO linkedin_request_log (request_date, request_count)
            VALUES (?, ?)
            ON CONFLICT(request_date) DO UPDATE SET request_count = request_count + ?""",
            (today, count, count),
        )
        conn.commit()
    finally:
        conn.close()


# ── Statistics ───────────────────────────────────────────────────────────

def get_application_stats() -> dict:
    """Get application statistics summary."""
    conn = get_connection()
    try:
        stats = {}

        # Status counts
        cursor = conn.execute("""
            SELECT current_status, COUNT(*) as count
            FROM applications
            GROUP BY current_status
        """)
        stats["status_counts"] = {row["current_status"]: row["count"] for row in cursor.fetchall()}

        # Total jobs
        cursor = conn.execute("SELECT COUNT(*) as count FROM jobs WHERE is_archived = 0")
        stats["total_jobs"] = cursor.fetchone()["count"]

        # Total applications
        cursor = conn.execute("SELECT COUNT(*) as count FROM applications")
        stats["total_applications"] = cursor.fetchone()["count"]

        # Jobs by source
        cursor = conn.execute("""
            SELECT source, COUNT(*) as count
            FROM jobs WHERE is_archived = 0
            GROUP BY source
        """)
        stats["jobs_by_source"] = {row["source"]: row["count"] for row in cursor.fetchall()}

        # Jobs by country
        cursor = conn.execute("""
            SELECT country, COUNT(*) as count
            FROM jobs WHERE is_archived = 0
            GROUP BY country
        """)
        stats["jobs_by_country"] = {row["country"]: row["count"] for row in cursor.fetchall()}

        return stats
    finally:
        conn.close()
