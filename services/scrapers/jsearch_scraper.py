"""
JSearch scraper — RapidAPI JSearch for global job aggregation from Google for Jobs.
"""
import logging
import requests
from services.scrapers.base_scraper import BaseScraper, JobResult

logger = logging.getLogger(__name__)


class JSearchScraper(BaseScraper):
    BASE_URL = "https://jsearch.p.rapidapi.com/search"

    def __init__(self, api_key: str = ""):
        self.api_key = api_key

    @property
    def source_name(self) -> str:
        return "jsearch"

    def search(self, keywords: str, location: str = "", **kwargs) -> list[JobResult]:
        if not self.api_key:
            logger.warning("JSearch API key not configured")
            return []

        query = f"{keywords} in {location}" if location else keywords
        max_days_old = kwargs.get("max_days_old", 30)

        # Map days to JSearch date_posted values
        if max_days_old <= 1:
            date_posted = "today"
        elif max_days_old <= 3:
            date_posted = "3days"
        elif max_days_old <= 7:
            date_posted = "week"
        elif max_days_old <= 30:
            date_posted = "month"
        else:
            date_posted = "all"

        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }
        params = {
            "query": query,
            "page": "1",
            "num_pages": "1",
            "date_posted": date_posted,
        }

        try:
            response = requests.get(self.BASE_URL, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            results = []
            for job in data.get("data", []):
                salary_min = None
                salary_max = None
                salary_currency = ""
                if job.get("job_min_salary"):
                    salary_min = float(job["job_min_salary"])
                if job.get("job_max_salary"):
                    salary_max = float(job["job_max_salary"])
                if job.get("job_salary_currency"):
                    salary_currency = job["job_salary_currency"]

                result = JobResult(
                    title=job.get("job_title", ""),
                    company=job.get("employer_name", ""),
                    location=f"{job.get('job_city', '')}, {job.get('job_state', '')}, {job.get('job_country', '')}".strip(", "),
                    country=job.get("job_country", location),
                    url=job.get("job_apply_link", "") or job.get("job_google_link", ""),
                    description=job.get("job_description", ""),
                    source="jsearch",
                    external_id=job.get("job_id", ""),
                    salary_min=salary_min,
                    salary_max=salary_max,
                    salary_currency=salary_currency,
                )
                if result.url:
                    results.append(result)

            logger.info(f"JSearch: found {len(results)} jobs for '{keywords}' in {location}")
            return results

        except requests.RequestException as e:
            logger.error(f"JSearch API error: {e}")
            return []
