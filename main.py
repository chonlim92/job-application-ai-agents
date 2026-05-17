"""
Job Application AI Agents — Main entry point.
"""
import sys
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

from config import (
    APP_DIR, DATA_DIR, RESUMES_DIR, TEMPLATES_DIR,
    APPLICATIONS_DIR, USER_SCRAPERS_DIR, DEFAULT_CATEGORIES,
    load_settings,
)
from database.models import init_database
from database import queries
from ui.main_window import MainWindow
from resources.styles.stylesheet import MAIN_STYLESHEET

# Configure logging
_log_fmt = logging.Formatter("%(asctime)s [%(levelname)-7s] %(name)s: %(message)s")

_console_handler = logging.StreamHandler()
_console_handler.setFormatter(_log_fmt)

_file_handler = RotatingFileHandler(
    Path(DATA_DIR) / "app.log",
    maxBytes=5 * 1024 * 1024,  # 5 MB per file
    backupCount=3,
    encoding="utf-8",
)
_file_handler.setFormatter(_log_fmt)

logging.basicConfig(
    level=logging.INFO,
    handlers=[_console_handler, _file_handler],
)
logger = logging.getLogger(__name__)


def ensure_directories():
    """Create all required directories."""
    for d in [APP_DIR, DATA_DIR, RESUMES_DIR, TEMPLATES_DIR, APPLICATIONS_DIR, USER_SCRAPERS_DIR]:
        Path(d).mkdir(parents=True, exist_ok=True)


def ensure_default_categories():
    """Insert default resume categories if none exist."""
    existing = queries.get_all_categories()
    if existing:
        return
    for cat in DEFAULT_CATEGORIES:
        queries.upsert_category(cat["name"], cat.get("description", ""))
    logger.info(f"Created {len(DEFAULT_CATEGORIES)} default resume categories")


def main():
    ensure_directories()
    init_database()
    ensure_default_categories()

    settings = load_settings()

    app = QApplication(sys.argv)
    app.setApplicationName("Job Application AI")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("JobApplicationAI")
    app.setStyleSheet(MAIN_STYLESHEET)

    window = MainWindow(settings)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
