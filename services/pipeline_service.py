"""
Automated pipeline — searches jobs based on resume, scores matches,
generates cover letters and ATS-optimized resumes for top matches.
"""
import logging
import tempfile
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal

from config import AppSettings, DATA_DIR
from database import queries
from services.openai_service import OpenAIService
from services.ats_service import ATSService
from services.pdf_service import extract_text_from_file, save_text_as_pdf
from services.docx_service import save_cover_letter_docx
from services.folder_service import create_application_folder, populate_application_folder, get_application_folder_path

logger = logging.getLogger(__name__)


class PipelineWorker(QThread):
    """
    Automated pipeline: for each matching job above the score threshold,
    generate a cover letter and ATS-optimized resume, save to application folder.
    """
    progress = pyqtSignal(str)           # Status messages
    job_processed = pyqtSignal(dict)     # Emitted when a job is fully processed
    finished_pipeline = pyqtSignal(dict) # Summary at the end
    error = pyqtSignal(str)

    def __init__(
        self,
        settings: AppSettings,
        resume_id: int,
        job_ids: list[int],
        score_threshold: int = 50,
        template_path: str = "",
        parent=None,
    ):
        super().__init__(parent)
        self.settings = settings
        self.resume_id = resume_id
        self.job_ids = job_ids
        self.score_threshold = score_threshold
        self.template_path = template_path
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            self._execute()
        except Exception as e:
            logger.error(f"Pipeline error: {e}", exc_info=True)
            self.error.emit(str(e))

    def _execute(self):
        # Load resume
        resume = queries.get_resume_by_id(self.resume_id)
        if not resume:
            self.error.emit("Resume not found in database.")
            return

        resume_text = resume.get("parsed_text", "")
        resume_file = resume.get("file_path", "")
        if not resume_text:
            if resume_file and Path(resume_file).exists():
                resume_text = extract_text_from_file(resume_file)
            if not resume_text:
                self.error.emit("Could not extract text from resume.")
                return

        if not self.settings.openai_api_key:
            self.error.emit("OpenAI API key is required for the automated pipeline.")
            return

        openai_svc = OpenAIService(self.settings.openai_api_key)
        ats_svc = ATSService(self.settings.openai_api_key)

        summary = {"total": len(self.job_ids), "scored": 0, "processed": 0, "skipped": 0, "errors": 0}

        for i, job_id in enumerate(self.job_ids):
            if self._is_cancelled:
                self.progress.emit("Pipeline cancelled.")
                break

            job = queries.get_job_by_id(job_id)
            if not job:
                summary["skipped"] += 1
                continue

            title = job.get("title", "Unknown")
            company = job.get("company", "Unknown")
            location = job.get("location", job.get("country", ""))

            # Check if application already exists in DB
            existing_app = queries.get_application_by_job(job_id)
            if existing_app:
                self.progress.emit(
                    f"[{i+1}/{len(self.job_ids)}] Skipping (already applied): {title} @ {company}"
                )
                summary["skipped"] += 1
                continue

            # Check if application folder already exists on disk
            expected_folder = get_application_folder_path(company, title, location)
            if expected_folder.exists() and any(expected_folder.iterdir()):
                self.progress.emit(
                    f"[{i+1}/{len(self.job_ids)}] Skipping (folder exists): {title} @ {company}"
                )
                summary["skipped"] += 1
                continue

            self.progress.emit(f"[{i+1}/{len(self.job_ids)}] Scoring: {title} @ {company}")

            # Step 1: Score the match
            try:
                score_result = openai_svc.score_job_match(
                    job.get("description", ""), resume_text
                )
                score = score_result.get("score", 0)
                summary["scored"] += 1

                # Update DB
                queries.update_job_match_score(job_id, score, resume.get("name", ""))

            except Exception as e:
                logger.error(f"Scoring failed for job {job_id}: {e}")
                summary["errors"] += 1
                continue

            # Step 2: Skip if below threshold
            if score < self.score_threshold:
                self.progress.emit(
                    f"  ↳ Score {score}/100 (below threshold {self.score_threshold}), skipping"
                )
                summary["skipped"] += 1
                continue

            self.progress.emit(f"  ↳ Score {score}/100 — generating documents...")

            # Step 3: Generate cover letter
            try:
                cover_letter_text = openai_svc.generate_cover_letter(
                    job_description=job.get("description", ""),
                    resume_text=resume_text,
                    company=company,
                    position=title,
                )
            except Exception as e:
                logger.error(f"Cover letter failed for job {job_id}: {e}")
                cover_letter_text = ""
                summary["errors"] += 1

            # Step 4: Create application folder
            folder_path = create_application_folder(company, title, location)

            # Step 5: Save cover letter
            cl_docx_path = str(folder_path / "cover_letter.docx")
            cl_pdf_path = str(folder_path / "cover_letter.pdf")
            if cover_letter_text:
                try:
                    job_info = {"company": company, "position": title, "location": location}
                    save_cover_letter_docx(cl_docx_path, cover_letter_text, job_info,
                                           template_path=self.template_path or None,
                                           resume_file_path=resume_file or None)
                    save_text_as_pdf(cl_pdf_path, cover_letter_text, title=f"Cover Letter - {title}")

                    # Save to DB
                    cl_id = queries.add_cover_letter(
                        job_id=job_id,
                        resume_id=self.resume_id,
                        template_name=Path(self.template_path).name if self.template_path else "default",
                        content=cover_letter_text,
                        file_path=cl_docx_path,
                    )
                except Exception as e:
                    logger.error(f"Cover letter save failed: {e}")
                    cl_docx_path = ""
                    cl_pdf_path = ""

            # Step 6: Generate ATS-optimized resume
            ats_docx_path = str(folder_path / "resume_ats_optimized.docx")
            ats_pdf_path = str(folder_path / "resume_ats_optimized.pdf")
            try:
                ats_result = ats_svc.generate_ats_optimized_resume(
                    resume_file_path=resume_file or self._save_temp_resume(resume_text),
                    job_description=job.get("description", ""),
                    output_docx_path=ats_docx_path,
                    output_pdf_path=ats_pdf_path,
                )
                self.progress.emit(
                    f"  ↳ ATS score: {ats_result.get('ats_score', 'N/A')}/100"
                )
            except Exception as e:
                logger.error(f"ATS optimization failed for job {job_id}: {e}")
                ats_docx_path = ""
                ats_pdf_path = ""

            # Step 7: Copy original resume into folder
            resume_orig_docx = ""
            resume_orig_pdf = ""
            if resume_file and Path(resume_file).exists():
                import shutil
                ext = Path(resume_file).suffix.lower()
                dest = folder_path / f"resume_original{ext}"
                shutil.copy2(resume_file, dest)
                if ext == ".docx":
                    resume_orig_docx = str(dest)
                else:
                    resume_orig_pdf = str(dest)

            # Step 8: Populate folder with job description
            populate_application_folder(
                folder_path=folder_path,
                job_description=job.get("description", ""),
                cover_letter_docx=cl_docx_path,
                cover_letter_pdf=cl_pdf_path,
                resume_original_docx=resume_orig_docx,
                resume_original_pdf=resume_orig_pdf,
                resume_ats_docx=ats_docx_path,
                resume_ats_pdf=ats_pdf_path,
            )

            # Step 9: Create application record
            try:
                app_id = queries.create_application(
                    job_id=job_id,
                    resume_id=self.resume_id,
                    cover_letter_id=cl_id if cover_letter_text else None,
                    folder_path=str(folder_path),
                )
            except Exception as e:
                logger.error(f"Application record creation failed: {e}")

            summary["processed"] += 1
            self.job_processed.emit({
                "job_id": job_id,
                "title": title,
                "company": company,
                "score": score,
                "folder": str(folder_path),
            })

        self.progress.emit(
            f"Pipeline complete: {summary['processed']} processed, "
            f"{summary['skipped']} skipped, {summary['errors']} errors"
        )
        self.finished_pipeline.emit(summary)

    def _save_temp_resume(self, text: str) -> str:
        """Save resume text to a temp file for ATS processing."""
        tmp = Path(DATA_DIR) / "temp_resume.txt"
        tmp.write_text(text, encoding="utf-8")
        return str(tmp)
