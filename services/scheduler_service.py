"""
Scheduler service — APScheduler with Qt integration + Windows Task Scheduler registration.
"""
import logging
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

logger = logging.getLogger(__name__)

TASK_NAME = "JobApplicationAI_DailySearch"


class SchedulerService(QObject):
    """In-app scheduler using APScheduler with Qt integration."""
    search_triggered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scheduler = None

    def start(self, interval_hours: int = 24):
        """Start the in-app scheduler."""
        try:
            from apscheduler.schedulers.qt import QtScheduler
            from apscheduler.triggers.interval import IntervalTrigger

            if self._scheduler is not None:
                self.stop()

            self._scheduler = QtScheduler()
            self._scheduler.add_job(
                self._on_trigger,
                IntervalTrigger(hours=interval_hours),
                id="daily_search",
                replace_existing=True,
            )
            self._scheduler.start()
            logger.info(f"In-app scheduler started: every {interval_hours} hours")
        except ImportError:
            logger.error("APScheduler not installed. Install with: pip install APScheduler")

    def stop(self):
        """Stop the in-app scheduler."""
        if self._scheduler is not None:
            self._scheduler.shutdown(wait=False)
            self._scheduler = None
            logger.info("In-app scheduler stopped")

    def _on_trigger(self):
        """Called by APScheduler when the interval fires."""
        logger.info("Scheduled search triggered")
        self.search_triggered.emit()


def register_windows_task(interval_hours: int = 24) -> bool:
    """Register a Windows Task Scheduler task for background searches."""
    script_path = Path(__file__).parent.parent / "scripts" / "background_search.py"
    python_path = sys.executable

    if not script_path.exists():
        logger.error(f"Background search script not found: {script_path}")
        return False

    # Use schtasks to create/update the task
    cmd = [
        "schtasks", "/create",
        "/tn", TASK_NAME,
        "/tr", f'"{python_path}" "{script_path}"',
        "/sc", "HOURLY",
        "/mo", str(interval_hours),
        "/f",  # Force overwrite if exists
    ]

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            logger.info(f"Windows Task Scheduler task '{TASK_NAME}' registered")
            return True
        else:
            logger.error(f"Failed to register task: {result.stderr}")
            return False
    except subprocess.SubprocessError as e:
        logger.error(f"Error registering Windows task: {e}")
        return False


def unregister_windows_task() -> bool:
    """Remove the Windows Task Scheduler task."""
    cmd = ["schtasks", "/delete", "/tn", TASK_NAME, "/f"]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            logger.info(f"Windows Task Scheduler task '{TASK_NAME}' removed")
            return True
        else:
            logger.error(f"Failed to remove task: {result.stderr}")
            return False
    except subprocess.SubprocessError as e:
        logger.error(f"Error removing Windows task: {e}")
        return False
