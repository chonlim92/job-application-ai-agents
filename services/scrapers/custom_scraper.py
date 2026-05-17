"""
Custom website scraper — user-configurable scrapers with simple CSS selector mode
and advanced Python script mode.
"""
import logging
import importlib.util
from pathlib import Path
from typing import Optional
import requests
from bs4 import BeautifulSoup
from services.scrapers.base_scraper import BaseScraper, JobResult

logger = logging.getLogger(__name__)


class CustomScraper(BaseScraper):
    """Scraper for user-configured custom job posting websites."""

    def __init__(self, source_config: dict):
        """
        Args:
            source_config: dict with keys: name, base_url, search_url_pattern,
                          selectors_json, scraper_script_path
        """
        self.config = source_config
        self.name = source_config.get("name", "custom")
        self.base_url = source_config.get("base_url", "")
        self.search_pattern = source_config.get("search_url_pattern", "")
        self.selectors = source_config.get("selectors_json", {})
        self.script_path = source_config.get("scraper_script_path", "")

    @property
    def source_name(self) -> str:
        return f"custom:{self.name}"

    def search(self, keywords: str, location: str = "", **kwargs) -> list[JobResult]:
        """Search using either CSS selectors or custom script."""
        if self.script_path and Path(self.script_path).exists():
            return self._search_with_script(keywords, location)
        else:
            return self._search_with_selectors(keywords, location)

    def _search_with_selectors(self, keywords: str, location: str) -> list[JobResult]:
        """Simple mode: use CSS selectors to scrape job listings."""
        if not self.base_url:
            return []

        # Build search URL
        search_url = self.base_url
        if self.search_pattern:
            search_url = self.base_url.rstrip("/") + self.search_pattern.format(
                keywords=requests.utils.quote(keywords),
                location=requests.utils.quote(location),
            )

        try:
            response = requests.get(
                search_url,
                timeout=30,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")

            results = []
            job_list_sel = self.selectors.get("job_list", "")
            if not job_list_sel:
                logger.warning(f"No job_list selector configured for {self.name}")
                return []

            job_elements = soup.select(job_list_sel)

            for elem in job_elements[:50]:  # Limit to 50 results
                title = self._extract_text(elem, self.selectors.get("title", ""))
                company = self._extract_text(elem, self.selectors.get("company", ""))
                job_location = self._extract_text(elem, self.selectors.get("location", ""))

                # Extract link
                link = ""
                link_sel = self.selectors.get("link", "")
                if link_sel:
                    link_elem = elem.select_one(link_sel)
                    if link_elem:
                        href = link_elem.get("href", "")
                        if href and not href.startswith("http"):
                            href = self.base_url.rstrip("/") + "/" + href.lstrip("/")
                        link = href

                if title and link:
                    results.append(JobResult(
                        title=title,
                        company=company or self.name,
                        location=job_location or location,
                        country=location,
                        url=link,
                        source=self.source_name,
                    ))

            logger.info(f"Custom ({self.name}): found {len(results)} jobs")
            return results

        except requests.RequestException as e:
            logger.error(f"Custom scraper error for {self.name}: {e}")
            return []

    def _extract_text(self, parent, selector: str) -> str:
        """Extract text content using a CSS selector."""
        if not selector:
            return ""
        elem = parent.select_one(selector)
        return elem.get_text(strip=True) if elem else ""

    def _search_with_script(self, keywords: str, location: str) -> list[JobResult]:
        """Advanced mode: load and run a user-provided Python scraper script."""
        script_path = Path(self.script_path)
        if not script_path.exists():
            logger.error(f"Custom scraper script not found: {script_path}")
            return []

        try:
            spec = importlib.util.spec_from_file_location("custom_scraper_module", script_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # The script must define a class that inherits BaseScraper
            scraper_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and issubclass(attr, BaseScraper) and attr is not BaseScraper:
                    scraper_class = attr
                    break

            if not scraper_class:
                logger.error(f"No BaseScraper subclass found in {script_path}")
                return []

            scraper = scraper_class()
            return scraper.search(keywords, location)

        except Exception as e:
            logger.error(f"Error loading custom scraper from {script_path}: {e}")
            return []
