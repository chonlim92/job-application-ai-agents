"""
Cover Letter generation tab — template selection, AI generation, preview, and export.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel,
    QComboBox, QPushButton, QTextEdit, QTextBrowser, QGroupBox,
    QFormLayout, QFileDialog, QMessageBox, QProgressBar,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from config import AppSettings


class GenerateWorker(QThread):
    """Background worker for cover letter generation."""
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, settings, job_description, resume_text, company, position):
        super().__init__()
        self.settings = settings
        self.job_description = job_description
        self.resume_text = resume_text
        self.company = company
        self.position = position

    def run(self):
        try:
            from services.openai_service import OpenAIService
            svc = OpenAIService(self.settings.openai_api_key)
            result = svc.generate_cover_letter(
                job_description=self.job_description,
                resume_text=self.resume_text,
                company=self.company,
                position=self.position,
            )
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class CoverLetterTab(QWidget):
    def __init__(self, settings: AppSettings):
        super().__init__()
        self.settings = settings
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Left: Input panel ──
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Job selection
        job_group = QGroupBox("Job Selection")
        job_form = QFormLayout(job_group)

        self.job_combo = QComboBox()
        self.job_combo.currentIndexChanged.connect(self._on_job_selected)
        job_form.addRow("Saved Job:", self.job_combo)

        self.company_label = QLabel("—")
        job_form.addRow("Company:", self.company_label)

        self.location_label = QLabel("—")
        job_form.addRow("Location:", self.location_label)
        left_layout.addWidget(job_group)

        # Resume selection
        resume_group = QGroupBox("Resume")
        resume_form = QFormLayout(resume_group)

        self.resume_combo = QComboBox()
        resume_form.addRow("Use Resume:", self.resume_combo)

        self.auto_select_label = QLabel("")
        self.auto_select_label.setStyleSheet("color: #1a73e8; font-size: 11px;")
        resume_form.addRow(self.auto_select_label)
        left_layout.addWidget(resume_group)

        # Template selection
        template_group = QGroupBox("Cover Letter Template")
        template_layout = QVBoxLayout(template_group)

        template_row = QHBoxLayout()
        self.template_combo = QComboBox()
        self.template_combo.addItem("Default Template", "default")
        template_row.addWidget(self.template_combo)

        import_tmpl_btn = QPushButton("Import .docx")
        import_tmpl_btn.setObjectName("secondaryButton")
        import_tmpl_btn.clicked.connect(self._import_template)
        template_row.addWidget(import_tmpl_btn)
        template_layout.addLayout(template_row)
        left_layout.addWidget(template_group)

        # Generate button
        self.generate_btn = QPushButton("🤖 Generate Cover Letter")
        self.generate_btn.clicked.connect(self._generate)
        left_layout.addWidget(self.generate_btn)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        left_layout.addWidget(self.progress)

        # Job description preview
        jd_group = QGroupBox("Job Description")
        jd_layout = QVBoxLayout(jd_group)
        self.jd_browser = QTextBrowser()
        self.jd_browser.setPlaceholderText("Select a job to see its description")
        jd_layout.addWidget(self.jd_browser)
        left_layout.addWidget(jd_group, 1)

        splitter.addWidget(left)

        # ── Right: Output panel ──
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        right_layout.addWidget(QLabel("Generated Cover Letter (editable):"))

        self.output_edit = QTextEdit()
        self.output_edit.setPlaceholderText("Generated cover letter will appear here.\n"
                                             "You can edit it before saving.")
        right_layout.addWidget(self.output_edit, 1)

        # Export buttons
        export_row = QHBoxLayout()
        save_docx_btn = QPushButton("💾 Save as .docx")
        save_docx_btn.clicked.connect(self._save_docx)
        export_row.addWidget(save_docx_btn)

        save_pdf_btn = QPushButton("📄 Save as .pdf")
        save_pdf_btn.clicked.connect(self._save_pdf)
        export_row.addWidget(save_pdf_btn)

        save_to_folder_btn = QPushButton("📁 Save to Application Folder")
        save_to_folder_btn.clicked.connect(self._save_to_folder)
        export_row.addWidget(save_to_folder_btn)
        export_row.addStretch()
        right_layout.addLayout(export_row)

        splitter.addWidget(right)
        splitter.setSizes([400, 600])

        layout.addWidget(splitter, 1)

    def refresh_data(self):
        """Reload saved jobs and resumes."""
        self.job_combo.clear()
        self.resume_combo.clear()

        # Load saved jobs (applications with status 'saved')
        from database.queries import get_all_applications, get_resumes_by_category
        apps = get_all_applications()
        self.job_combo.addItem("-- Select a job --", None)
        self._applications = apps
        for app in apps:
            title = app.get("title", "Unknown")
            company = app.get("company", "")
            self.job_combo.addItem(f"{title} — {company}", app)

        # Load all resumes
        resumes = get_resumes_by_category()
        self._resumes = resumes
        for r in resumes:
            prefix = "⭐ " if r.get("is_default") else ""
            self.resume_combo.addItem(f"{prefix}{r['name']}", r)

    def _on_job_selected(self, index):
        if index <= 0:
            self.company_label.setText("—")
            self.location_label.setText("—")
            self.jd_browser.clear()
            return
        app = self.job_combo.currentData()
        if not app:
            return
        self.company_label.setText(app.get("company", "—"))
        self.location_label.setText(app.get("location", "—"))

        # Load full job description
        from database.queries import get_job_by_id
        job = get_job_by_id(app["job_id"])
        if job:
            self.jd_browser.setHtml(f"<div style='font-size:13px;'>{job.get('description', 'No description')}</div>")

            # Auto-select best resume
            best_cat = job.get("best_resume_category", "")
            if best_cat:
                self.auto_select_label.setText(f"Recommended category: {best_cat}")

    def _import_template(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Cover Letter Template", "",
            "Word Documents (*.docx)"
        )
        if path:
            import shutil
            from config import TEMPLATES_DIR
            name = path.split("/")[-1].split("\\")[-1]
            dest = TEMPLATES_DIR / name
            shutil.copy2(path, dest)
            self.template_combo.addItem(name, str(dest))
            self.template_combo.setCurrentIndex(self.template_combo.count() - 1)

    def _generate(self):
        app = self.job_combo.currentData()
        if not app:
            QMessageBox.warning(self, "No Job", "Please select a job first.")
            return

        resume_data = self.resume_combo.currentData()
        if not resume_data:
            QMessageBox.warning(self, "No Resume", "Please select a resume.")
            return

        resume_text = resume_data.get("parsed_text", "")
        if not resume_text:
            QMessageBox.warning(self, "No Text", "Selected resume has no parsed text.")
            return

        from database.queries import get_job_by_id
        job = get_job_by_id(app["job_id"])
        if not job:
            return

        self.generate_btn.setEnabled(False)
        self.progress.setVisible(True)

        self._gen_worker = GenerateWorker(
            self.settings,
            job.get("description", ""),
            resume_text,
            job.get("company", ""),
            job.get("title", ""),
        )
        self._gen_worker.finished.connect(self._on_generated)
        self._gen_worker.error.connect(self._on_generate_error)
        self._gen_worker.start()

    def _on_generated(self, text: str):
        self.generate_btn.setEnabled(True)
        self.progress.setVisible(False)
        self.output_edit.setPlainText(text)

    def _on_generate_error(self, error_msg: str):
        self.generate_btn.setEnabled(True)
        self.progress.setVisible(False)
        QMessageBox.critical(self, "Generation Error", error_msg)

    def _save_docx(self):
        text = self.output_edit.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Empty", "No cover letter to save.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Cover Letter", "", "Word Documents (*.docx)"
        )
        if path:
            from services.docx_service import save_cover_letter_docx
            app = self.job_combo.currentData()
            template_path = self.template_combo.currentData()
            save_cover_letter_docx(path, text, app or {}, template_path)
            QMessageBox.information(self, "Saved", f"Cover letter saved to {path}")

    def _save_pdf(self):
        text = self.output_edit.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Empty", "No cover letter to save.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Cover Letter", "", "PDF Files (*.pdf)"
        )
        if path:
            from services.pdf_service import save_text_as_pdf
            save_text_as_pdf(path, text)
            QMessageBox.information(self, "Saved", f"Cover letter saved to {path}")

    def _save_to_folder(self):
        app = self.job_combo.currentData()
        if not app:
            QMessageBox.warning(self, "No Job", "Select a job to save to its folder.")
            return
        text = self.output_edit.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Empty", "No cover letter to save.")
            return

        from services.folder_service import FolderService
        from database.queries import get_job_by_id, add_cover_letter
        job = get_job_by_id(app["job_id"])
        if not job:
            return

        folder_svc = FolderService()
        folder = folder_svc.get_or_create_application_folder(job)
        cl_docx = folder / "cover_letter.docx"
        cl_pdf = folder / "cover_letter.pdf"

        from services.docx_service import save_cover_letter_docx
        from services.pdf_service import save_text_as_pdf
        save_cover_letter_docx(str(cl_docx), text, app)
        save_text_as_pdf(str(cl_pdf), text)

        resume_data = self.resume_combo.currentData()
        resume_id = resume_data["id"] if resume_data else None
        add_cover_letter(
            job_id=app["job_id"],
            resume_id=resume_id,
            template_name=self.template_combo.currentText(),
            content=text,
            file_path=str(cl_docx),
        )
        QMessageBox.information(self, "Saved", f"Cover letter saved to:\n{folder}")

    def update_settings(self, settings: AppSettings):
        self.settings = settings
