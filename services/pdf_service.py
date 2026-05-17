"""
PDF service — read, parse, and export PDF files.
"""
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF file using PyMuPDF, with LLM-friendly markdown output."""
    try:
        import pymupdf4llm
        return pymupdf4llm.to_markdown(file_path)
    except ImportError:
        pass

    try:
        import pymupdf
        doc = pymupdf.open(file_path)
        text_parts = []
        for page in doc:
            text_parts.append(page.get_text())
        doc.close()
        return "\n\n".join(text_parts)
    except ImportError:
        logger.error("pymupdf not installed. Install with: pip install pymupdf")
        return ""


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from a .docx file, including text in text boxes and shapes."""
    try:
        import zipfile
        import re
        with zipfile.ZipFile(file_path) as z:
            xml = z.read('word/document.xml').decode('utf-8')
            # Extract all <w:t> text nodes (covers paragraphs, text boxes, shapes)
            texts = re.findall(r'<w:t[^>]*>([^<]+)</w:t>', xml)
            text = ' '.join(texts)
            # Decode XML entities
            from html import unescape
            text = unescape(text)
            # Clean up excessive whitespace
            text = re.sub(r' {3,}', '\n\n', text)
            text = re.sub(r'\n{3,}', '\n\n', text)
            if text.strip():
                return text.strip()

        # Fallback to python-docx paragraphs only
        from docx import Document
        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)
    except Exception as e:
        logger.error(f"Error extracting text from docx: {e}")
        return ""


def extract_text_from_file(file_path: str) -> str:
    """Extract text from a PDF or DOCX file based on extension."""
    path = Path(file_path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext == ".docx":
        return extract_text_from_docx(file_path)
    else:
        logger.warning(f"Unsupported file type: {ext}")
        return ""


def save_text_as_pdf(output_path: str, text: str, title: str = "") -> None:
    """Save plain text as a simple PDF using reportlab."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_LEFT

        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=1 * inch,
            rightMargin=1 * inch,
            topMargin=1 * inch,
            bottomMargin=1 * inch,
        )

        styles = getSampleStyleSheet()
        body_style = ParagraphStyle(
            "CoverLetterBody",
            parent=styles["Normal"],
            fontSize=11,
            leading=15,
            spaceAfter=8,
            alignment=TA_LEFT,
            fontName="Helvetica",
        )
        title_style = ParagraphStyle(
            "CoverLetterTitle",
            parent=styles["Heading1"],
            fontSize=14,
            spaceAfter=12,
        )

        story = []
        if title:
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 12))

        # Split text into paragraphs and add them
        for para in text.split("\n\n"):
            para = para.strip()
            if para:
                # Escape XML special characters for reportlab
                para = para.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(para, body_style))

        doc.build(story)
        logger.info(f"PDF saved to {output_path}")

    except ImportError:
        logger.error("reportlab not installed. Install with: pip install reportlab")
