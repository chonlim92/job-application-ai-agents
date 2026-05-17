"""
Resume management tab — categories, resume files, analysis, and ATS optimization.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QLabel,
    QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QGroupBox, QFormLayout, QTextBrowser, QComboBox,
    QFileDialog, QMessageBox, QInputDialog, QProgressBar,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from config import AppSettings


class AnalyzeWorker(QThread):
    """Background worker for resume analysis."""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, settings, resume_text, job_description):
        super().__init__()
        self.settings = settings
        self.resume_text = resume_text
        self.job_description = job_description

    def run(self):
        try:
            from services.openai_service import OpenAIService
            svc = OpenAIService(self.settings.openai_api_key)
            result = svc.score_job_match(self.job_description, self.resume_text)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class ResumeTab(QWidget):
    def __init__(self, settings: AppSettings):
        super().__init__()
        self.settings = settings
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        # ── Left panel: Categories & Resume list ──
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Categories
        cat_group = QGroupBox("Resume Categories")
        cat_layout = QVBoxLayout(cat_group)

        self.category_list = QListWidget()
        self.category_list.currentRowChanged.connect(self._on_category_changed)
        cat_layout.addWidget(self.category_list)

        cat_btn_row = QHBoxLayout()
        add_cat_btn = QPushButton("+ Add Category")
        add_cat_btn.clicked.connect(self._add_category)
        cat_btn_row.addWidget(add_cat_btn)

        del_cat_btn = QPushButton("Delete")
        del_cat_btn.setObjectName("dangerButton")
        del_cat_btn.clicked.connect(self._delete_category)
        cat_btn_row.addWidget(del_cat_btn)
        cat_layout.addLayout(cat_btn_row)
        left_layout.addWidget(cat_group)

        # Resumes
        resume_group = QGroupBox("Resumes")
        resume_layout = QVBoxLayout(resume_group)

        self.resume_list = QListWidget()
        self.resume_list.currentRowChanged.connect(self._on_resume_selected)
        resume_layout.addWidget(self.resume_list)

        resume_btn_row = QHBoxLayout()
        import_btn = QPushButton("📁 Import .docx/.pdf")
        import_btn.clicked.connect(self._import_resume)
        resume_btn_row.addWidget(import_btn)

        del_resume_btn = QPushButton("Delete")
        del_resume_btn.setObjectName("dangerButton")
        del_resume_btn.clicked.connect(self._delete_resume)
        resume_btn_row.addWidget(del_resume_btn)
        resume_layout.addLayout(resume_btn_row)

        set_default_btn = QPushButton("Set as Default")
        set_default_btn.setObjectName("secondaryButton")
        set_default_btn.clicked.connect(self._set_default)
        resume_layout.addWidget(set_default_btn)

        reparse_btn = QPushButton("🔄 Re-extract Text")
        reparse_btn.setObjectName("secondaryButton")
        reparse_btn.setToolTip("Re-extract text from the selected resume file (fixes empty previews)")
        reparse_btn.clicked.connect(self._reparse_resume)
        resume_layout.addWidget(reparse_btn)

        left_layout.addWidget(resume_group)
        layout.addWidget(left, 1)

        # ── Right panel: Preview & Analysis ──
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # Preview
        preview_group = QGroupBox("Resume Preview")
        preview_layout = QVBoxLayout(preview_group)
        self.preview_browser = QTextBrowser()
        self.preview_browser.setPlaceholderText("Select a resume to preview its content")
        preview_layout.addWidget(self.preview_browser)
        right_layout.addWidget(preview_group, 2)

        # Analysis
        analysis_group = QGroupBox("Job Match Analysis")
        analysis_layout = QVBoxLayout(analysis_group)

        jd_row = QHBoxLayout()
        jd_row.addWidget(QLabel("Paste Job Description:"))
        self.analyze_btn = QPushButton("🤖 Analyze Match")
        self.analyze_btn.clicked.connect(self._analyze_match)
        jd_row.addWidget(self.analyze_btn)

        self.ats_btn = QPushButton("📝 Generate ATS Version")
        self.ats_btn.clicked.connect(self._generate_ats_version)
        jd_row.addWidget(self.ats_btn)
        analysis_layout.addLayout(jd_row)

        self.jd_edit = QLineEdit()
        self.jd_edit.setPlaceholderText("Paste or type job description here for analysis...")
        analysis_layout.addWidget(self.jd_edit)

        self.analysis_progress = QProgressBar()
        self.analysis_progress.setRange(0, 0)
        self.analysis_progress.setVisible(False)
        analysis_layout.addWidget(self.analysis_progress)

        self.analysis_result = QTextBrowser()
        self.analysis_result.setPlaceholderText("Analysis results will appear here")
        self.analysis_result.setMaximumHeight(200)
        analysis_layout.addWidget(self.analysis_result)
        right_layout.addWidget(analysis_group, 1)

        layout.addWidget(right, 2)

    def refresh_data(self):
        """Reload categories and resumes from database."""
        from database.queries import get_all_categories
        self.category_list.clear()
        self._categories = get_all_categories()
        for cat in self._categories:
            item = QListWidgetItem(f"{cat['name']}")
            item.setData(Qt.ItemDataRole.UserRole, cat["id"])
            item.setToolTip(cat.get("description", ""))
            self.category_list.addItem(item)

    def _on_category_changed(self, row):
        if row < 0:
            self.resume_list.clear()
            return
        cat_id = self._categories[row]["id"]
        self._load_resumes_for_category(cat_id)

    def _load_resumes_for_category(self, category_id: int):
        from database.queries import get_resumes_by_category
        self.resume_list.clear()
        self._resumes = get_resumes_by_category(category_id)
        for r in self._resumes:
            prefix = "⭐ " if r.get("is_default") else ""
            item = QListWidgetItem(f"{prefix}{r['name']}")
            item.setData(Qt.ItemDataRole.UserRole, r["id"])
            self.resume_list.addItem(item)

    def _on_resume_selected(self, row):
        if row < 0 or row >= len(self._resumes):
            return
        resume = self._resumes[row]
        text = resume.get("parsed_text", "")
        if text:
            self.preview_browser.setPlainText(text)
        else:
            self.preview_browser.setPlainText(f"Resume: {resume['name']}\nFile: {resume['file_path']}\n\n(Text not yet parsed. Import the resume to extract text.)")

    def _add_category(self):
        name, ok = QInputDialog.getText(self, "Add Category", "Category name:")
        if ok and name.strip():
            desc, ok2 = QInputDialog.getText(self, "Add Category", "Description (optional):")
            from database.queries import upsert_category
            upsert_category(name.strip(), desc.strip() if ok2 else "")
            self.refresh_data()

    def _delete_category(self):
        current = self.category_list.currentItem()
        if not current:
            return
        cat_id = current.data(Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(
            self, "Delete Category",
            f"Delete category '{current.text()}'? Resumes will be uncategorized.",
        )
        if reply == QMessageBox.StandardButton.Yes:
            from database.queries import delete_category
            delete_category(cat_id)
            self.refresh_data()

    def _import_resume(self):
        current_cat = self.category_list.currentItem()
        if not current_cat:
            QMessageBox.warning(self, "No Category", "Please select a category first.")
            return

        paths, _ = QFileDialog.getOpenFileNames(
            self, "Import Resume", "",
            "Documents (*.docx *.pdf);;Word Documents (*.docx);;PDF Files (*.pdf)"
        )
        if not paths:
            return

        cat_id = current_cat.data(Qt.ItemDataRole.UserRole)
        from database.queries import add_resume
        from services.pdf_service import extract_text_from_file

        for path in paths:
            name = path.split("/")[-1].split("\\")[-1]
            parsed_text = ""
            try:
                parsed_text = extract_text_from_file(path)
            except Exception:
                pass

            # Copy to resumes directory
            import shutil
            from config import RESUMES_DIR
            dest = RESUMES_DIR / name
            shutil.copy2(path, dest)

            add_resume(
                name=name,
                file_path=str(dest),
                category_id=cat_id,
                parsed_text=parsed_text,
            )

        self._load_resumes_for_category(cat_id)

    def _delete_resume(self):
        current = self.resume_list.currentItem()
        if not current:
            return
        resume_id = current.data(Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(self, "Delete Resume", f"Delete '{current.text()}'?")
        if reply == QMessageBox.StandardButton.Yes:
            from database.queries import delete_resume
            delete_resume(resume_id)
            cat_item = self.category_list.currentItem()
            if cat_item:
                self._load_resumes_for_category(cat_item.data(Qt.ItemDataRole.UserRole))

    def _set_default(self):
        current = self.resume_list.currentItem()
        if not current:
            return
        resume_id = current.data(Qt.ItemDataRole.UserRole)
        from database.queries import update_resume
        # Reset all defaults in this category first
        for r in self._resumes:
            update_resume(r["id"], is_default=0)
        update_resume(resume_id, is_default=1)
        cat_item = self.category_list.currentItem()
        if cat_item:
            self._load_resumes_for_category(cat_item.data(Qt.ItemDataRole.UserRole))

    def _reparse_resume(self):
        """Re-extract text from the selected resume file."""
        current = self.resume_list.currentItem()
        if not current:
            QMessageBox.warning(self, "No Resume", "Please select a resume.")
            return
        row = self.resume_list.currentRow()
        if row < 0 or row >= len(self._resumes):
            return
        resume = self._resumes[row]
        file_path = resume.get("file_path", "")
        if not file_path:
            QMessageBox.warning(self, "No File", "Resume has no file path.")
            return

        from services.pdf_service import extract_text_from_file
        from database.queries import update_resume
        text = extract_text_from_file(file_path)
        if text:
            update_resume(resume["id"], parsed_text=text)
            self.preview_browser.setPlainText(text)
            # Refresh local cache
            resume["parsed_text"] = text
            QMessageBox.information(self, "Success", f"Extracted {len(text):,} characters from {resume['name']}.")
        else:
            QMessageBox.warning(self, "Extraction Failed", f"Could not extract text from {file_path}.")

    def _analyze_match(self):
        row = self.resume_list.currentRow()
        if row < 0 or row >= len(self._resumes):
            QMessageBox.warning(self, "No Resume", "Please select a resume.")
            return

        jd = self.jd_edit.text().strip()
        if not jd:
            QMessageBox.warning(self, "No JD", "Please paste a job description.")
            return

        resume_text = self._resumes[row].get("parsed_text", "")
        if not resume_text:
            QMessageBox.warning(self, "No Text", "Resume text not parsed yet.")
            return

        self.analysis_progress.setVisible(True)
        self.analyze_btn.setEnabled(False)
        self._analyze_worker = AnalyzeWorker(self.settings, resume_text, jd)
        self._analyze_worker.finished.connect(self._on_analysis_done)
        self._analyze_worker.error.connect(self._on_analysis_error)
        self._analyze_worker.start()

    def _on_analysis_done(self, result: dict):
        self.analysis_progress.setVisible(False)
        self.analyze_btn.setEnabled(True)
        html = f"""
        <h3>Match Score: {result.get('score', 'N/A')}%</h3>
        <p><b>Summary:</b> {result.get('summary', '')}</p>
        <p><b>Matching Skills:</b> {', '.join(result.get('matching_skills', []))}</p>
        <p><b>Missing Skills:</b> {', '.join(result.get('missing_skills', []))}</p>
        """
        self.analysis_result.setHtml(html)

    def _on_analysis_error(self, error_msg: str):
        self.analysis_progress.setVisible(False)
        self.analyze_btn.setEnabled(True)
        self.analysis_result.setPlainText(f"Error: {error_msg}")

    def _generate_ats_version(self):
        row = self.resume_list.currentRow()
        if row < 0 or row >= len(self._resumes):
            QMessageBox.warning(self, "No Resume", "Please select a resume.")
            return
        jd = self.jd_edit.text().strip()
        if not jd:
            QMessageBox.warning(self, "No JD", "Please paste a job description for ATS optimization.")
            return
        QMessageBox.information(self, "ATS Generation", "ATS optimization will be implemented with the ATS service.")

    def update_settings(self, settings: AppSettings):
        self.settings = settings
