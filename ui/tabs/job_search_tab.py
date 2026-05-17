"""
Job Search tab — search form, results table, and job detail panel.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel,
    QLineEdit, QComboBox, QCheckBox, QPushButton, QProgressBar,
    QTableView, QTextBrowser, QGroupBox, QFormLayout, QMessageBox,
    QHeaderView, QAbstractItemView, QSpinBox,
)
from PyQt6.QtCore import Qt, QSortFilterProxyModel, QModelIndex
from PyQt6.QtGui import QStandardItemModel, QStandardItem

from config import AppSettings, TARGET_LOCATIONS
from services.job_search_service import SearchWorker


class JobSearchTab(QWidget):
    def __init__(self, settings: AppSettings):
        super().__init__()
        self.settings = settings
        self.search_worker = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        # ── Search Form ──
        search_group = QGroupBox("Search Parameters")
        search_layout = QVBoxLayout(search_group)

        # Row 1: Keywords + Category
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Keywords:"))
        self.keywords_edit = QLineEdit()
        self.keywords_edit.setPlaceholderText("e.g., autonomous driving engineer")
        self.keywords_edit.returnPressed.connect(self._start_search)
        row1.addWidget(self.keywords_edit, 3)

        row1.addWidget(QLabel("Category:"))
        self.category_combo = QComboBox()
        self.category_combo.addItem("All Categories", "")
        for cat in self.settings.search.keywords_per_category:
            self.category_combo.addItem(cat, cat)
        row1.addWidget(self.category_combo, 1)
        search_layout.addLayout(row1)

        # Row 2: Locations
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Locations:"))
        self.location_checks = {}
        for loc in TARGET_LOCATIONS:
            cb = QCheckBox(loc["country"])
            cb.setChecked(True)
            self.location_checks[loc["country"]] = cb
            row2.addWidget(cb)
        row2.addStretch()
        search_layout.addLayout(row2)

        # Row 3: Sources
        row3 = QHBoxLayout()
        row3.addWidget(QLabel("Sources:"))
        self.source_checks = {}
        for source in ["LinkedIn", "Indeed", "Glassdoor", "Google", "ZipRecruiter", "JSearch", "Adzuna", "Greenhouse", "Custom"]:
            cb = QCheckBox(source)
            cb.setChecked(source in ("LinkedIn", "Indeed", "Google"))
            if source == "LinkedIn":
                cb.setToolTip("Scrapes LinkedIn public job listings via python-jobspy — no login required, no account risk")
            self.source_checks[source] = cb
            row3.addWidget(cb)
        row3.addStretch()
        search_layout.addLayout(row3)

        # Row 4: Filters + Search button
        row4 = QHBoxLayout()
        self.hide_citizen_only = QCheckBox("Hide citizen/PR-only jobs")
        self.hide_citizen_only.setChecked(True)
        self.hide_citizen_only.toggled.connect(self._apply_filters)
        row4.addWidget(self.hide_citizen_only)

        row4.addWidget(QLabel("Posted within:"))
        self.days_old_spin = QSpinBox()
        self.days_old_spin.setRange(1, 365)
        self.days_old_spin.setValue(30)
        self.days_old_spin.setSuffix(" days")
        self.days_old_spin.setToolTip("Only return jobs posted within this many days")
        row4.addWidget(self.days_old_spin)

        row4.addStretch()

        self.search_btn = QPushButton("🔍 Search Now")
        self.search_btn.clicked.connect(self._start_search)
        row4.addWidget(self.search_btn)

        self.load_db_btn = QPushButton("Load from DB")
        self.load_db_btn.setObjectName("secondaryButton")
        self.load_db_btn.clicked.connect(self._load_from_db)
        row4.addWidget(self.load_db_btn)
        search_layout.addLayout(row4)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 0)  # Indeterminate
        search_layout.addWidget(self.progress_bar)

        self.progress_label = QLabel("")
        self.progress_label.setObjectName("subtitleLabel")
        search_layout.addWidget(self.progress_label)

        layout.addWidget(search_group)

        # ── Results Area (splitter: table | detail) ──
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Results table
        table_widget = QWidget()
        table_layout = QVBoxLayout(table_widget)
        table_layout.setContentsMargins(0, 0, 0, 0)

        self.results_count_label = QLabel("No results")
        table_layout.addWidget(self.results_count_label)

        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels([
            "Title", "Company", "Location", "Source", "Salary", "Visa", "Score", "Date"
        ])

        self.proxy_model = QSortFilterProxyModel()
        self.proxy_model.setSourceModel(self.model)
        self.proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.proxy_model.setFilterKeyColumn(-1)  # Search all columns

        self.table = QTableView()
        self.table.setModel(self.proxy_model)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.selectionModel().selectionChanged.connect(self._on_selection_changed)
        table_layout.addWidget(self.table)

        # Action buttons
        btn_row = QHBoxLayout()
        self.save_btn = QPushButton("💾 Save to Tracking")
        self.save_btn.clicked.connect(self._save_to_tracking)
        self.save_btn.setEnabled(False)
        btn_row.addWidget(self.save_btn)

        filter_edit = QLineEdit()
        filter_edit.setPlaceholderText("🔎 Filter results...")
        filter_edit.textChanged.connect(self.proxy_model.setFilterFixedString)
        btn_row.addWidget(filter_edit)
        table_layout.addLayout(btn_row)

        splitter.addWidget(table_widget)

        # Detail panel
        detail_widget = QWidget()
        detail_layout = QVBoxLayout(detail_widget)
        detail_layout.setContentsMargins(0, 0, 0, 0)

        self.detail_title = QLabel("Select a job to view details")
        self.detail_title.setObjectName("sectionTitle")
        self.detail_title.setWordWrap(True)
        detail_layout.addWidget(self.detail_title)

        self.detail_meta = QLabel("")
        self.detail_meta.setWordWrap(True)
        self.detail_meta.setObjectName("subtitleLabel")
        detail_layout.addWidget(self.detail_meta)

        self.detail_browser = QTextBrowser()
        self.detail_browser.setOpenExternalLinks(True)
        detail_layout.addWidget(self.detail_browser)

        splitter.addWidget(detail_widget)
        splitter.setSizes([600, 400])

        layout.addWidget(splitter, 1)

    def _get_selected_locations(self) -> list[str]:
        return [loc for loc, cb in self.location_checks.items() if cb.isChecked()]

    def _get_selected_sources(self) -> list[str]:
        return [src.lower() for src, cb in self.source_checks.items() if cb.isChecked()]

    def _start_search(self):
        keywords = self.keywords_edit.text().strip()
        if not keywords:
            # Use category keywords if no manual input
            category = self.category_combo.currentData()
            if category and category in self.settings.search.keywords_per_category:
                keywords = self.settings.search.keywords_per_category[category][0]
            else:
                QMessageBox.warning(self, "Missing Input", "Please enter search keywords.")
                return

        locations = self._get_selected_locations()
        if not locations:
            QMessageBox.warning(self, "Missing Input", "Please select at least one location.")
            return

        sources = self._get_selected_sources()
        if not sources:
            QMessageBox.warning(self, "Missing Input", "Please select at least one source.")
            return

        self.search_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_label.setText("Starting search...")

        self.search_worker = SearchWorker(
            settings=self.settings,
            keywords=keywords,
            locations=locations,
            sources=sources,
            hide_citizen_only=self.hide_citizen_only.isChecked(),
            max_days_old=self.days_old_spin.value(),
        )
        self.search_worker.progress.connect(self._on_search_progress)
        self.search_worker.finished_search.connect(self._on_search_finished)
        self.search_worker.start()

    def _on_search_progress(self, message: str):
        self.progress_label.setText(message)

    def _on_search_finished(self, results: list):
        self.search_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setText(f"Found {len(results)} jobs")
        self._populate_table(results)

    def _on_search_error(self, error_msg: str):
        self.search_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setText(f"Error: {error_msg}")
        QMessageBox.critical(self, "Search Error", error_msg)

    def _load_from_db(self):
        """Load existing jobs from database."""
        from database.queries import get_all_jobs
        hide = self.hide_citizen_only.isChecked()
        jobs = get_all_jobs(hide_citizen_pr_only=hide)
        self._populate_table(jobs)
        self.progress_label.setText(f"Loaded {len(jobs)} jobs from database")

    def _populate_table(self, jobs: list):
        self.model.removeRows(0, self.model.rowCount())
        self._jobs_data = {i: job for i, job in enumerate(jobs)}

        for i, job in enumerate(jobs):
            title_item = QStandardItem(job.get("title", ""))
            title_item.setData(i, Qt.ItemDataRole.UserRole)  # Store index

            company_item = QStandardItem(job.get("company", ""))
            location_item = QStandardItem(job.get("location", ""))
            source_item = QStandardItem(job.get("source", ""))

            # Salary
            salary = ""
            if job.get("salary_min") or job.get("salary_max"):
                curr = job.get("salary_currency", "")
                lo = f"{job['salary_min']:,.0f}" if job.get("salary_min") else "?"
                hi = f"{job['salary_max']:,.0f}" if job.get("salary_max") else "?"
                salary = f"{curr} {lo} - {hi}".strip()
            salary_item = QStandardItem(salary)

            # Visa status
            visa = job.get("visa_friendly")
            if visa == 1:
                visa_text = "✅ Friendly"
            elif visa == 0:
                visa_text = "❌ Restricted"
            else:
                visa_text = "🟡 Unknown"
            if job.get("citizen_pr_only"):
                visa_text = "❌ Citizen/PR Only"
            visa_item = QStandardItem(visa_text)

            score = job.get("match_score")
            score_item = QStandardItem(f"{score:.0f}%" if score is not None else "—")

            date_item = QStandardItem(job.get("discovered_at", "")[:10])

            self.model.appendRow([
                title_item, company_item, location_item, source_item,
                salary_item, visa_item, score_item, date_item,
            ])

        self.results_count_label.setText(f"{len(jobs)} jobs found")
        self._apply_filters()

    def _apply_filters(self):
        if self.hide_citizen_only.isChecked():
            self.proxy_model.setFilterKeyColumn(5)  # Visa column
            # We'll just use the full model filter approach
            self.proxy_model.setFilterKeyColumn(-1)

    def _on_selection_changed(self, selected, deselected):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            self.save_btn.setEnabled(False)
            return
        self.save_btn.setEnabled(True)

        proxy_idx = indexes[0]
        source_idx = self.proxy_model.mapToSource(proxy_idx)
        title_item = self.model.item(source_idx.row(), 0)
        if not title_item:
            return
        job_idx = title_item.data(Qt.ItemDataRole.UserRole)
        job = self._jobs_data.get(job_idx, {})

        self.detail_title.setText(job.get("title", ""))

        meta_parts = [
            f"<b>Company:</b> {job.get('company', '')}",
            f"<b>Location:</b> {job.get('location', '')}",
            f"<b>Source:</b> {job.get('source', '')}",
        ]
        if job.get("salary_min") or job.get("salary_max"):
            curr = job.get("salary_currency", "")
            lo = f"{job['salary_min']:,.0f}" if job.get("salary_min") else "?"
            hi = f"{job['salary_max']:,.0f}" if job.get("salary_max") else "?"
            meta_parts.append(f"<b>Salary:</b> {curr} {lo} - {hi}")
        if job.get("visa_notes"):
            meta_parts.append(f"<b>Visa:</b> {job['visa_notes']}")
        if job.get("url"):
            meta_parts.append(f'<b>URL:</b> <a href="{job["url"]}">{job["url"][:80]}...</a>')
        self.detail_meta.setText("<br>".join(meta_parts))

        desc = job.get("description", "No description available.")
        self.detail_browser.setHtml(f"<div style='font-size:13px;'>{desc}</div>")

    def _save_to_tracking(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return
        proxy_idx = indexes[0]
        source_idx = self.proxy_model.mapToSource(proxy_idx)
        title_item = self.model.item(source_idx.row(), 0)
        job_idx = title_item.data(Qt.ItemDataRole.UserRole)
        job = self._jobs_data.get(job_idx, {})

        job_id = job.get("id")
        if not job_id:
            QMessageBox.warning(self, "Error", "Job has no database ID. Search again to save.")
            return

        from database.queries import get_application_by_job, create_application
        if get_application_by_job(job_id):
            QMessageBox.information(self, "Already Tracked", "This job is already in your tracking pipeline.")
            return

        create_application(job_id=job_id)
        QMessageBox.information(self, "Saved", f"'{job['title']}' at {job['company']} added to tracking.")

    def refresh_data(self):
        pass

    def update_settings(self, settings: AppSettings):
        self.settings = settings
