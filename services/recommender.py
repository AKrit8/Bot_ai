from typing import Dict, Iterable, List, Tuple


_CURATED_LINKS = {
    # Programming languages / fundamentals
    "python": [
        "https://docs.python.org/3/tutorial/",
        "https://www.coursera.org/specializations/python",
        "https://realpython.com/",
    ],
    "sql": [
        "https://www.sql-ex.ru/",
        "https://mode.com/sql-tutorial/",
        "https://selectstarsql.com/",
    ],
    "excel": [
        "https://support.microsoft.com/excel",
        "https://www.coursera.org/learn/excel-data-analysis",
    ],
    # Data / DS
    "pandas": [
        "https://pandas.pydata.org/docs/",
        "https://www.kaggle.com/learn/pandas",
    ],
    "numpy": [
        "https://numpy.org/doc/",
        "https://www.coursera.org/learn/machine-learning-with-python",
    ],
    "statistics": [
        "https://www.coursera.org/specializations/statistics",
        "https://www.khanacademy.org/math/statistics-probability",
    ],
    "machine learning": [
        "https://www.coursera.org/learn/machine-learning",
        "https://www.fast.ai/",
    ],
    # Web / Backend examples
    "django": [
        "https://docs.djangoproject.com/en/stable/",
        "https://www.djangoproject.com/start/",
    ],
    "flask": [
        "https://flask.palletsprojects.com/en/latest/",
        "https://testdriven.io/blog/flask-101/",
    ],
    "docker": [
        "https://docs.docker.com/get-started/",
        "https://labs.play-with-docker.com/",
    ],
}


def recommend_learning_paths(missing_skills: List[Tuple[str, int]], *, top_k: int = 12) -> Dict[str, List[str]]:
    # Return map skill -> top links
    recs: Dict[str, List[str]] = {}
    for skill, _demand in missing_skills[:top_k]:
        key = skill.lower()
        # exact match or partial containing
        links = _CURATED_LINKS.get(key)
        if not links:
            for k, v in _CURATED_LINKS.items():
                if k in key or key in k:
                    links = v
                    break
        recs[skill] = links or []
    return recs


def build_study_plan(missing_skills: List[Tuple[str, int]]) -> List[str]:
    # Produce a naive weekly plan: 4-6 weeks based on demand order
    plan: List[str] = []
    weeks = min(6, max(4, (len(missing_skills) + 2) // 3))
    chunk = max(1, (len(missing_skills) + weeks - 1) // weeks)
    for i in range(weeks):
        start = i * chunk
        end = min(len(missing_skills), start + chunk)
        if start >= end:
            break
        skills = ", ".join([s for (s, _d) in missing_skills[start:end]])
        plan.append(f"Неделя {i+1}: освоить — {skills}")
    return plan