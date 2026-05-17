"""
Abstract base class for all job scrapers.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class JobResult:
    """Normalized job result from any scraper."""
    title: str = ""
    company: str = ""
    location: str = ""
    country: str = ""
    url: str = ""
    description: str = ""
    source: str = ""
    external_id: str = ""
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: str = ""


class BaseScraper(ABC):
    """Abstract base class that all scrapers must implement."""

    @abstractmethod
    def search(self, keywords: str, location: str = "", **kwargs) -> list[JobResult]:
        """
        Search for jobs matching keywords and location.
        Returns a list of normalized JobResult objects.
        """
        ...

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Unique identifier for this scraper source (e.g., 'linkedin', 'indeed')."""
        ...
