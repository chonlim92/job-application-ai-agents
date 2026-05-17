"""
Main application window with tab-based navigation.
"""
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QMenuBar, QStatusBar,
    QWidget, QVBoxLayout, QLabel, QMessageBox, QSplitter,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction

from config import AppSettings, load_settings, save_settings
from ui.dialogs.settings_dialog import SettingsDialog
from ui.tabs.job_search_tab import JobSearchTab
from ui.tabs.resume_tab import ResumeTab
from ui.tabs.cover_letter_tab import CoverLetterTab
from ui.tabs.tracking_tab import TrackingTab
from ui.tabs.reports_tab import ReportsTab
from ui.tabs.pipeline_tab import PipelineTab
from ui.widgets.log_panel import LogPanel


class MainWindow(QMainWindow):
    def __init__(self, settings: AppSettings):
        super().__init__()
        self.settings = settings
        self.setWindowTitle("Job Application AI Agent")
        self.setMinimumSize(1200, 800)
        self.resize(1400, 900)

        self._build_menu()
        self._build_tabs()
        self._build_status_bar()

    def _build_menu(self):
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        settings_action = QAction("⚙ &Settings...", self)
        settings_action.setShortcut("Ctrl+,")
        settings_action.triggered.connect(self._open_settings)
        file_menu.addAction(settings_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("&View")
        self.toggle_log_action = QAction("Show &Log Panel", self)
        self.toggle_log_action.setShortcut("Ctrl+L")
        self.toggle_log_action.setCheckable(True)
        self.toggle_log_action.setChecked(False)
        self.toggle_log_action.triggered.connect(self._toggle_log_panel)
        view_menu.addAction(self.toggle_log_action)

        # Help menu
        help_menu = menubar.addMenu("&Help")
        about_action = QAction("&About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _build_tabs(self):
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabPosition(QTabWidget.TabPosition.North)

        self.job_search_tab = JobSearchTab(self.settings)
        self.resume_tab = ResumeTab(self.settings)
        self.cover_letter_tab = CoverLetterTab(self.settings)
        self.tracking_tab = TrackingTab(self.settings)
        self.reports_tab = ReportsTab(self.settings)
        self.pipeline_tab = PipelineTab(self.settings)

        self.tabs.addTab(self.pipeline_tab, "🚀  Pipeline")
        self.tabs.addTab(self.job_search_tab, "🔍  Job Search")
        self.tabs.addTab(self.resume_tab, "📄  Resumes")
        self.tabs.addTab(self.cover_letter_tab, "✉  Cover Letters")
        self.tabs.addTab(self.tracking_tab, "📊  Tracking")
        self.tabs.addTab(self.reports_tab, "📈  Reports")

        # Refresh data when switching tabs
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # Wrap in a container with padding
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(12, 8, 12, 4)
        layout.addWidget(self.tabs, 1)

        # Log panel (collapsible, at the bottom)
        self.log_panel = LogPanel()
        layout.addWidget(self.log_panel)

        self.setCentralWidget(container)

    def _build_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def _on_tab_changed(self, index: int):
        tab = self.tabs.widget(index)
        if hasattr(tab, "refresh_data"):
            tab.refresh_data()

    def _open_settings(self):
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec():
            self.settings = dialog.get_settings()
            # Propagate settings to all tabs
            for i in range(self.tabs.count()):
                tab = self.tabs.widget(i)
                if hasattr(tab, "update_settings"):
                    tab.update_settings(self.settings)
            self.status_bar.showMessage("Settings saved", 3000)

    def _show_about(self):
        QMessageBox.about(
            self,
            "About Job Application AI Agent",
            "<h3>Job Application AI Agent</h3>"
            "<p>Automated job search, resume management, cover letter generation, "
            "and application tracking with AI-powered matching.</p>"
            "<p>Built with PyQt6 + OpenAI GPT</p>"
        )

    def update_status(self, message: str, timeout: int = 5000):
        """Update status bar message."""
        self.status_bar.showMessage(message, timeout)

    def _toggle_log_panel(self, checked: bool):
        self.log_panel.setVisible(checked)
        if checked and self.log_panel._collapsed:
            self.log_panel._toggle()

    def closeEvent(self, event):
        self.log_panel.remove_handler()
        super().closeEvent(event)
