"""
Visa/work authorization detection service.
Analyzes job descriptions to determine visa friendliness and citizen/PR requirements.
"""
import re
import logging
from typing import Optional

from config import USER_CITIZENSHIP

logger = logging.getLogger(__name__)

# Patterns that indicate foreigner-friendly positions
VISA_FRIENDLY_PATTERNS = [
    r"visa\s+sponsor",
    r"relocation\s+(support|assist|package|bonus)",
    r"international\s+candidates?\s+(welcome|encouraged|accepted)",
    r"open\s+to\s+(international|foreign|overseas)",
    r"willing\s+to\s+sponsor",
    r"work\s+visa\s+provided",
    r"employment\s+pass\s+(support|sponsor|assist)",
    r"relocation\s+to\s+",
    r"global\s+talent",
    r"no\s+visa\s+restriction",
]

# Patterns that indicate citizen/PR-only requirements
CITIZEN_ONLY_PATTERNS = [
    r"must\s+be\s+(a\s+)?(citizen|permanent\s+resident|PR|national)",
    r"(citizen|PR|permanent\s+resident)\s+only",
    r"right\s+to\s+work\s+(in|required)",
    r"authorized\s+to\s+work\s+in",
    r"security\s+clearance\s+required",
    r"must\s+have\s+(valid|existing)\s+work\s+(permit|authorization|visa)",
    r"no\s+visa\s+sponsorship",
    r"will\s+not\s+sponsor",
    r"unable\s+to\s+sponsor",
    r"not\s+able\s+to\s+sponsor",
    r"candidates\s+must\s+be\s+eligible\s+to\s+work",
    r"must\s+already\s+have\s+(the\s+)?right\s+to\s+work",
    r"local\s+candidates?\s+(only|preferred)",
]


def analyze_visa_requirements(
    description: str,
    country: str = "",
) -> dict:
    """
    Analyze a job description for visa/work authorization requirements.

    Returns:
        dict with keys:
            visa_friendly: 1 (yes), 0 (no/restricted), None (unclear)
            visa_notes: explanation string
            citizen_pr_only: 1 if explicitly citizen/PR only, 0 otherwise
    """
    if not description:
        return {"visa_friendly": None, "visa_notes": "", "citizen_pr_only": 0}

    desc_lower = description.lower()
    result = {
        "visa_friendly": None,
        "visa_notes": "",
        "citizen_pr_only": 0,
    }

    # Check for Malaysian jobs — no visa needed
    if _is_malaysia_job(country):
        result["visa_friendly"] = 1
        result["visa_notes"] = "Malaysia — Malaysian citizen, no visa required"
        return result

    # Check citizen/PR-only patterns first (higher priority)
    citizen_matches = []
    for pattern in CITIZEN_ONLY_PATTERNS:
        matches = re.findall(pattern, desc_lower)
        if matches:
            citizen_matches.append(pattern)

    if citizen_matches:
        result["citizen_pr_only"] = 1
        result["visa_friendly"] = 0
        result["visa_notes"] = "Citizen/PR only requirement detected"
        return result

    # Check visa-friendly patterns
    friendly_matches = []
    for pattern in VISA_FRIENDLY_PATTERNS:
        matches = re.findall(pattern, desc_lower)
        if matches:
            friendly_matches.append(pattern)

    if friendly_matches:
        result["visa_friendly"] = 1
        result["visa_notes"] = "Visa sponsorship/relocation support indicated"
    else:
        result["visa_friendly"] = None
        result["visa_notes"] = "No explicit visa information found"

    return result


def _is_malaysia_job(country: str) -> bool:
    """Check if the job is in Malaysia (user's home country)."""
    if not country:
        return False
    country_lower = country.lower()
    return any(kw in country_lower for kw in ["malaysia", "my", "kuala lumpur", "kl", "penang", "johor"])


def should_auto_exclude(visa_result: dict, country: str) -> bool:
    """Determine if a job should be auto-excluded based on visa requirements."""
    if _is_malaysia_job(country):
        return False  # Never exclude Malaysian jobs
    return visa_result.get("citizen_pr_only", 0) == 1
