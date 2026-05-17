"""
Reports tab — daily reports, Sankey diagram, and application statistics.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QDateEdit, QGroupBox, QTableView,
    QSplitter, QHeaderView, QAbstractItemView, QComboBox,
)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QStandardItemModel, QStandardItem

from config import AppSettings

try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


class ReportsTab(QWidget):
    def __init__(self, settings: AppSettings):
        super().__init__()
        self.settings = settings
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        # ── Controls ──
        controls = QHBoxLayout()

        controls.addWidget(QLabel("Report Date:"))
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        controls.addWidget(self.date_edit)

        self.chart_combo = QComboBox()
        self.chart_combo.addItems([
            "Application Funnel (Sankey)",
            "Status Distribution (Pie)",
            "Applications Over Time (Bar)",
            "Jobs by Country (Bar)",
            "Jobs by Source (Bar)",
        ])
        self.chart_combo.currentIndexChanged.connect(self._update_chart)
        controls.addWidget(self.chart_combo)

        load_btn = QPushButton("📊 Load Report")
        load_btn.clicked.connect(self._load_report)
        controls.addWidget(load_btn)

        generate_btn = QPushButton("📝 Generate Daily Report")
        generate_btn.clicked.connect(self._generate_report)
        controls.addWidget(generate_btn)

        controls.addStretch()
        layout.addLayout(controls)

        # ── Main content ──
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Chart area
        chart_group = QGroupBox("Visualization")
        chart_layout = QVBoxLayout(chart_group)

        if HAS_WEBENGINE:
            self.web_view = QWebEngineView()
            self.web_view.setMinimumHeight(350)
            chart_layout.addWidget(self.web_view)
        else:
            self.web_view = None
            chart_layout.addWidget(QLabel("Install PyQt6-WebEngine for interactive charts."))

        splitter.addWidget(chart_group)

        # New jobs table
        table_group = QGroupBox("New Jobs Found")
        table_layout = QVBoxLayout(table_group)

        self.report_label = QLabel("")
        table_layout.addWidget(self.report_label)

        self.jobs_model = QStandardItemModel()
        self.jobs_model.setHorizontalHeaderLabels([
            "Title", "Company", "Location", "Source", "Salary", "Visa", "Score",
        ])
        self.jobs_table = QTableView()
        self.jobs_table.setModel(self.jobs_model)
        self.jobs_table.setAlternatingRowColors(True)
        self.jobs_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.jobs_table.horizontalHeader().setStretchLastSection(True)
        self.jobs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        table_layout.addWidget(self.jobs_table)

        splitter.addWidget(table_group)
        splitter.setSizes([400, 300])

        layout.addWidget(splitter, 1)

        # ── Summary stats ──
        self.summary_group = QGroupBox("Summary Statistics")
        summary_layout = QHBoxLayout(self.summary_group)
        self.stat_labels = {}
        for name in ["Total Jobs", "Total Applications", "Active", "Rejected", "Response Rate"]:
            container = QVBoxLayout()
            value_label = QLabel("0")
            value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            value_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #1a73e8;")
            container.addWidget(value_label)
            name_label = QLabel(name)
            name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_label.setStyleSheet("font-size: 11px; color: #666;")
            container.addWidget(name_label)
            summary_layout.addLayout(container)
            self.stat_labels[name] = value_label
        layout.addWidget(self.summary_group)

    def refresh_data(self):
        self._update_stats()
        self._update_chart()

    def _update_stats(self):
        from database.queries import get_application_stats
        stats = get_application_stats()

        self.stat_labels["Total Jobs"].setText(str(stats.get("total_jobs", 0)))
        self.stat_labels["Total Applications"].setText(str(stats.get("total_applications", 0)))

        sc = stats.get("status_counts", {})
        active = sum(v for k, v in sc.items() if k not in ("rejected", "withdrawn", "ghosted", "declined"))
        self.stat_labels["Active"].setText(str(active))
        self.stat_labels["Rejected"].setText(str(sc.get("rejected", 0)))

        total_apps = stats.get("total_applications", 0)
        responded = sum(v for k, v in sc.items() if k not in ("saved", "applied", "ghosted"))
        rate = f"{(responded / total_apps * 100):.0f}%" if total_apps > 0 else "N/A"
        self.stat_labels["Response Rate"].setText(rate)

    def _update_chart(self, index=None):
        if not self.web_view:
            return

        chart_type = self.chart_combo.currentIndex()
        try:
            if chart_type == 0:
                self._render_sankey()
            elif chart_type == 1:
                self._render_pie()
            elif chart_type == 2:
                self._render_timeline()
            elif chart_type == 3:
                self._render_country_bar()
            elif chart_type == 4:
                self._render_source_bar()
        except Exception as e:
            self.web_view.setHtml(f"<p>Error rendering chart: {e}</p>")

    def _render_sankey(self):
        from database.queries import get_status_transitions
        transitions = get_status_transitions()

        if not transitions:
            self.web_view.setHtml("<p style='padding:20px;'>No status transitions recorded yet. Start tracking applications to see the funnel.</p>")
            return

        import plotly.graph_objects as go
        import plotly.io as pio

        labels = ["Saved", "Applied", "Screening", "Interview 1", "Interview 2",
                   "Interview 3", "Offer", "Accepted", "Rejected", "Withdrawn", "Ghosted", "Declined"]
        label_map = {s: i for i, s in enumerate([
            "saved", "applied", "screening", "interview_1", "interview_2",
            "interview_3", "offer", "accepted", "rejected", "withdrawn", "ghosted", "declined"
        ])}
        colors = ["#90caf9", "#81c784", "#fff176", "#ffb74d", "#ff8a65",
                  "#ce93d8", "#4db6ac", "#66bb6a", "#ef5350", "#bdbdbd", "#e0e0e0", "#a1887f"]

        source, target, value = [], [], []
        for t in transitions:
            s = label_map.get(t["from_status"])
            tgt = label_map.get(t["to_status"])
            if s is not None and tgt is not None:
                source.append(s)
                target.append(tgt)
                value.append(t["count"])

        fig = go.Figure(go.Sankey(
            node=dict(pad=15, thickness=20, label=labels, color=colors),
            link=dict(source=source, target=target, value=value, arrowlen=15),
        ))
        fig.update_layout(title_text="Application Pipeline Funnel", font_size=12, height=350, margin=dict(t=40, b=20))
        html = pio.to_html(fig, include_plotlyjs=True, full_html=True)
        self.web_view.setHtml(html)

    def _render_pie(self):
        from database.queries import get_application_stats
        import plotly.graph_objects as go
        import plotly.io as pio

        stats = get_application_stats()
        sc = stats.get("status_counts", {})
        if not sc:
            self.web_view.setHtml("<p>No applications yet.</p>")
            return

        labels = [k.replace("_", " ").title() for k in sc.keys()]
        values = list(sc.values())

        fig = go.Figure(go.Pie(labels=labels, values=values, hole=0.3))
        fig.update_layout(title_text="Status Distribution", height=350, margin=dict(t=40, b=20))
        self.web_view.setHtml(pio.to_html(fig, include_plotlyjs=True, full_html=True))

    def _render_timeline(self):
        from database.queries import get_all_applications
        import plotly.graph_objects as go
        import plotly.io as pio
        from collections import Counter

        apps = get_all_applications()
        dates = Counter()
        for app in apps:
            d = (app.get("applied_at") or app.get("created_at", ""))[:10]
            if d:
                dates[d] += 1

        if not dates:
            self.web_view.setHtml("<p>No applications yet.</p>")
            return

        sorted_dates = sorted(dates.items())
        fig = go.Figure(go.Bar(x=[d[0] for d in sorted_dates], y=[d[1] for d in sorted_dates]))
        fig.update_layout(title_text="Applications Over Time", xaxis_title="Date", yaxis_title="Count",
                          height=350, margin=dict(t=40, b=20))
        self.web_view.setHtml(pio.to_html(fig, include_plotlyjs=True, full_html=True))

    def _render_country_bar(self):
        from database.queries import get_application_stats
        import plotly.graph_objects as go
        import plotly.io as pio

        stats = get_application_stats()
        by_country = stats.get("jobs_by_country", {})
        if not by_country:
            self.web_view.setHtml("<p>No jobs yet.</p>")
            return

        fig = go.Figure(go.Bar(x=list(by_country.keys()), y=list(by_country.values())))
        fig.update_layout(title_text="Jobs by Country", xaxis_title="Country", yaxis_title="Count",
                          height=350, margin=dict(t=40, b=20))
        self.web_view.setHtml(pio.to_html(fig, include_plotlyjs=True, full_html=True))

    def _render_source_bar(self):
        from database.queries import get_application_stats
        import plotly.graph_objects as go
        import plotly.io as pio

        stats = get_application_stats()
        by_source = stats.get("jobs_by_source", {})
        if not by_source:
            self.web_view.setHtml("<p>No jobs yet.</p>")
            return

        fig = go.Figure(go.Bar(x=list(by_source.keys()), y=list(by_source.values())))
        fig.update_layout(title_text="Jobs by Source", xaxis_title="Source", yaxis_title="Count",
                          height=350, margin=dict(t=40, b=20))
        self.web_view.setHtml(pio.to_html(fig, include_plotlyjs=True, full_html=True))

    def _load_report(self):
        report_date = self.date_edit.date().toString("yyyy-MM-dd")
        from database.queries import get_daily_report
        report = get_daily_report(report_date)

        self.jobs_model.removeRows(0, self.jobs_model.rowCount())

        if not report:
            self.report_label.setText(f"No report found for {report_date}")
            return

        data = report.get("report_json", {})
        jobs = data.get("jobs", [])
        self.report_label.setText(f"Report for {report_date}: {report.get('new_jobs_count', 0)} new jobs")

        for job in jobs:
            self.jobs_model.appendRow([
                QStandardItem(job.get("title", "")),
                QStandardItem(job.get("company", "")),
                QStandardItem(job.get("location", "")),
                QStandardItem(job.get("source", "")),
                QStandardItem(job.get("salary", "")),
                QStandardItem(job.get("visa", "")),
                QStandardItem(str(job.get("score", "—"))),
            ])

    def _generate_report(self):
        from database.queries import get_new_jobs_since, create_daily_report, get_daily_report
        from datetime import datetime, timedelta

        report_date = self.date_edit.date().toString("yyyy-MM-dd")

        # Get jobs from last 24 hours or since last report
        since = f"{report_date} 00:00:00"
        new_jobs = get_new_jobs_since(since)

        jobs_data = []
        for job in new_jobs:
            salary = ""
            if job.get("salary_min") or job.get("salary_max"):
                curr = job.get("salary_currency", "")
                lo = f"{job['salary_min']:,.0f}" if job.get("salary_min") else "?"
                hi = f"{job['salary_max']:,.0f}" if job.get("salary_max") else "?"
                salary = f"{curr} {lo} - {hi}".strip()

            visa = "✅" if job.get("visa_friendly") == 1 else ("❌" if job.get("visa_friendly") == 0 else "🟡")
            if job.get("citizen_pr_only"):
                visa = "❌ Citizen/PR Only"

            jobs_data.append({
                "title": job.get("title", ""),
                "company": job.get("company", ""),
                "location": job.get("location", ""),
                "source": job.get("source", ""),
                "salary": salary,
                "visa": visa,
                "score": job.get("match_score"),
            })

        report_data = {"jobs": jobs_data, "generated_at": datetime.utcnow().isoformat()}
        create_daily_report(report_date, len(new_jobs), report_data)

        self._load_report()
        self.report_label.setText(f"Report generated for {report_date}: {len(new_jobs)} new jobs")

    def update_settings(self, settings: AppSettings):
        self.settings = settings
