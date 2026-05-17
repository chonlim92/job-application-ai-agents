"""
Settings dialog for API keys, LinkedIn config, search preferences, and custom sources.
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QSpinBox, QCheckBox, QPushButton,
    QFormLayout, QGroupBox, QTextEdit, QListWidget, QListWidgetItem,
    QMessageBox, QFileDialog, QComboBox,
)
from PyQt6.QtCore import Qt
from config import AppSettings, LinkedInConfig, SearchConfig


class SettingsDialog(QDialog):
    def __init__(self, settings: AppSettings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Settings")
        self.setMinimumSize(650, 550)
        self._build_ui()
        self._load_settings()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        tabs = QTabWidget()
        tabs.addTab(self._build_api_tab(), "API Keys")
        tabs.addTab(self._build_linkedin_tab(), "LinkedIn")
        tabs.addTab(self._build_search_tab(), "Search")
        tabs.addTab(self._build_schedule_tab(), "Scheduling")
        tabs.addTab(self._build_custom_sources_tab(), "Custom Sources")
        layout.addWidget(tabs)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("secondaryButton")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self._save_and_accept)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def _build_api_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)
        layout.setSpacing(12)

        self.openai_key_edit = QLineEdit()
        self.openai_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.openai_key_edit.setPlaceholderText("sk-...")
        layout.addRow("OpenAI API Key:", self.openai_key_edit)

        self.jsearch_key_edit = QLineEdit()
        self.jsearch_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.jsearch_key_edit.setPlaceholderText("RapidAPI key for JSearch")
        layout.addRow("JSearch API Key:", self.jsearch_key_edit)

        self.adzuna_id_edit = QLineEdit()
        self.adzuna_id_edit.setPlaceholderText("Adzuna App ID")
        layout.addRow("Adzuna App ID:", self.adzuna_id_edit)

        self.adzuna_key_edit = QLineEdit()
        self.adzuna_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.adzuna_key_edit.setPlaceholderText("Adzuna API Key")
        layout.addRow("Adzuna API Key:", self.adzuna_key_edit)

        note = QLabel("API keys can also be set via environment variables:\n"
                       "OPENAI_API_KEY, JSEARCH_API_KEY, ADZUNA_APP_ID, ADZUNA_API_KEY")
        note.setStyleSheet("color: #666; font-size: 11px;")
        note.setWordWrap(True)
        layout.addRow(note)

        return widget

    def _build_linkedin_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Credentials
        cred_group = QGroupBox("Credentials")
        cred_layout = QFormLayout(cred_group)

        self.li_email_edit = QLineEdit()
        self.li_email_edit.setPlaceholderText("LinkedIn email")
        cred_layout.addRow("Email:", self.li_email_edit)

        self.li_password_edit = QLineEdit()
        self.li_password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.li_password_edit.setPlaceholderText("LinkedIn password (stored in memory only)")
        cred_layout.addRow("Password:", self.li_password_edit)

        warn = QLabel("⚠ Password is NOT saved to disk. You'll need to re-enter it each session.")
        warn.setStyleSheet("color: #e65100; font-size: 11px;")
        warn.setWordWrap(True)
        cred_layout.addRow(warn)
        layout.addWidget(cred_group)

        # Safety settings
        safety_group = QGroupBox("Anti-Flagging Safety Settings")
        safety_layout = QFormLayout(safety_group)

        self.li_max_daily = QSpinBox()
        self.li_max_daily.setRange(10, 500)
        self.li_max_daily.setValue(200)
        safety_layout.addRow("Max requests/day:", self.li_max_daily)

        self.li_max_session = QSpinBox()
        self.li_max_session.setRange(5, 100)
        self.li_max_session.setValue(50)
        safety_layout.addRow("Max requests/session:", self.li_max_session)

        self.li_min_delay = QSpinBox()
        self.li_min_delay.setRange(1, 30)
        self.li_min_delay.setValue(5)
        self.li_min_delay.setSuffix(" sec")
        safety_layout.addRow("Min delay between requests:", self.li_min_delay)

        self.li_max_delay = QSpinBox()
        self.li_max_delay.setRange(5, 60)
        self.li_max_delay.setValue(15)
        self.li_max_delay.setSuffix(" sec")
        safety_layout.addRow("Max delay between requests:", self.li_max_delay)

        self.li_cooldown = QSpinBox()
        self.li_cooldown.setRange(5, 120)
        self.li_cooldown.setValue(30)
        self.li_cooldown.setSuffix(" min")
        safety_layout.addRow("Session cooldown:", self.li_cooldown)

        layout.addWidget(safety_group)
        layout.addStretch()
        return widget

    def _build_search_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        layout.addWidget(QLabel("Keywords per category (one per line):"))

        self.keywords_editors = {}
        kw_tabs = QTabWidget()
        for category, keywords in self.settings.search.keywords_per_category.items():
            editor = QTextEdit()
            editor.setPlainText("\n".join(keywords))
            editor.setMaximumHeight(120)
            kw_tabs.addTab(editor, category)
            self.keywords_editors[category] = editor
        layout.addWidget(kw_tabs)

        # Excluded companies
        excl_group = QGroupBox("Excluded Companies (one per line)")
        excl_layout = QVBoxLayout(excl_group)
        self.excluded_edit = QTextEdit()
        self.excluded_edit.setMaximumHeight(80)
        excl_layout.addWidget(self.excluded_edit)
        layout.addWidget(excl_group)

        # Proxy
        proxy_layout = QFormLayout()
        self.proxy_edit = QLineEdit()
        self.proxy_edit.setPlaceholderText("http://proxy:port (optional)")
        proxy_layout.addRow("Proxy URL:", self.proxy_edit)
        layout.addLayout(proxy_layout)

        layout.addStretch()
        return widget

    def _build_schedule_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)

        self.schedule_enabled = QCheckBox("Enable scheduled job search")
        layout.addRow(self.schedule_enabled)

        self.schedule_interval = QSpinBox()
        self.schedule_interval.setRange(1, 24)
        self.schedule_interval.setValue(4)
        self.schedule_interval.setSuffix(" hours")
        layout.addRow("Search interval:", self.schedule_interval)

        note = QLabel("When enabled, the app will automatically search for new jobs\n"
                       "at the specified interval while the application is running.")
        note.setStyleSheet("color: #666; font-size: 11px;")
        note.setWordWrap(True)
        layout.addRow(note)

        return widget

    def _build_custom_sources_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        layout.addWidget(QLabel("Add custom job posting websites to scrape:"))

        self.sources_list = QListWidget()
        layout.addWidget(self.sources_list)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Add Source")
        add_btn.clicked.connect(self._add_custom_source)
        btn_layout.addWidget(add_btn)

        remove_btn = QPushButton("Remove")
        remove_btn.setObjectName("dangerButton")
        remove_btn.clicked.connect(self._remove_custom_source)
        btn_layout.addWidget(remove_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Form for new source
        self.source_form_group = QGroupBox("Source Details")
        form = QFormLayout(self.source_form_group)

        self.source_name_edit = QLineEdit()
        self.source_name_edit.setPlaceholderText("e.g., NVIDIA Careers")
        form.addRow("Name:", self.source_name_edit)

        self.source_url_edit = QLineEdit()
        self.source_url_edit.setPlaceholderText("e.g., https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite")
        form.addRow("Base URL:", self.source_url_edit)

        self.source_search_pattern = QLineEdit()
        self.source_search_pattern.setPlaceholderText("e.g., /search?q={keywords}&location={location}")
        form.addRow("Search URL pattern:", self.source_search_pattern)

        # CSS selectors
        self.sel_job_list = QLineEdit()
        self.sel_job_list.setPlaceholderText("e.g., .job-listing, article.job-card")
        form.addRow("Job list selector:", self.sel_job_list)

        self.sel_title = QLineEdit()
        self.sel_title.setPlaceholderText("e.g., h3.title, .job-title a")
        form.addRow("Title selector:", self.sel_title)

        self.sel_company = QLineEdit()
        self.sel_company.setPlaceholderText("e.g., .company-name")
        form.addRow("Company selector:", self.sel_company)

        self.sel_location = QLineEdit()
        self.sel_location.setPlaceholderText("e.g., .location")
        form.addRow("Location selector:", self.sel_location)

        self.sel_link = QLineEdit()
        self.sel_link.setPlaceholderText("e.g., a.job-link (href attribute)")
        form.addRow("Link selector:", self.sel_link)

        # Advanced mode
        adv_group = QGroupBox("Advanced Mode (optional)")
        adv_layout = QFormLayout(adv_group)
        self.scraper_script_edit = QLineEdit()
        self.scraper_script_edit.setPlaceholderText("Path to custom Python scraper script")
        browse_btn = QPushButton("Browse...")
        browse_btn.setObjectName("secondaryButton")
        browse_btn.clicked.connect(self._browse_scraper_script)
        script_row = QHBoxLayout()
        script_row.addWidget(self.scraper_script_edit)
        script_row.addWidget(browse_btn)
        adv_layout.addRow("Scraper script:", script_row)
        form.addRow(adv_group)

        layout.addWidget(self.source_form_group)

        return widget

    def _add_custom_source(self):
        name = self.source_name_edit.text().strip()
        url = self.source_url_edit.text().strip()
        if not name or not url:
            QMessageBox.warning(self, "Missing Info", "Please enter both name and base URL.")
            return
        from database.queries import add_custom_source
        selectors = {
            "job_list": self.sel_job_list.text().strip(),
            "title": self.sel_title.text().strip(),
            "company": self.sel_company.text().strip(),
            "location": self.sel_location.text().strip(),
            "link": self.sel_link.text().strip(),
        }
        add_custom_source(
            name=name,
            base_url=url,
            search_url_pattern=self.source_search_pattern.text().strip(),
            selectors=selectors,
            scraper_script_path=self.scraper_script_edit.text().strip(),
        )
        self.sources_list.addItem(f"{name} — {url}")
        # Clear form
        for edit in [self.source_name_edit, self.source_url_edit, self.source_search_pattern,
                     self.sel_job_list, self.sel_title, self.sel_company, self.sel_location,
                     self.sel_link, self.scraper_script_edit]:
            edit.clear()

    def _remove_custom_source(self):
        current = self.sources_list.currentItem()
        if current:
            row = self.sources_list.row(current)
            self.sources_list.takeItem(row)

    def _browse_scraper_script(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Scraper Script", "", "Python Files (*.py)"
        )
        if path:
            self.scraper_script_edit.setText(path)

    def _load_settings(self):
        s = self.settings
        self.openai_key_edit.setText(s.openai_api_key)
        self.jsearch_key_edit.setText(s.jsearch_api_key)
        self.adzuna_id_edit.setText(s.adzuna_app_id)
        self.adzuna_key_edit.setText(s.adzuna_api_key)

        self.li_email_edit.setText(s.linkedin.email)
        self.li_password_edit.setText(s.linkedin.password)
        self.li_max_daily.setValue(s.linkedin.max_requests_per_day)
        self.li_max_session.setValue(s.linkedin.max_requests_per_session)
        self.li_min_delay.setValue(s.linkedin.min_delay_seconds)
        self.li_max_delay.setValue(s.linkedin.max_delay_seconds)
        self.li_cooldown.setValue(s.linkedin.session_cooldown_minutes)

        self.excluded_edit.setPlainText("\n".join(s.search.excluded_companies))
        self.proxy_edit.setText(s.search.proxy_url)

        self.schedule_enabled.setChecked(s.enable_scheduled_search)
        self.schedule_interval.setValue(s.search_interval_hours)

        # Load custom sources from DB
        from database.queries import get_active_custom_sources
        for src in get_active_custom_sources():
            self.sources_list.addItem(f"{src['name']} — {src['base_url']}")

    def _save_and_accept(self):
        s = self.settings
        s.openai_api_key = self.openai_key_edit.text().strip()
        s.jsearch_api_key = self.jsearch_key_edit.text().strip()
        s.adzuna_app_id = self.adzuna_id_edit.text().strip()
        s.adzuna_api_key = self.adzuna_key_edit.text().strip()

        s.linkedin.email = self.li_email_edit.text().strip()
        s.linkedin.password = self.li_password_edit.text().strip()
        s.linkedin.max_requests_per_day = self.li_max_daily.value()
        s.linkedin.max_requests_per_session = self.li_max_session.value()
        s.linkedin.min_delay_seconds = self.li_min_delay.value()
        s.linkedin.max_delay_seconds = self.li_max_delay.value()
        s.linkedin.session_cooldown_minutes = self.li_cooldown.value()

        # Update keywords
        for category, editor in self.keywords_editors.items():
            keywords = [k.strip() for k in editor.toPlainText().split("\n") if k.strip()]
            s.search.keywords_per_category[category] = keywords

        s.search.excluded_companies = [
            c.strip() for c in self.excluded_edit.toPlainText().split("\n") if c.strip()
        ]
        s.search.proxy_url = self.proxy_edit.text().strip()

        s.enable_scheduled_search = self.schedule_enabled.isChecked()
        s.search_interval_hours = self.schedule_interval.value()

        from config import save_settings
        save_settings(s)
        self.accept()

    def get_settings(self) -> AppSettings:
        return self.settings
