"""
OpenAI GPT service — cover letter generation, job matching, resume analysis, ATS keywords.
"""
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class OpenAIService:
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        if not api_key:
            raise ValueError("OpenAI API key is required. Configure it in Settings.")
        self.api_key = api_key
        self.model = model

    def _get_client(self):
        from openai import OpenAI
        return OpenAI(api_key=self.api_key)

    def score_job_match(self, job_description: str, resume_text: str) -> dict:
        """Score how well a resume matches a job description."""
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": (
                    "You are an expert career advisor. Score how well this resume matches the job. "
                    "Return JSON with keys: score (0-100), matching_skills (list), "
                    "missing_skills (list), summary (string)."
                )},
                {"role": "user", "content": (
                    f"## Job Description\n{job_description[:4000]}\n\n"
                    f"## Resume\n{resume_text[:4000]}"
                )},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=1000,
        )
        return json.loads(response.choices[0].message.content)

    def generate_cover_letter(
        self,
        job_description: str,
        resume_text: str,
        company: str = "",
        position: str = "",
    ) -> str:
        """Generate a personalized, ATS-friendly cover letter."""
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": (
                    "You are an expert career coach writing a professional cover letter. "
                    "RULES:\n"
                    "1. Write in first person as the candidate\n"
                    "2. Match the candidate's actual skills and experience to the job requirements\n"
                    "3. DO NOT copy sentences or phrases directly from the job description\n"
                    "4. Use original, natural language that reflects the candidate's voice\n"
                    "5. Keep it under 400 words, 3-4 paragraphs\n"
                    "6. Be confident but not arrogant\n"
                    "7. Make it ATS-friendly: use standard formatting, include relevant keywords naturally\n"
                    "8. Output ONLY the cover letter body (no date, address, salutation, or closing signature)\n"
                    "9. Do not fabricate experiences or skills not mentioned in the resume"
                )},
                {"role": "user", "content": (
                    f"## Position: {position} at {company}\n\n"
                    f"## Job Description\n{job_description[:4000]}\n\n"
                    f"## My Resume\n{resume_text[:4000]}\n\n"
                    "Write the cover letter body paragraphs."
                )},
            ],
            temperature=0.7,
            max_tokens=1000,
        )
        return response.choices[0].message.content

    def select_best_resume_category(
        self, job_description: str, categories: list[dict]
    ) -> dict:
        """Determine which resume category best matches a job."""
        client = self._get_client()
        cat_list = "\n".join(
            f"- {c['name']}: {c.get('description', '')}" for c in categories
        )
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": (
                    "You are a career advisor. Given a job description and resume categories, "
                    "select the best matching category. Return JSON: "
                    '{"category": "category_name", "confidence": 0-100, "reason": "..."}'
                )},
                {"role": "user", "content": (
                    f"## Job Description\n{job_description[:3000]}\n\n"
                    f"## Resume Categories\n{cat_list}"
                )},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
            max_tokens=300,
        )
        return json.loads(response.choices[0].message.content)

    def extract_ats_keywords(self, job_description: str) -> list[str]:
        """Extract ATS-critical keywords from a job description."""
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": (
                    "Extract the most important ATS keywords from this job description. "
                    "Focus on: technical skills, tools, certifications, methodologies, "
                    "and domain-specific terms that ATS systems scan for. "
                    'Return JSON: {"keywords": ["keyword1", "keyword2", ...]}'
                )},
                {"role": "user", "content": job_description[:4000]},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=500,
        )
        result = json.loads(response.choices[0].message.content)
        return result.get("keywords", [])

    def suggest_resume_improvements(
        self, job_description: str, resume_text: str
    ) -> str:
        """Suggest improvements to make a resume better match a job."""
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": (
                    "You are an expert resume advisor. Analyze this resume against the job description "
                    "and provide specific, actionable improvement suggestions. Focus on:\n"
                    "1. Missing keywords that should be added\n"
                    "2. Experience descriptions that could be reworded to better match\n"
                    "3. Skills to highlight or add\n"
                    "4. ATS optimization tips\n"
                    "Do NOT fabricate experiences. Only suggest rewording existing content "
                    "or adding skills the candidate likely has based on their background."
                )},
                {"role": "user", "content": (
                    f"## Job Description\n{job_description[:4000]}\n\n"
                    f"## Resume\n{resume_text[:4000]}"
                )},
            ],
            temperature=0.5,
            max_tokens=1500,
        )
        return response.choices[0].message.content

    def optimize_resume_text(
        self, resume_text: str, keywords: list[str], job_description: str
    ) -> str:
        """Generate an ATS-optimized version of the resume text."""
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": (
                    "You are an expert resume writer. Optimize this resume for ATS systems by "
                    "naturally incorporating the given keywords. RULES:\n"
                    "1. Keep all factual content unchanged\n"
                    "2. Do NOT invent new experiences or skills\n"
                    "3. Weave keywords naturally into existing bullet points and descriptions\n"
                    "4. Use standard section headers (Experience, Education, Skills, etc.)\n"
                    "5. Keep the same overall structure\n"
                    "6. Output the full optimized resume text"
                )},
                {"role": "user", "content": (
                    f"## Keywords to incorporate\n{', '.join(keywords)}\n\n"
                    f"## Job Description Context\n{job_description[:2000]}\n\n"
                    f"## Resume to Optimize\n{resume_text[:5000]}"
                )},
            ],
            temperature=0.4,
            max_tokens=3000,
        )
        return response.choices[0].message.content

    def detect_visa_requirements(self, job_description: str, country: str) -> dict:
        """Use GPT to analyze ambiguous visa/work authorization requirements."""
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": (
                    "Analyze this job posting for visa/work authorization requirements. "
                    "The applicant is a Malaysian citizen applying for a job in " + country + ". "
                    "Return JSON: {"
                    '"visa_friendly": true/false/null (null if unclear), '
                    '"citizen_pr_only": true/false, '
                    '"notes": "brief explanation"'
                    "}"
                )},
                {"role": "user", "content": job_description[:3000]},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=300,
        )
        return json.loads(response.choices[0].message.content)
