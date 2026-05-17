"""
Background search script — headless job search for Windows Task Scheduler.
"""
import sys
import logging
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = str(Path(__file__).parent.parent)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from config import load_settings, DATA_DIR
from database.models import init_database
from database import queries
from services.scrapers.jobspy_scraper import JobSpyScraper
from services.scrapers.jsearch_scraper import JSearchScraper
from services.scrapers.adzuna_scraper import AdzunaScraper
from services.scrapers.greenhouse_scraper import GreenhouseScraper
from services.scrapers.custom_scraper import CustomScraper
from services.visa_service import analyze_visa_requirements, should_auto_exclude

# Configure logging
log_dir = Path(DATA_DIR)
log_dir.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(log_dir / "background_search.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def run_background_search():
    """Run a headless search using saved search queries."""
    logger.info("Background search started")

    # Initialize
    init_database()
    settings = load_settings()

    # Get active search queries
    search_queries = queries.get_active_search_queries()
    if not search_queries:
        logger.info("No active search queries configured")
        return

    existing_urls = queries.get_job_urls()
    total_new = 0

    for sq in search_queries:
        keywords = sq["keywords"]
        locations = sq.get("locations", "").split(",") if sq.get("locations") else [""]
        sources = sq.get("sources", "jobspy").split(",")

        logger.info(f"Searching: '{keywords}' in {locations} via {sources}")

        for location in locations:
            location = location.strip()
            for source in sources:
                source = source.strip()
                try:
                    scraper = _create_scraper(source, settings)
                    if not scraper:
                        continue

                    extra_kwargs = {}
                    if source in ("linkedin", "indeed", "glassdoor", "google", "ziprecruiter"):
                        extra_kwargs["sites"] = [source]
                    extra_kwargs["max_days_old"] = sq.get("max_days_old", 30)
                    results = scraper.search(keywords, location, **extra_kwargs)

                    for job in results:
                        if job.url in existing_urls:
                            continue

                        visa_result = analyze_visa_requirements(
                            job.description or "", job.country or location
                        )

                        if should_auto_exclude(visa_result, job.country or location):
                            continue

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
                            existing_urls.add(job.url)
                            total_new += 1

                except Exception as e:
                    logger.error(f"Error in {source}/{location}: {e}")

        # Update last run timestamp
        queries.update_search_query_last_run(sq["id"])

    # Create daily report
    today = datetime.now().strftime("%Y-%m-%d")
    queries.create_daily_report(today, total_new)

    logger.info(f"Background search complete. {total_new} new jobs found.")


def _create_scraper(source: str, settings):
    """Create a scraper instance by source name."""
    jobspy_sources = {"linkedin", "indeed", "glassdoor", "google", "ziprecruiter", "jobspy"}
    if source in jobspy_sources:
        return JobSpyScraper(proxy=getattr(settings.search, 'proxy_url', '') or "")
    elif source == "jsearch":
        if not settings.jsearch_api_key:
            return None
        return JSearchScraper(settings.jsearch_api_key)
    elif source == "adzuna":
        if not settings.adzuna_app_id or not settings.adzuna_api_key:
            return None
        return AdzunaScraper(settings.adzuna_app_id, settings.adzuna_api_key)
    elif source == "greenhouse":
        return GreenhouseScraper()
    else:
        custom_sources = queries.get_active_custom_sources()
        for cs in custom_sources:
            if cs["name"] == source:
                return CustomScraper(cs)
        return None


if __name__ == "__main__":
    run_background_search()
