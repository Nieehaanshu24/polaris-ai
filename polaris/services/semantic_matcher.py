import re
import math
from typing import List, Dict, Tuple

# Fallback semantic matcher using TF-IDF and N-gram overlap
# if a dedicated embedding model is not available.

def tokenize(text: str) -> set:
    text = re.sub(r'[^a-z0-9]', ' ', text.lower())
    return set(text.split())

def calculate_jaccard_similarity(set1: set, set2: set) -> float:
    if not set1 or not set2:
        return 0.0
    intersection = set1.intersection(set2)
    union = set1.union(set2)
    return len(intersection) / len(union)

def semantic_similarity(text1: str, text2: str) -> float:
    """Calculates a simulated semantic similarity score between 0 and 1."""
    tokens1 = tokenize(text1)
    tokens2 = tokenize(text2)
    
    # Exact match
    if text1.lower().strip() == text2.lower().strip():
        return 1.0
        
    # Subset match (e.g., 'react' in 'react native')
    if text1.lower() in text2.lower() or text2.lower() in text1.lower():
        # High similarity for subset but not 1.0 unless it's very close
        return 0.85
        
    return calculate_jaccard_similarity(tokens1, tokens2)

def match_skills_semantically(candidate_skills: List[str], required_dimensions: Dict[str, List[str]], resume_text_lower: str) -> Dict[str, int]:
    """Matches a candidate's skills to the JD dimensions using simulated semantic matching.
    Returns a score from 0 to 10 for each dimension.
    """
    scores = {}
    
    for dim_key, dim_keywords in required_dimensions.items():
        best_dim_score = 0.0
        
        # 1. Check exact/substring matches in resume text for immediate strong signals
        for kw in dim_keywords:
            if kw.lower() in resume_text_lower:
                best_dim_score = max(best_dim_score, 1.0)
                
        # 2. Compare candidate structured skills with dimension keywords semantically
        for c_skill in candidate_skills:
            for kw in dim_keywords:
                sim = semantic_similarity(c_skill, kw)
                if sim > best_dim_score:
                    best_dim_score = sim
                    
        # Scale to 0-10
        scores[dim_key] = min(10, int(round(best_dim_score * 10)))
        
    return scores
