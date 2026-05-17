"""
Application tracking tab — pipeline view, status management, and history.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableView, QComboBox, QPushButton, QTextEdit,
    QGroupBox, QHeaderView, QAbstractItemView,
    QMessageBox, QInputDialog, QSplitter,
)
from PyQt6.QtCore import Qt, QSortFilterProxyModel
from PyQt6.QtGui import QStandardItemModel, QStandardItem, QColor

from config import AppSettings, APPLICATION_STATUSES

STATUS_COLORS = {
    "saved": "#90caf9",
    "applied": "#81c784",
    "screening": "#fff176",
    "interview_1": "#ffb74d",
    "interview_2": "#ff8a65",
    "interview_3": "#ce93d8",
    "offer": "#4db6ac",
    "accepted": "#66bb6a",
    "rejected": "#ef5350",
    "withdrawn": "#bdbdbd",
    "ghosted": "#e0e0e0",
    "declined": "#a1887f",
}


class TrackingTab(QWidget):
    def __init__(self, settings: AppSettings):
        super().__init__()
        self.settings = settings
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        # ── Filter bar ──
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Filter by status:"))
        self.status_filter = QComboBox()
        self.status_filter.addItem("All Statuses", "")
        for status in APPLICATION_STATUSES:
            self.status_filter.addItem(status.replace("_", " ").title(), status)
        self.status_filter.currentIndexChanged.connect(self._apply_filter)
        filter_row.addWidget(self.status_filter)

        filter_row.addStretch()

        self.stats_label = QLabel("")
        self.stats_label.setStyleSheet("color: #555;")
        filter_row.addWidget(self.stats_label)

        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setObjectName("secondaryButton")
        refresh_btn.clicked.connect(self.refresh_data)
        filter_row.addWidget(refresh_btn)
        layout.addLayout(filter_row)

        # ── Main content splitter ──
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Applications table
        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels([
            "Title", "Company", "Location", "Status", "Salary",
            "Visa", "Applied Date", "Last Updated",
        ])

        self.proxy_model = QSortFilterProxyModel()
        self.proxy_model.setSourceModel(self.model)

        self.table = QTableView()
        self.table.setModel(self.proxy_model)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.selectionModel().selectionChanged.connect(self._on_selection_changed)
        splitter.addWidget(self.table)

        # Bottom panel: status update + history
        bottom = QWidget()
        bottom_layout = QHBoxLayout(bottom)

        # Status update
        update_group = QGroupBox("Update Status")
        update_layout = QVBoxLayout(update_group)

        status_row = QHBoxLayout()
        status_row.addWidget(QLabel("New Status:"))
        self.new_status_combo = QComboBox()
        for status in APPLICATION_STATUSES:
            self.new_status_combo.addItem(status.replace("_", " ").title(), status)
        status_row.addWidget(self.new_status_combo)
        update_layout.addLayout(status_row)

        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Add notes (optional)...")
        self.notes_edit.setMaximumHeight(60)
        update_layout.addWidget(self.notes_edit)

        update_btn = QPushButton("✅ Update Status")
        update_btn.clicked.connect(self._update_status)
        update_layout.addWidget(update_btn)

        open_folder_btn = QPushButton("📁 Open Application Folder")
        open_folder_btn.setObjectName("secondaryButton")
        open_folder_btn.clicked.connect(self._open_folder)
        update_layout.addWidget(open_folder_btn)

        bottom_layout.addWidget(update_group)

        # History
        history_group = QGroupBox("Status History")
        history_layout = QVBoxLayout(history_group)
        self.history_table = QTableView()
        self.history_model = QStandardItemModel()
        self.history_model.setHorizontalHeaderLabels(["From", "To", "Date", "Notes"])
        self.history_table.setModel(self.history_model)
        self.history_table.horizontalHeader().setStretchLastSection(True)
        history_layout.addWidget(self.history_table)
        bottom_layout.addWidget(history_group)

        splitter.addWidget(bottom)
        splitter.setSizes([500, 200])

        layout.addWidget(splitter, 1)

    def refresh_data(self):
        """Reload applications from database."""
        from database.queries import get_all_applications, get_application_stats

        status_filter = self.status_filter.currentData() or ""
        apps = get_all_applications(status_filter=status_filter)
        self._applications = apps

        self.model.removeRows(0, self.model.rowCount())
        for i, app in enumerate(apps):
            title_item = QStandardItem(app.get("title", ""))
            title_item.setData(i, Qt.ItemDataRole.UserRole)

            company_item = QStandardItem(app.get("company", ""))
            location_item = QStandardItem(app.get("location", ""))

            status = app.get("current_status", "saved")
            status_item = QStandardItem(status.replace("_", " ").title())
            color = STATUS_COLORS.get(status, "#ffffff")
            status_item.setBackground(QColor(color))

            # Salary
            salary = ""
            if app.get("salary_min") or app.get("salary_max"):
                curr = app.get("salary_currency", "")
                lo = f"{app['salary_min']:,.0f}" if app.get("salary_min") else "?"
                hi = f"{app['salary_max']:,.0f}" if app.get("salary_max") else "?"
                salary = f"{curr} {lo} - {hi}".strip()
            salary_item = QStandardItem(salary)

            visa = app.get("visa_friendly")
            visa_text = "✅" if visa == 1 else ("❌" if visa == 0 else "🟡")
            visa_item = QStandardItem(visa_text)

            applied_item = QStandardItem(app.get("applied_at", "")[:10] if app.get("applied_at") else "—")
            updated_item = QStandardItem(app.get("updated_at", "")[:10])

            self.model.appendRow([
                title_item, company_item, location_item, status_item,
                salary_item, visa_item, applied_item, updated_item,
            ])

        # Update stats
        stats = get_application_stats()
        total = stats.get("total_applications", 0)
        status_counts = stats.get("status_counts", {})
        active = sum(v for k, v in status_counts.items() if k not in ("rejected", "withdrawn", "ghosted", "declined"))
        self.stats_label.setText(f"Total: {total} | Active: {active} | Rejected: {status_counts.get('rejected', 0)}")

    def _apply_filter(self):
        self.refresh_data()

    def _on_selection_changed(self, selected, deselected):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return
        proxy_idx = indexes[0]
        source_idx = self.proxy_model.mapToSource(proxy_idx)
        title_item = self.model.item(source_idx.row(), 0)
        if not title_item:
            return
        app_idx = title_item.data(Qt.ItemDataRole.UserRole)
        app = self._applications[app_idx]

        # Set current status in combo
        status = app.get("current_status", "saved")
        idx = self.new_status_combo.findData(status)
        if idx >= 0:
            self.new_status_combo.setCurrentIndex(idx)

        # Load history
        self._load_history(app.get("id"))

    def _load_history(self, application_id: int):
        self.history_model.removeRows(0, self.history_model.rowCount())
        if not application_id:
            return

        from database.queries import get_status_history_for_application
        history = get_status_history_for_application(application_id)
        for h in history:
            from_item = QStandardItem(h.get("from_status", "—") or "—")
            to_item = QStandardItem(h.get("to_status", ""))
            to_color = STATUS_COLORS.get(h.get("to_status", ""), "#ffffff")
            to_item.setBackground(QColor(to_color))
            date_item = QStandardItem(h.get("changed_at", "")[:16])
            notes_item = QStandardItem(h.get("notes", ""))
            self.history_model.appendRow([from_item, to_item, date_item, notes_item])

    def _update_status(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            QMessageBox.warning(self, "No Selection", "Please select an application.")
            return

        proxy_idx = indexes[0]
        source_idx = self.proxy_model.mapToSource(proxy_idx)
        title_item = self.model.item(source_idx.row(), 0)
        app_idx = title_item.data(Qt.ItemDataRole.UserRole)
        app = self._applications[app_idx]

        new_status = self.new_status_combo.currentData()
        notes = self.notes_edit.toPlainText().strip()

        from database.queries import update_application_status
        update_application_status(app["id"], new_status, notes)
        self.notes_edit.clear()
        self.refresh_data()

    def _open_folder(self):
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return
        proxy_idx = indexes[0]
        source_idx = self.proxy_model.mapToSource(proxy_idx)
        title_item = self.model.item(source_idx.row(), 0)
        app_idx = title_item.data(Qt.ItemDataRole.UserRole)
        app = self._applications[app_idx]

        folder = app.get("folder_path", "")
        if folder:
            import subprocess
            subprocess.Popen(["explorer", folder])
        else:
            QMessageBox.information(self, "No Folder", "No application folder has been created yet.")

    def update_settings(self, settings: AppSettings):
        self.settings = settings
