"""
Job search orchestrator — runs all scrapers, deduplicates results, auto-analyzes visa requirements.
"""
import logging
import time
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal

from config import AppSettings
from database import queries
from services.scrapers.base_scraper import JobResult
from services.scrapers.jobspy_scraper import JobSpyScraper
from services.scrapers.jsearch_scraper import JSearchScraper
from services.scrapers.adzuna_scraper import AdzunaScraper
from services.scrapers.greenhouse_scraper import GreenhouseScraper
from services.scrapers.custom_scraper import CustomScraper
from services.visa_service import analyze_visa_requirements, should_auto_exclude

logger = logging.getLogger(__name__)


class SearchWorker(QThread):
    """Background thread for running job searches."""
    progress = pyqtSignal(str)         # Status message
    job_found = pyqtSignal(dict)       # Single job result for live updates
    finished_search = pyqtSignal(list) # All new jobs

    def __init__(
        self,
        settings: AppSettings,
        keywords: str,
        locations: list[str],
        sources: list[str],
        hide_citizen_only: bool = True,
        max_days_old: int = 30,
        parent=None,
    ):
        super().__init__(parent)
        self.settings = settings
        self.keywords = keywords
        self.locations = locations
        self.sources = sources
        self.hide_citizen_only = hide_citizen_only
        self.max_days_old = max_days_old
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        all_results = []
        existing_urls = queries.get_job_urls()

        for location in self.locations:
            if self._is_cancelled:
                break

            for source in self.sources:
                if self._is_cancelled:
                    break

                self.progress.emit(f"Searching {source} in {location}...")
                try:
                    scraper = self._get_scraper(source)
                    if scraper is None:
                        continue

                    # Map source to jobspy sites if needed
                    extra_kwargs = {}
                    if source in ("linkedin", "indeed", "glassdoor", "google", "ziprecruiter"):
                        extra_kwargs["sites"] = [source]
                    extra_kwargs["max_days_old"] = self.max_days_old

                    results = scraper.search(
                        self.keywords,
                        location,
                        proxy=self.settings.search.proxy_url or None,
                        **extra_kwargs,
                    )

                    for job in results:
                        if self._is_cancelled:
                            break
                        if job.url in existing_urls:
                            continue

                        # Analyze visa requirements
                        visa_result = analyze_visa_requirements(
                            job.description or "", job.country or location
                        )

                        # Auto-exclude citizen/PR-only if enabled
                        if self.hide_citizen_only and should_auto_exclude(
                            visa_result, job.country or location
                        ):
                            continue

                        # Save to database
                        job_data = {
                            "title": job.title,
                            "company": job.company,
                            "location": job.location,
                            "country": job.country or location,
                            "url": job.url,
                            "description": job.description or "",
                            "source": job.source,
                            "external_id": job.external_id or "",
                            "visa_friendly": visa_result.get("visa_friendly"),
                            "visa_notes": visa_result.get("visa_notes", ""),
                            "citizen_pr_only": visa_result.get("citizen_pr_only", 0),
                            "salary_min": job.salary_min,
                            "salary_max": job.salary_max,
                            "salary_currency": job.salary_currency or "",
                        }

                        job_id = queries.upsert_job(**job_data)
                        if job_id:
                            job_data["id"] = job_id
                            all_results.append(job_data)
                            existing_urls.add(job.url)
                            self.job_found.emit(job_data)

                except Exception as e:
                    logger.error(f"Error searching {source} in {location}: {e}")
                    self.progress.emit(f"Error: {source} — {str(e)[:80]}")

        self.progress.emit(f"Search complete. Found {len(all_results)} new jobs.")
        self.finished_search.emit(all_results)

    def _get_scraper(self, source: str):
        """Factory method to create scraper instances."""
        # Sources that go through python-jobspy (public scraping, no authentication)
        jobspy_sources = {"linkedin", "indeed", "glassdoor", "google", "ziprecruiter", "jobspy"}
        if source in jobspy_sources:
            return JobSpyScraper(proxy=self.settings.search.proxy_url or "")
        elif source == "jsearch":
            api_key = self.settings.jsearch_api_key
            if not api_key:
                self.progress.emit("JSearch: No API key configured, skipping")
                return None
            return JSearchScraper(api_key)
        elif source == "adzuna":
            app_id = self.settings.adzuna_app_id
            app_key = self.settings.adzuna_api_key
            if not app_id or not app_key:
                self.progress.emit("Adzuna: No API credentials configured, skipping")
                return None
            return AdzunaScraper(app_id, app_key)
        elif source == "greenhouse":
            return GreenhouseScraper()
        else:
            # Check if it's a custom source
            custom_sources = queries.get_active_custom_sources()
            for cs in custom_sources:
                if cs["name"] == source:
                    return CustomScraper(cs)
            self.progress.emit(f"Unknown source: {source}")
            return None
