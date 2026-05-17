"""
python-jobspy scraper — fallback/supplementary source covering Indeed, Glassdoor, Google, ZipRecruiter.
"""
import logging
from services.scrapers.base_scraper import BaseScraper, JobResult

logger = logging.getLogger(__name__)

# Country codes for jobspy
JOBSPY_COUNTRY_MAP = {
    "Singapore": "Singapore",
    "China": "China",
    "Taiwan": "Taiwan",
    "Malaysia": "Malaysia",
    "United States": "USA",
    "California": "USA",
    "Germany": "Germany",
}

# jobspy site names
JOBSPY_SITES = {
    "indeed": "indeed",
    "linkedin": "linkedin",
    "glassdoor": "glassdoor",
    "google": "google",
    "ziprecruiter": "zip_recruiter",
}


class JobSpyScraper(BaseScraper):
    def __init__(self, proxy: str = ""):
        self.proxy = proxy

    @property
    def source_name(self) -> str:
        return "jobspy"

    def search(
        self,
        keywords: str,
        location: str = "",
        sites: list[str] | None = None,
        results_wanted: int = 25,
        max_days_old: int = 30,
        **kwargs,
    ) -> list[JobResult]:
        """Search using python-jobspy across multiple job boards."""
        try:
            from jobspy import scrape_jobs
        except ImportError:
            logger.error("python-jobspy not installed. Install with: pip install python-jobspy")
            return []

        # Map location to country
        country = JOBSPY_COUNTRY_MAP.get(location, "")

        # Determine which sites to scrape
        if sites is None:
            sites = ["indeed", "google"]
        site_names = [JOBSPY_SITES.get(s, s) for s in sites if s in JOBSPY_SITES]

        if not site_names:
            site_names = ["indeed", "google"]

        try:
            scrape_params = {
                "site_name": site_names,
                "search_term": keywords,
                "results_wanted": results_wanted,
                "hours_old": max_days_old * 24,
            }

            if location:
                scrape_params["location"] = location
            if country:
                scrape_params["country_indeed"] = country

            if self.proxy:
                scrape_params["proxy"] = self.proxy

            df = scrape_jobs(**scrape_params)

            results = []
            if df is not None and not df.empty:
                for _, row in df.iterrows():
                    result = JobResult(
                        title=str(row.get("title", "")),
                        company=str(row.get("company_name", row.get("company", ""))),
                        location=str(row.get("location", location)),
                        country=country or location,
                        url=str(row.get("job_url", row.get("link", ""))),
                        description=str(row.get("description", "")),
                        source=str(row.get("site", "jobspy")),
                        external_id=str(row.get("id", "")),
                    )

                    # Extract salary if available
                    if row.get("min_amount") and str(row.get("min_amount")) != "nan":
                        try:
                            result.salary_min = float(row["min_amount"])
                        except (ValueError, TypeError):
                            pass
                    if row.get("max_amount") and str(row.get("max_amount")) != "nan":
                        try:
                            result.salary_max = float(row["max_amount"])
                        except (ValueError, TypeError):
                            pass
                    if row.get("currency"):
                        result.salary_currency = str(row["currency"])

                    if result.url and result.url != "nan":
                        results.append(result)

            logger.info(f"JobSpy: found {len(results)} jobs for '{keywords}' in {location}")
            return results

        except Exception as e:
            logger.error(f"JobSpy search error: {e}")
            return []
