"""
Automated Pipeline tab — one-click job search + score + cover letter + ATS resume.
"""
import logging
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QSpinBox, QGroupBox, QProgressBar, QTextBrowser,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QSplitter, QCheckBox, QLineEdit,
)
from PyQt6.QtCore import Qt

from config import AppSettings, TARGET_LOCATIONS
from database import queries
from services.job_search_service import SearchWorker
from services.pipeline_service import PipelineWorker

logger = logging.getLogger(__name__)


class PipelineTab(QWidget):
    def __init__(self, settings: AppSettings):
        super().__init__()
        self.settings = settings
        self._search_worker = None
        self._pipeline_worker = None
        self._found_jobs = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)

        # ── Header ──
        header = QLabel("Automated Pipeline")
        header.setObjectName("sectionTitle")
        layout.addWidget(header)

        desc = QLabel(
            "Select your resume → Search for matching jobs → Auto-generate cover letters "
            "and ATS-optimized resumes for all jobs above the score threshold."
        )
        desc.setWordWrap(True)
        desc.setObjectName("subtitleLabel")
        layout.addWidget(desc)

        # ── Configuration ──
        config_group = QGroupBox("Pipeline Configuration")
        config_layout = QVBoxLayout(config_group)

        # Row 1: Resume selection
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Resume:"))
        self.resume_combo = QComboBox()
        self.resume_combo.setMinimumWidth(300)
        row1.addWidget(self.resume_combo, 2)

        row1.addWidget(QLabel("Score threshold:"))
        self.threshold_spin = QSpinBox()
        self.threshold_spin.setRange(0, 100)
        self.threshold_spin.setValue(60)
        self.threshold_spin.setSuffix(" / 100")
        row1.addWidget(self.threshold_spin)

        row1.addWidget(QLabel("Posted within:"))
        self.days_old_spin = QSpinBox()
        self.days_old_spin.setRange(1, 365)
        self.days_old_spin.setValue(30)
        self.days_old_spin.setSuffix(" days")
        self.days_old_spin.setToolTip("Only return jobs posted within this many days")
        row1.addWidget(self.days_old_spin)

        row1.addStretch()
        config_layout.addLayout(row1)

        # Row 2: Keywords override + Template
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Keywords:"))
        self.keywords_edit = QLineEdit()
        self.keywords_edit.setPlaceholderText("Auto-extracted from resume if empty")
        row2.addWidget(self.keywords_edit, 2)

        row2.addWidget(QLabel("Template:"))
        self.template_combo = QComboBox()
        self.template_combo.addItem("Default (no template)", "")
        self._load_templates()
        row2.addWidget(self.template_combo, 1)
        config_layout.addLayout(row2)

        # Row 3: Locations + Sources
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Locations:"))
        self.location_checks = {}
        for loc in TARGET_LOCATIONS:
            cb = QCheckBox(loc["country"])
            cb.setChecked(True)
            self.location_checks[loc["country"]] = cb
            row3.addWidget(cb)
        row3.addStretch()
        config_layout.addLayout(row3)

        row3b = QHBoxLayout()
        row3b.addWidget(QLabel("Sources:"))
        self.source_checks = {}
        for source in ["LinkedIn", "Indeed", "Glassdoor", "Google", "JSearch", "Adzuna", "Greenhouse"]:
            cb = QCheckBox(source)
            cb.setChecked(source in ("LinkedIn", "Indeed", "Google", "JSearch"))
            if source == "LinkedIn":
                cb.setToolTip("Scrapes LinkedIn public job listings via python-jobspy — no login required, no account risk")
            self.source_checks[source] = cb
            row3b.addWidget(cb)
        row3b.addStretch()
        config_layout.addLayout(row3b)

        layout.addWidget(config_group)

        # ── Action Buttons ──
        btn_row = QHBoxLayout()
        self.run_full_btn = QPushButton("🚀 Run Full Pipeline")
        self.run_full_btn.clicked.connect(self._run_full_pipeline)
        btn_row.addWidget(self.run_full_btn)

        self.run_on_existing_btn = QPushButton("📋 Run on Existing Jobs")
        self.run_on_existing_btn.setObjectName("secondaryButton")
        self.run_on_existing_btn.clicked.connect(self._run_on_existing)
        btn_row.addWidget(self.run_on_existing_btn)

        self.cancel_btn = QPushButton("⏹ Cancel")
        self.cancel_btn.setObjectName("dangerButton")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel)
        btn_row.addWidget(self.cancel_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        # ── Progress ──
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 0)
        layout.addWidget(self.progress_bar)

        # ── Results Splitter ──
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Results table
        table_widget = QWidget()
        table_layout = QVBoxLayout(table_widget)
        table_layout.setContentsMargins(0, 0, 0, 0)

        self.status_label = QLabel("Ready — select a resume and click Run.")
        self.status_label.setObjectName("subtitleLabel")
        table_layout.addWidget(self.status_label)

        self.results_table = QTableWidget()
        self.results_table.setColumnCount(5)
        self.results_table.setHorizontalHeaderLabels(["Title", "Company", "Score", "Status", "Folder"])
        self.results_table.horizontalHeader().setStretchLastSection(True)
        self.results_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.results_table.setAlternatingRowColors(True)
        self.results_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table_layout.addWidget(self.results_table)

        splitter.addWidget(table_widget)

        # Log output
        self.log_browser = QTextBrowser()
        self.log_browser.setStyleSheet(
            "QTextBrowser { background: #0f172a; color: #e2e8f0; "
            "font-family: Consolas; font-size: 11px; border-radius: 6px; padding: 8px; }"
        )
        self.log_browser.setPlaceholderText("Pipeline log output will appear here...")
        splitter.addWidget(self.log_browser)

        splitter.setSizes([500, 400])
        layout.addWidget(splitter, 1)

    def refresh_data(self):
        """Reload resumes and templates."""
        self.resume_combo.clear()
        all_resumes = queries.get_resumes_by_category()
        categories = {c["id"]: c["name"] for c in queries.get_all_categories()}
        for r in all_resumes:
            cat_name = categories.get(r.get("category_id"), "Uncategorized")
            label = f"{r['name']} ({cat_name})"
            if r.get("is_default"):
                label += " ⭐"
            self.resume_combo.addItem(label, r["id"])

    def update_settings(self, settings: AppSettings):
        self.settings = settings

    def _load_templates(self):
        """Load cover letter templates from data/templates/."""
        from config import TEMPLATES_DIR
        templates_dir = Path(TEMPLATES_DIR)
        if templates_dir.exists():
            for f in templates_dir.glob("*.docx"):
                self.template_combo.addItem(f.stem, str(f))

    def _get_selected_locations(self) -> list[str]:
        return [loc for loc, cb in self.location_checks.items() if cb.isChecked()]

    def _get_selected_sources(self) -> list[str]:
        return [src.lower() for src, cb in self.source_checks.items() if cb.isChecked()]

    def _run_full_pipeline(self):
        """Step 1: Search for jobs, then run pipeline on results."""
        resume_id = self.resume_combo.currentData()
        if not resume_id:
            QMessageBox.warning(self, "No Resume", "Please select a resume first.")
            return

        locations = self._get_selected_locations()
        if not locations:
            QMessageBox.warning(self, "No Locations", "Select at least one location.")
            return

        sources = self._get_selected_sources()
        if not sources:
            QMessageBox.warning(self, "No Sources", "Select at least one job source.")
            return

        # Get keywords from input or from resume
        keywords = self.keywords_edit.text().strip()
        if not keywords:
            resume = queries.get_resume_by_id(resume_id)
            if resume and resume.get("parsed_text"):
                # Use category name as search keywords
                categories = {c["id"]: c["name"] for c in queries.get_all_categories()}
                cat_name = categories.get(resume.get("category_id"), "")
                keywords = cat_name if cat_name else "software engineer"
            else:
                keywords = "software engineer"

        self._set_running(True)
        self.log_browser.clear()
        self.results_table.setRowCount(0)
        self._log(f"Starting search: '{keywords}' in {locations} via {sources}")

        self._search_worker = SearchWorker(
            settings=self.settings,
            keywords=keywords,
            locations=locations,
            sources=sources,
            hide_citizen_only=True,
            max_days_old=self.days_old_spin.value(),
        )
        self._search_worker.progress.connect(self._log)
        self._search_worker.finished_search.connect(self._on_search_done)
        self._search_worker.start()

    def _run_on_existing(self):
        """Run pipeline on jobs already in the database."""
        resume_id = self.resume_combo.currentData()
        if not resume_id:
            QMessageBox.warning(self, "No Resume", "Please select a resume first.")
            return

        jobs = queries.get_all_jobs(hide_citizen_pr_only=True)
        if not jobs:
            QMessageBox.warning(self, "No Jobs", "No jobs in database. Run a search first.")
            return

        job_ids = [j["id"] for j in jobs]
        self._log(f"Running pipeline on {len(job_ids)} existing jobs from database")
        self._start_pipeline(resume_id, job_ids)

    def _on_search_done(self, results: list):
        """Search finished — now run the pipeline on found jobs."""
        self._found_jobs = results
        if not results:
            self._log("No new jobs found. Try broadening your search.")
            self._set_running(False)
            return

        job_ids = [j["id"] for j in results if j.get("id")]
        self._log(f"Found {len(job_ids)} new jobs. Starting scoring & generation...")
        resume_id = self.resume_combo.currentData()
        self._start_pipeline(resume_id, job_ids)

    def _start_pipeline(self, resume_id: int, job_ids: list[int]):
        """Start the pipeline worker."""
        self._set_running(True)
        template_path = self.template_combo.currentData() or ""

        self._pipeline_worker = PipelineWorker(
            settings=self.settings,
            resume_id=resume_id,
            job_ids=job_ids,
            score_threshold=self.threshold_spin.value(),
            template_path=template_path,
        )
        self._pipeline_worker.progress.connect(self._log)
        self._pipeline_worker.job_processed.connect(self._on_job_processed)
        self._pipeline_worker.finished_pipeline.connect(self._on_pipeline_done)
        self._pipeline_worker.error.connect(self._on_pipeline_error)
        self._pipeline_worker.start()

    def _on_job_processed(self, result: dict):
        """Add a processed job to the results table."""
        row = self.results_table.rowCount()
        self.results_table.insertRow(row)
        self.results_table.setItem(row, 0, QTableWidgetItem(result.get("title", "")))
        self.results_table.setItem(row, 1, QTableWidgetItem(result.get("company", "")))
        self.results_table.setItem(row, 2, QTableWidgetItem(f"{result.get('score', 0)}/100"))
        self.results_table.setItem(row, 3, QTableWidgetItem("✅ Done"))
        self.results_table.setItem(row, 4, QTableWidgetItem(result.get("folder", "")))

    def _on_pipeline_done(self, summary: dict):
        """Pipeline finished."""
        self._log(
            f"\n{'='*50}\n"
            f"PIPELINE COMPLETE\n"
            f"  Total jobs:  {summary.get('total', 0)}\n"
            f"  Scored:      {summary.get('scored', 0)}\n"
            f"  Processed:   {summary.get('processed', 0)} (cover letter + ATS resume)\n"
            f"  Skipped:     {summary.get('skipped', 0)} (below threshold)\n"
            f"  Errors:      {summary.get('errors', 0)}\n"
            f"{'='*50}"
        )
        self.status_label.setText(
            f"Done — {summary.get('processed', 0)} applications generated, "
            f"{summary.get('skipped', 0)} skipped"
        )
        self._set_running(False)

    def _on_pipeline_error(self, error_msg: str):
        """Pipeline encountered a fatal error."""
        self._log(f"ERROR: {error_msg}")
        self.status_label.setText(f"Error: {error_msg}")
        self._set_running(False)
        QMessageBox.critical(self, "Pipeline Error", error_msg)

    def _cancel(self):
        """Cancel running operations."""
        if self._search_worker and self._search_worker.isRunning():
            self._search_worker.cancel()
        if self._pipeline_worker and self._pipeline_worker.isRunning():
            self._pipeline_worker.cancel()
        self._log("Cancelling...")

    def _set_running(self, running: bool):
        """Toggle UI state between running and idle."""
        self.run_full_btn.setEnabled(not running)
        self.run_on_existing_btn.setEnabled(not running)
        self.cancel_btn.setEnabled(running)
        self.progress_bar.setVisible(running)
        if running:
            self.status_label.setText("Running...")

    def _log(self, message: str):
        """Append message to the log browser."""
        self.log_browser.append(message)
        # Auto-scroll to bottom
        scrollbar = self.log_browser.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
