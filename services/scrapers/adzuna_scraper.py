"""
Adzuna API scraper — free tier job search across 20+ countries.
"""
import logging
import requests
from services.scrapers.base_scraper import BaseScraper, JobResult

logger = logging.getLogger(__name__)

ADZUNA_COUNTRY_MAP = {
    "Singapore": "sg",
    "Malaysia": "my",
    "United States": "us",
    "California": "us",
    "Germany": "de",
    # China and Taiwan not supported by Adzuna
}


class AdzunaScraper(BaseScraper):
    BASE_URL = "https://api.adzuna.com/v1/api/jobs"

    def __init__(self, app_id: str = "", api_key: str = ""):
        self.app_id = app_id
        self.api_key = api_key

    @property
    def source_name(self) -> str:
        return "adzuna"

    def search(self, keywords: str, location: str = "", **kwargs) -> list[JobResult]:
        if not self.app_id or not self.api_key:
            logger.warning("Adzuna API credentials not configured")
            return []

        country_code = ADZUNA_COUNTRY_MAP.get(location, "")
        if not country_code:
            logger.info(f"Adzuna does not support location: {location}")
            return []

        url = f"{self.BASE_URL}/{country_code}/search/1"
        max_days_old = kwargs.get("max_days_old", 30)
        params = {
            "app_id": self.app_id,
            "app_key": self.api_key,
            "what": keywords,
            "results_per_page": 25,
            "max_days_old": max_days_old,
            "sort_by": "date",
        }
        if location and location not in ("United States", "Germany", "Singapore", "Malaysia"):
            params["where"] = location

        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            results = []
            for job in data.get("results", []):
                salary_min = job.get("salary_min")
                salary_max = job.get("salary_max")

                result = JobResult(
                    title=job.get("title", ""),
                    company=job.get("company", {}).get("display_name", ""),
                    location=job.get("location", {}).get("display_name", location),
                    country=location,
                    url=job.get("redirect_url", ""),
                    description=job.get("description", ""),
                    source="adzuna",
                    external_id=str(job.get("id", "")),
                    salary_min=float(salary_min) if salary_min else None,
                    salary_max=float(salary_max) if salary_max else None,
                    salary_currency=job.get("salary_currency", ""),
                )
                if result.url:
                    results.append(result)

            logger.info(f"Adzuna: found {len(results)} jobs for '{keywords}' in {location}")
            return results

        except requests.RequestException as e:
            logger.error(f"Adzuna API error: {e}")
            return []
