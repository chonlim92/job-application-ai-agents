"""
Word document service — cover letter template handling and resume .docx processing.
"""
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


def save_cover_letter_docx(
    output_path: str,
    body_text: str,
    job_info: dict,
    template_path: str = None,
    resume_file_path: str = None,
) -> None:
    """
    Save a cover letter as .docx, optionally using a template.
    If template_path is provided and valid, fills in placeholders.
    Otherwise creates a new document with standard formatting.
    If resume_file_path is provided, matches the resume's font family.
    """
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    if template_path and template_path != "default" and Path(template_path).exists():
        _fill_template(template_path, output_path, body_text, job_info)
    else:
        _create_from_scratch(output_path, body_text, job_info, resume_file_path=resume_file_path)


def _fill_template(template_path: str, output_path: str, body_text: str, job_info: dict) -> None:
    """Fill a .docx template with placeholder replacement."""
    from docx import Document

    doc = Document(template_path)
    variables = {
        "COMPANY_NAME": job_info.get("company", ""),
        "POSITION": job_info.get("title", ""),
        "LOCATION": job_info.get("location", ""),
        "DATE": datetime.now().strftime("%B %d, %Y"),
        "BODY": body_text,
    }

    for paragraph in doc.paragraphs:
        _replace_in_paragraph(paragraph, variables)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    _replace_in_paragraph(paragraph, variables)

    doc.save(output_path)
    logger.info(f"Cover letter saved from template to {output_path}")


def _replace_in_paragraph(paragraph, variables: dict) -> None:
    """Replace {{PLACEHOLDER}} variables in a paragraph, preserving formatting."""
    full_text = paragraph.text
    needs_replace = any(f"{{{{{k}}}}}" in full_text for k in variables)
    if not needs_replace:
        return

    # Merge runs to handle split placeholders
    if len(paragraph.runs) > 1:
        merged_text = "".join(run.text for run in paragraph.runs)
        for key, value in variables.items():
            placeholder = f"{{{{{key}}}}}"
            merged_text = merged_text.replace(placeholder, value)

        # Clear all runs except first, set first to merged text
        if paragraph.runs:
            paragraph.runs[0].text = merged_text
            for run in paragraph.runs[1:]:
                run.text = ""
    elif paragraph.runs:
        for key, value in variables.items():
            placeholder = f"{{{{{key}}}}}"
            if placeholder in paragraph.runs[0].text:
                paragraph.runs[0].text = paragraph.runs[0].text.replace(placeholder, value)


def _create_from_scratch(output_path: str, body_text: str, job_info: dict, resume_file_path: str = None) -> None:
    """Create a new cover letter document, matching resume font when available."""
    from docx import Document
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # Extract font from resume if available
    font_name = "Calibri"
    font_size = 11
    if resume_file_path and Path(resume_file_path).suffix.lower() == ".docx" and Path(resume_file_path).exists():
        try:
            import zipfile, re
            from collections import Counter
            with zipfile.ZipFile(resume_file_path) as z:
                xml = z.read("word/document.xml").decode("utf-8")
                fonts = re.findall(r'w:ascii="([^"]+)"', xml)
                sizes = re.findall(r'<w:sz w:val="(\d+)"', xml)
                if fonts:
                    font_name = Counter(fonts).most_common(1)[0][0]
                if sizes:
                    int_sizes = sorted(set(int(s) for s in sizes if int(s) >= 16))
                    if int_sizes:
                        font_size = int_sizes[0] // 2
        except Exception:
            pass

    doc = Document()

    # Set default font
    style = doc.styles["Normal"]
    font = style.font
    font.name = font_name
    font.size = Pt(font_size)

    # Date
    date_para = doc.add_paragraph(datetime.now().strftime("%B %d, %Y"))
    date_para.alignment = WD_ALIGN_PARAGRAPH.LEFT

    doc.add_paragraph()  # Blank line

    # Recipient
    company = job_info.get("company", "Hiring Manager")
    position = job_info.get("title", "the position")
    location = job_info.get("location", "")

    doc.add_paragraph(f"Dear Hiring Manager at {company},")
    doc.add_paragraph()

    # Body paragraphs
    for para_text in body_text.split("\n\n"):
        para_text = para_text.strip()
        if para_text:
            doc.add_paragraph(para_text)

    doc.add_paragraph()

    # Closing
    doc.add_paragraph("Sincerely,")
    doc.add_paragraph("[Your Name]")

    doc.save(output_path)
    logger.info(f"Cover letter created at {output_path}")


def read_docx_text(file_path: str) -> str:
    """Read and return all text from a .docx file, including text boxes."""
    from services.pdf_service import extract_text_from_docx
    return extract_text_from_docx(file_path)
