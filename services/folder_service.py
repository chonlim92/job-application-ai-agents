"""
Folder service — creates structured application folders with all required files.
"""
import logging
import os
import re
import shutil
from pathlib import Path

from config import APPLICATIONS_DIR

logger = logging.getLogger(__name__)


def sanitize_name(name: str) -> str:
    """Sanitize a string for use as a folder name."""
    name = re.sub(r'[<>:"/\\|?*]', "", name)
    name = name.strip().strip(".")
    return name[:80] if name else "unknown"


def create_application_folder(
    company: str,
    position: str,
    location: str,
) -> Path:
    """
    Create the application folder structure:
    {company}/{position}_{location}/

    Returns the created folder path.
    """
    company_safe = sanitize_name(company)
    position_safe = sanitize_name(position)
    location_safe = sanitize_name(location)

    folder_name = f"{position_safe}_{location_safe}"
    folder_path = Path(APPLICATIONS_DIR) / company_safe / folder_name
    folder_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Application folder created: {folder_path}")
    return folder_path


def _same_file(src, dst) -> bool:
    """Check if src and dst resolve to the same file."""
    try:
        return os.path.normcase(os.path.abspath(str(src))) == os.path.normcase(os.path.abspath(str(dst)))
    except (OSError, ValueError):
        return False


def populate_application_folder(
    folder_path: Path,
    job_description: str = "",
    cover_letter_docx: str = "",
    cover_letter_pdf: str = "",
    resume_original_docx: str = "",
    resume_original_pdf: str = "",
    resume_ats_docx: str = "",
    resume_ats_pdf: str = "",
) -> dict:
    """
    Populate the application folder with all required files.
    Source paths are copied into the folder.
    Job description is saved as a text file.

    Returns dict of final file paths.
    """
    result = {}

    # 1. Job description
    if job_description:
        jd_path = folder_path / "job_description.txt"
        jd_path.write_text(job_description, encoding="utf-8")
        result["job_description"] = str(jd_path)

    # 2. Cover letter .docx
    if cover_letter_docx and Path(cover_letter_docx).exists():
        dest = folder_path / "cover_letter.docx"
        if not _same_file(cover_letter_docx, dest):
            shutil.copy2(cover_letter_docx, dest)
        result["cover_letter_docx"] = str(dest)

    # 3. Cover letter .pdf
    if cover_letter_pdf and Path(cover_letter_pdf).exists():
        dest = folder_path / "cover_letter.pdf"
        if not _same_file(cover_letter_pdf, dest):
            shutil.copy2(cover_letter_pdf, dest)
        result["cover_letter_pdf"] = str(dest)

    # 4. Resume original .docx
    if resume_original_docx and Path(resume_original_docx).exists():
        dest = folder_path / "resume_original.docx"
        if not _same_file(resume_original_docx, dest):
            shutil.copy2(resume_original_docx, dest)
        result["resume_original_docx"] = str(dest)

    # 5. Resume original .pdf
    if resume_original_pdf and Path(resume_original_pdf).exists():
        dest = folder_path / "resume_original.pdf"
        if not _same_file(resume_original_pdf, dest):
            shutil.copy2(resume_original_pdf, dest)
        result["resume_original_pdf"] = str(dest)

    # 6. Resume ATS .docx
    if resume_ats_docx and Path(resume_ats_docx).exists():
        dest = folder_path / "resume_ats_optimized.docx"
        if not _same_file(resume_ats_docx, dest):
            shutil.copy2(resume_ats_docx, dest)
        result["resume_ats_docx"] = str(dest)

    # 7. Resume ATS .pdf
    if resume_ats_pdf and Path(resume_ats_pdf).exists():
        dest = folder_path / "resume_ats_optimized.pdf"
        if not _same_file(resume_ats_pdf, dest):
            shutil.copy2(resume_ats_pdf, dest)
        result["resume_ats_pdf"] = str(dest)

    logger.info(f"Application folder populated with {len(result)} files")
    return result


def get_application_folder_path(company: str, position: str, location: str) -> Path:
    """Get the expected folder path for an application (may or may not exist)."""
    company_safe = sanitize_name(company)
    position_safe = sanitize_name(position)
    location_safe = sanitize_name(location)
    return Path(APPLICATIONS_DIR) / company_safe / f"{position_safe}_{location_safe}"
