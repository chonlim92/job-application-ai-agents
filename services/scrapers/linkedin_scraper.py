"""
LinkedIn scraper — authenticated linkedin-api with anti-flagging safeguards.
"""
import os
import time
import random
import logging
import urllib3
from typing import Optional
from services.scrapers.base_scraper import BaseScraper, JobResult

logger = logging.getLogger(__name__)

# Location ID mappings for LinkedIn geo search
LINKEDIN_LOCATION_IDS = {
    "Singapore": "102454443",
    "China": "102890883",
    "Beijing": "103873152",
    "Shanghai": "102772228",
    "Taiwan": "104187078",
    "Malaysia": "106808692",
    "United States": "103644278",
    "California": "102095887",
    "Germany": "101282230",
}


class LinkedInScraper(BaseScraper):
    def __init__(
        self,
        email: str = "",
        password: str = "",
        min_delay: int = 5,
        max_delay: int = 15,
        max_per_session: int = 50,
        max_per_day: int = 200,
    ):
        self.email = email
        self.password = password
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.max_per_session = max_per_session
        self.max_per_day = max_per_day
        self._api = None
        self._session_count = 0

    @property
    def source_name(self) -> str:
        return "linkedin"

    def _get_api(self):
        """Lazy-initialize the LinkedIn API client."""
        if self._api is None:
            if not self.email or not self.password:
                raise ValueError("LinkedIn email and password are required. Configure them in Settings.")
            try:
                from linkedin_api import Linkedin

                # Check if SSL verification should be disabled (corporate proxy with SSL inspection)
                ca_bundle = os.environ.get("REQUESTS_CA_BUNDLE", "")
                disable_ssl = ca_bundle.lower() == "false" or os.environ.get("LINKEDIN_DISABLE_SSL_VERIFY", "")

                if disable_ssl:
                    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
                    # Create without auth, patch SSL on session, then authenticate
                    self._api = Linkedin(self.email, self.password, authenticate=False)
                    self._api.client.session.verify = False
                    self._api.client.authenticate(self.email, self.password)
                    logger.warning("LinkedIn SSL verification disabled — use only on trusted networks")
                elif ca_bundle:
                    self._api = Linkedin(self.email, self.password, authenticate=False)
                    self._api.client.session.verify = ca_bundle
                    self._api.client.authenticate(self.email, self.password)
                    logger.info("LinkedIn using custom CA bundle: %s", ca_bundle)
                else:
                    self._api = Linkedin(self.email, self.password)

                logger.info("LinkedIn API authenticated successfully")
            except Exception as e:
                logger.error(f"LinkedIn authentication failed: {e}")
                raise
        return self._api

    def _check_rate_limits(self) -> bool:
        """Check if we can make more requests."""
        from database.queries import get_linkedin_request_count_today
        daily_count = get_linkedin_request_count_today()
        if daily_count >= self.max_per_day:
            logger.warning(f"LinkedIn daily limit reached ({daily_count}/{self.max_per_day})")
            return False
        if self._session_count >= self.max_per_session:
            logger.warning(f"LinkedIn session limit reached ({self._session_count}/{self.max_per_session})")
            return False
        return True

    def _wait(self):
        """Random delay between requests to avoid detection."""
        delay = random.uniform(self.min_delay, self.max_delay)
        logger.debug(f"LinkedIn delay: {delay:.1f}s")
        time.sleep(delay)

    def _record_request(self):
        """Track request count for rate limiting."""
        from database.queries import increment_linkedin_request_count
        increment_linkedin_request_count(1)
        self._session_count += 1

    def search(self, keywords: str, location: str = "", **kwargs) -> list[JobResult]:
        """Search LinkedIn for jobs."""
        if not self._check_rate_limits():
            logger.warning("LinkedIn rate limit reached, skipping search")
            return []

        api = self._get_api()
        results = []

        # Resolve location to LinkedIn geo ID
        location_id = LINKEDIN_LOCATION_IDS.get(location, "")

        try:
            self._wait()

            search_params = {"keywords": keywords, "limit": 25}
            if location_id:
                search_params["location_name"] = location

            jobs = api.search_jobs(**search_params)
            self._record_request()

            for job in jobs:
                if not self._check_rate_limits():
                    break

                job_result = self._parse_job_listing(job, location)
                if job_result and job_result.url:
                    results.append(job_result)

                # Fetch full description for each job (with delay)
                tracking_urn = job.get("trackingUrn", "")
                job_id = ""
                if tracking_urn:
                    job_id = tracking_urn.split(":")[-1]
                elif job.get("entityUrn"):
                    job_id = job["entityUrn"].split(":")[-1]

                if job_id and self._check_rate_limits():
                    self._wait()
                    try:
                        detail = api.get_job(job_id)
                        self._record_request()
                        if detail and job_result:
                            desc = detail.get("description", {})
                            if isinstance(desc, dict):
                                job_result.description = desc.get("text", "")
                            elif isinstance(desc, str):
                                job_result.description = desc
                    except Exception as e:
                        logger.debug(f"Could not fetch job detail {job_id}: {e}")

        except Exception as e:
            logger.error(f"LinkedIn search error: {e}")
            raise

        logger.info(f"LinkedIn: found {len(results)} jobs for '{keywords}' in {location}")
        return results

    def _parse_job_listing(self, job: dict, default_location: str) -> Optional[JobResult]:
        """Parse a LinkedIn job listing into a normalized JobResult."""
        title = job.get("title", "")
        if not title:
            return None

        company = ""
        company_data = job.get("companyDetails", {})
        if isinstance(company_data, dict):
            company_ref = company_data.get("com.linkedin.voyager.deco.jobs.web.shared.WebCompactJobPostingCompany", {})
            company = company_ref.get("companyResolutionResult", {}).get("name", "")
        if not company:
            company = job.get("companyName", "Unknown")

        location = job.get("formattedLocation", default_location)

        # Build URL from job ID
        entity_urn = job.get("entityUrn", "")
        job_id = entity_urn.split(":")[-1] if entity_urn else ""
        url = f"https://www.linkedin.com/jobs/view/{job_id}" if job_id else ""

        return JobResult(
            title=title,
            company=company,
            location=location,
            country=default_location,
            url=url,
            source="linkedin",
            external_id=job_id,
        )

    def reset_session(self):
        """Reset session counter (call after cooldown)."""
        self._session_count = 0
