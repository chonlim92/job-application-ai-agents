"""
Configuration module for Job Application AI Agent.
Loads settings from environment variables and .env file.
"""
import os
import json
from pathlib import Path
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent / "config" / ".env")

# Base paths
APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data"
RESUMES_DIR = DATA_DIR / "resumes"
TEMPLATES_DIR = DATA_DIR / "templates"
APPLICATIONS_DIR = DATA_DIR / "applications"
USER_SCRAPERS_DIR = APP_DIR / "user_scrapers"
DB_PATH = APP_DIR / "job_search.db"
SETTINGS_PATH = APP_DIR / "settings.json"

# Ensure directories exist
for d in [DATA_DIR, RESUMES_DIR, TEMPLATES_DIR, APPLICATIONS_DIR, USER_SCRAPERS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Status pipeline
APPLICATION_STATUSES = [
    "saved",
    "applied",
    "screening",
    "interview_1",
    "interview_2",
    "interview_3",
    "offer",
    "accepted",
    "rejected",
    "withdrawn",
    "ghosted",
    "declined",
]

# Default resume categories
DEFAULT_CATEGORIES = [
    {"name": "Autonomous Driving", "description": "AD/ADAS, sensor fusion, path planning, simulation"},
    {"name": "AI/ML Applications", "description": "Machine learning, deep learning, NLP, computer vision"},
    {"name": "Data Analytics/Science", "description": "Data engineering, analytics, BI, statistics"},
    {"name": "Geospatial/Map Data", "description": "GIS, mapping, HD maps, location intelligence"},
]

# Target locations
TARGET_LOCATIONS = [
    {"country": "Singapore", "code": "SG", "needs_visa": True},
    {"country": "China", "code": "CN", "needs_visa": True, "cities": ["Beijing", "Shanghai"]},
    {"country": "Taiwan", "code": "TW", "needs_visa": True},
    {"country": "Malaysia", "code": "MY", "needs_visa": False},
    {"country": "United States", "code": "US", "needs_visa": True, "cities": ["California"]},
    {"country": "Germany", "code": "DE", "needs_visa": False},
]

# User citizenship
USER_CITIZENSHIP = "MY"  # Malaysian


@dataclass
class LinkedInConfig:
    email: str = ""
    password: str = ""
    max_requests_per_day: int = 200
    max_requests_per_session: int = 50
    min_delay_seconds: int = 5
    max_delay_seconds: int = 15
    session_cooldown_minutes: int = 30
    daily_request_count: int = 0
    last_request_date: str = ""


@dataclass
class SearchConfig:
    keywords_per_category: dict = field(default_factory=lambda: {
        "Autonomous Driving": [
            "autonomous driving engineer",
            "ADAS engineer",
            "self-driving car",
            "sensor fusion engineer",
            "path planning engineer",
            "autonomous vehicle",
        ],
        "AI/ML Applications": [
            "machine learning engineer",
            "AI engineer",
            "deep learning engineer",
            "NLP engineer",
            "computer vision engineer",
        ],
        "Data Analytics/Science": [
            "data scientist",
            "data analyst",
            "data engineer",
            "business intelligence",
        ],
        "Geospatial/Map Data": [
            "GIS analyst",
            "geospatial engineer",
            "map data engineer",
            "HD map engineer",
            "location intelligence",
        ],
    })
    excluded_companies: list = field(default_factory=list)
    proxy_url: str = ""


@dataclass
class AppSettings:
    # API Keys
    openai_api_key: str = ""
    jsearch_api_key: str = ""
    adzuna_app_id: str = ""
    adzuna_api_key: str = ""

    # LinkedIn
    linkedin: LinkedInConfig = field(default_factory=LinkedInConfig)

    # Search
    search: SearchConfig = field(default_factory=SearchConfig)

    # Scheduling
    search_interval_hours: int = 4
    enable_scheduled_search: bool = False

    # Paths
    data_dir: str = ""

    def to_dict(self) -> dict:
        """Serialize settings to dict for JSON storage."""
        return {
            "openai_api_key": self.openai_api_key,
            "jsearch_api_key": self.jsearch_api_key,
            "adzuna_app_id": self.adzuna_app_id,
            "adzuna_api_key": self.adzuna_api_key,
            "linkedin": {
                "email": self.linkedin.email,
                "password": "",  # Never persist password in plaintext
                "max_requests_per_day": self.linkedin.max_requests_per_day,
                "max_requests_per_session": self.linkedin.max_requests_per_session,
                "min_delay_seconds": self.linkedin.min_delay_seconds,
                "max_delay_seconds": self.linkedin.max_delay_seconds,
                "session_cooldown_minutes": self.linkedin.session_cooldown_minutes,
            },
            "search": {
                "keywords_per_category": self.search.keywords_per_category,
                "excluded_companies": self.search.excluded_companies,
                "proxy_url": self.search.proxy_url,
            },
            "search_interval_hours": self.search_interval_hours,
            "enable_scheduled_search": self.enable_scheduled_search,
            "data_dir": self.data_dir,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AppSettings":
        """Deserialize settings from dict."""
        settings = cls()
        settings.openai_api_key = data.get("openai_api_key", "")
        settings.jsearch_api_key = data.get("jsearch_api_key", "")
        settings.adzuna_app_id = data.get("adzuna_app_id", "")
        settings.adzuna_api_key = data.get("adzuna_api_key", "")

        li = data.get("linkedin", {})
        settings.linkedin = LinkedInConfig(
            email=li.get("email", ""),
            password="",
            max_requests_per_day=li.get("max_requests_per_day", 200),
            max_requests_per_session=li.get("max_requests_per_session", 50),
            min_delay_seconds=li.get("min_delay_seconds", 5),
            max_delay_seconds=li.get("max_delay_seconds", 15),
            session_cooldown_minutes=li.get("session_cooldown_minutes", 30),
        )

        sc = data.get("search", {})
        settings.search = SearchConfig(
            keywords_per_category=sc.get("keywords_per_category", SearchConfig().keywords_per_category),
            excluded_companies=sc.get("excluded_companies", []),
            proxy_url=sc.get("proxy_url", ""),
        )

        settings.search_interval_hours = data.get("search_interval_hours", 4)
        settings.enable_scheduled_search = data.get("enable_scheduled_search", False)
        settings.data_dir = data.get("data_dir", "")
        return settings


def load_settings() -> AppSettings:
    """Load settings from settings.json, falling back to env vars."""
    settings = AppSettings()

    # Load from JSON file if exists
    if SETTINGS_PATH.exists():
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        settings = AppSettings.from_dict(data)

    # Override with environment variables (higher priority)
    if os.getenv("OPENAI_API_KEY"):
        settings.openai_api_key = os.getenv("OPENAI_API_KEY")
    if os.getenv("JSEARCH_API_KEY"):
        settings.jsearch_api_key = os.getenv("JSEARCH_API_KEY")
    if os.getenv("ADZUNA_APP_ID"):
        settings.adzuna_app_id = os.getenv("ADZUNA_APP_ID")
    if os.getenv("ADZUNA_API_KEY"):
        settings.adzuna_api_key = os.getenv("ADZUNA_API_KEY")
    if os.getenv("LINKEDIN_EMAIL"):
        settings.linkedin.email = os.getenv("LINKEDIN_EMAIL")
    if os.getenv("LINKEDIN_PASSWORD"):
        settings.linkedin.password = os.getenv("LINKEDIN_PASSWORD")

    return settings


def save_settings(settings: AppSettings) -> None:
    """Save settings to settings.json."""
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(settings.to_dict(), f, indent=2, ensure_ascii=False)
