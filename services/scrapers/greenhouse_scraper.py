"""
Greenhouse/Lever scraper — scrape company career pages hosted on Greenhouse and Lever.
"""
import logging
import requests
from services.scrapers.base_scraper import BaseScraper, JobResult

logger = logging.getLogger(__name__)

# Known target companies with Greenhouse/Lever career pages
DEFAULT_COMPANY_BOARDS = {
    "greenhouse": {
        "nvidia": "nvidia",
        "motional": "motional",
    },
    "lever": {
        # "company_name": "lever_slug"
    },
}


class GreenhouseScraper(BaseScraper):
    def __init__(self, company_boards: dict | None = None):
        self.company_boards = company_boards or DEFAULT_COMPANY_BOARDS

    @property
    def source_name(self) -> str:
        return "greenhouse"

    def search(self, keywords: str, location: str = "", **kwargs) -> list[JobResult]:
        results = []

        # Greenhouse boards
        for company, board_token in self.company_boards.get("greenhouse", {}).items():
            results.extend(self._search_greenhouse(board_token, company, keywords, location))

        # Lever boards
        for company, lever_slug in self.company_boards.get("lever", {}).items():
            results.extend(self._search_lever(lever_slug, company, keywords, location))

        logger.info(f"Greenhouse/Lever: found {len(results)} jobs for '{keywords}'")
        return results

    def _search_greenhouse(self, board_token: str, company: str, keywords: str, location: str) -> list[JobResult]:
        """Scrape Greenhouse public API."""
        url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"

        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()

            results = []
            kw_lower = keywords.lower()
            loc_lower = location.lower()

            for job in data.get("jobs", []):
                title = job.get("title", "")
                job_location = job.get("location", {}).get("name", "")

                # Filter by keywords and location
                title_lower = title.lower()
                if not any(kw in title_lower for kw in kw_lower.split()):
                    continue
                if location and loc_lower not in job_location.lower():
                    continue

                result = JobResult(
                    title=title,
                    company=company.title(),
                    location=job_location,
                    country=location,
                    url=job.get("absolute_url", ""),
                    description=job.get("content", ""),
                    source="greenhouse",
                    external_id=str(job.get("id", "")),
                )
                if result.url:
                    results.append(result)

            return results

        except requests.RequestException as e:
            logger.error(f"Greenhouse API error for {company}: {e}")
            return []

    def _search_lever(self, lever_slug: str, company: str, keywords: str, location: str) -> list[JobResult]:
        """Scrape Lever public API."""
        url = f"https://api.lever.co/v0/postings/{lever_slug}"

        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()

            results = []
            kw_lower = keywords.lower()
            loc_lower = location.lower()

            for job in data:
                title = job.get("text", "")
                job_location = job.get("categories", {}).get("location", "")

                # Filter by keywords and location
                title_lower = title.lower()
                if not any(kw in title_lower for kw in kw_lower.split()):
                    continue
                if location and loc_lower not in job_location.lower():
                    continue

                desc_plain = job.get("descriptionPlain", "")

                result = JobResult(
                    title=title,
                    company=company.title(),
                    location=job_location,
                    country=location,
                    url=job.get("hostedUrl", ""),
                    description=desc_plain,
                    source="lever",
                    external_id=str(job.get("id", "")),
                )
                if result.url:
                    results.append(result)

            return results

        except requests.RequestException as e:
            logger.error(f"Lever API error for {company}: {e}")
            return []
