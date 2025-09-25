from dataclasses import dataclass
from typing import Dict, List, Tuple

from rapidfuzz import fuzz, process


@dataclass
class SkillsReport:
    matched_skills: List[Tuple[str, str, int]]  # (resume_skill, market_skill, score)
    missing_skills: List[Tuple[str, int]]       # (market_skill, demand)
    extra_resume_skills: List[str]


def compute_skill_gaps(resume_tokens: List[str], market_skill_freq: Dict[str, int], *, similarity_threshold: int = 85) -> SkillsReport:
    resume_unique = sorted(set([t.lower() for t in resume_tokens]))
    market_skills = list(market_skill_freq.keys())

    # Map resume skills to market skills via fuzzy matching
    matched: List[Tuple[str, str, int]] = []
    taken_market: set = set()
    for r in resume_unique:
        if not market_skills:
            break
        best = process.extractOne(r, market_skills, scorer=fuzz.token_set_ratio)
        if best is None:
            continue
        candidate, score, _ = best
        if score >= similarity_threshold:
            matched.append((r, candidate, int(score)))
            taken_market.add(candidate)

    # Missing skills: market skills not matched, sorted by demand desc
    missing = [(m, market_skill_freq[m]) for m in market_skills if m not in taken_market]
    missing.sort(key=lambda x: (-x[1], x[0]))

    # Extra resume skills: tokens not matched to any market skill
    matched_resume = {r for (r, _, _) in matched}
    extra = [r for r in resume_unique if r not in matched_resume]

    return SkillsReport(
        matched_skills=matched,
        missing_skills=missing,
        extra_resume_skills=extra,
    )