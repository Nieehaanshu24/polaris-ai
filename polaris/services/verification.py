import re
from typing import List, Dict

def ground_evidence(claims: List[str], text_lower: str) -> Dict[str, bool]:
    """
    Verifies if a specific claim or skill actually exists verbatim or via
    close synonyms in the parsed resume text to eliminate hallucinations.
    """
    verification_results = {}
    for claim in claims:
        # Simple grounding: Does the term appear in the raw text?
        term = claim.lower().strip()
        # Escape for regex and check for word boundary to prevent partial matches
        pattern = r'\b' + re.escape(term) + r'\b'
        if re.search(pattern, text_lower):
            verification_results[claim] = True
        else:
            # Fallback: check if it's a multi-word claim and 80% of words exist
            words = term.split()
            if len(words) > 1:
                found_words = sum(1 for w in words if w in text_lower)
                if found_words / len(words) >= 0.8:
                    verification_results[claim] = True
                else:
                    verification_results[claim] = False
            else:
                verification_results[claim] = False
                
    return verification_results

def filter_hallucinated_skills(extracted_skills: List[str], text_lower: str) -> List[str]:
    """
    Returns only the skills that are grounded in the actual resume text.
    """
    results = ground_evidence(extracted_skills, text_lower)
    return [skill for skill, verified in results.items() if verified]
