"""
ATS optimization service — keyword injection and resume formatting checks.
"""
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ATSService:
    def __init__(self, openai_api_key: str):
        self.api_key = openai_api_key

    def generate_ats_optimized_resume(
        self,
        resume_file_path: str,
        job_description: str,
        output_docx_path: str,
        output_pdf_path: str = "",
    ) -> dict:
        """
        Generate an ATS-optimized version of a resume.
        Preserves the original document's styling when the source is .docx.

        Returns:
            dict with: keywords_added, ats_score, original_text, optimized_text
        """
        from services.openai_service import OpenAIService
        from services.pdf_service import extract_text_from_file, save_text_as_pdf

        # Extract text from resume
        resume_text = extract_text_from_file(resume_file_path)
        if not resume_text:
            raise ValueError(f"Could not extract text from {resume_file_path}")

        svc = OpenAIService(self.api_key)

        # Step 1: Extract ATS keywords from JD
        keywords = svc.extract_ats_keywords(job_description)
        logger.info(f"ATS keywords extracted: {keywords}")

        # Step 2: Generate optimized resume text
        optimized_text = svc.optimize_resume_text(resume_text, keywords, job_description)

        # Step 3: Save as .docx — clone styling from original if it's a .docx
        source_ext = Path(resume_file_path).suffix.lower()
        if source_ext == ".docx":
            self._save_optimized_docx_from_template(
                resume_file_path, output_docx_path, optimized_text
            )
        else:
            self._save_optimized_docx(output_docx_path, optimized_text)

        # Step 4: Save as .pdf
        if output_pdf_path:
            save_text_as_pdf(output_pdf_path, optimized_text)

        # Step 5: Score ATS friendliness
        ats_score = self._score_ats_friendliness(optimized_text, keywords)

        return {
            "keywords_added": keywords,
            "ats_score": ats_score,
            "original_text": resume_text,
            "optimized_text": optimized_text,
        }

    def _save_optimized_docx_from_template(
        self, source_docx: str, output_path: str, text: str
    ) -> None:
        """Save optimized resume as .docx, cloning fonts/styles from the original resume."""
        import zipfile
        import re as _re
        from docx import Document
        from docx.shared import Pt

        # Extract font info from the original resume
        body_font = "Arial"
        heading_font = "Arial Black"
        body_size_pt = 10
        heading_size_pt = 14
        try:
            with zipfile.ZipFile(source_docx) as z:
                xml = z.read("word/document.xml").decode("utf-8")
                fonts = _re.findall(r'w:ascii="([^"]+)"', xml)
                sizes = _re.findall(r'<w:sz w:val="(\d+)"', xml)
                if fonts:
                    # Most common font = body font
                    from collections import Counter
                    fc = Counter(fonts)
                    body_font = fc.most_common(1)[0][0]
                    # Second most common (if different) = heading font
                    for f, _ in fc.most_common():
                        if f != body_font:
                            heading_font = f
                            break
                    else:
                        heading_font = body_font
                if sizes:
                    int_sizes = sorted(set(int(s) for s in sizes if int(s) >= 16))
                    if int_sizes:
                        body_size_pt = int_sizes[0] // 2  # half-points to points
                        heading_size_pt = int_sizes[-1] // 2 if len(int_sizes) > 1 else body_size_pt + 4
        except Exception as e:
            logger.warning(f"Could not read styles from source resume: {e}")

        doc = Document()

        # Apply extracted styles
        style = doc.styles["Normal"]
        style.font.name = body_font
        style.font.size = Pt(body_size_pt)

        for h_level in ("Heading 1", "Heading 2"):
            if h_level in doc.styles:
                h_style = doc.styles[h_level]
                h_style.font.name = heading_font
                h_style.font.size = Pt(heading_size_pt if h_level == "Heading 1" else heading_size_pt - 2)
                h_style.font.bold = True

        for line in text.split("\n"):
            line = line.strip()
            if not line:
                doc.add_paragraph()
                continue

            if line.startswith("##"):
                doc.add_heading(line.lstrip("#").strip(), level=2)
            elif line.startswith("#"):
                doc.add_heading(line.lstrip("#").strip(), level=1)
            elif line.isupper() and len(line) < 60:
                doc.add_heading(line, level=2)
            elif line.startswith("- ") or line.startswith("• "):
                doc.add_paragraph(line[2:], style="List Bullet")
            else:
                doc.add_paragraph(line)

        doc.save(output_path)
        logger.info(f"ATS-optimized resume saved to {output_path} (styled from original: {body_font}/{heading_font})")

    def _save_optimized_docx(self, output_path: str, text: str) -> None:
        """Save optimized resume text as a .docx with ATS-friendly formatting."""
        from docx import Document
        from docx.shared import Pt

        doc = Document()

        # ATS-friendly defaults
        style = doc.styles["Normal"]
        font = style.font
        font.name = "Calibri"
        font.size = Pt(11)

        for line in text.split("\n"):
            line = line.strip()
            if not line:
                doc.add_paragraph()
                continue

            # Detect section headers (all caps or starts with ##)
            if line.startswith("##"):
                heading = doc.add_heading(line.lstrip("#").strip(), level=2)
            elif line.startswith("#"):
                heading = doc.add_heading(line.lstrip("#").strip(), level=1)
            elif line.isupper() and len(line) < 60:
                heading = doc.add_heading(line, level=2)
            elif line.startswith("- ") or line.startswith("• "):
                doc.add_paragraph(line[2:], style="List Bullet")
            else:
                doc.add_paragraph(line)

        doc.save(output_path)
        logger.info(f"ATS-optimized resume saved to {output_path}")

    def _score_ats_friendliness(self, text: str, target_keywords: list[str]) -> int:
        """Score the ATS-friendliness of a resume text (0-100)."""
        score = 0
        text_lower = text.lower()

        # Keyword coverage (up to 50 points)
        if target_keywords:
            matches = sum(1 for kw in target_keywords if kw.lower() in text_lower)
            keyword_coverage = matches / len(target_keywords)
            score += int(keyword_coverage * 50)

        # Standard section headers (up to 20 points)
        standard_headers = ["experience", "education", "skills", "summary", "projects", "certifications"]
        found_headers = sum(1 for h in standard_headers if h in text_lower)
        score += min(found_headers * 5, 20)

        # Length check (up to 10 points)
        word_count = len(text.split())
        if 300 <= word_count <= 1500:
            score += 10
        elif 200 <= word_count <= 2000:
            score += 5

        # No tables/images penalty already handled by format (up to 10 points)
        score += 10  # Plain text format is inherently ATS-friendly

        # Contact info presence (up to 10 points)
        import re
        if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
            score += 5
        if re.search(r"\+?\d[\d\s\-()]{7,}", text):
            score += 5

        return min(score, 100)
