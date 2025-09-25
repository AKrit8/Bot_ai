import time
from typing import Dict, Iterable, List, Optional, Tuple

import requests

from config import get_settings


HH_API_BASE = "https://api.hh.ru"


class HHClient:
    def __init__(self, user_agent: str, area_id: Optional[str] = None):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": user_agent,
            "Accept": "application/json",
        })
        self.area_id = area_id

    def search_vacancies(self, query: str, per_page: int = 50, pages: int = 1) -> List[Dict]:
        vacancies: List[Dict] = []
        for page in range(pages):
            params = {
                "text": query,
                "per_page": per_page,
                "page": page,
            }
            if self.area_id:
                params["area"] = self.area_id
            resp = self.session.get(f"{HH_API_BASE}/vacancies", params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            items = data.get("items", [])
            vacancies.extend(items)
            # polite delay to respect rate limits
            time.sleep(0.4)
            if page >= data.get("pages", 1) - 1:
                break
        return vacancies

    def get_vacancy_details(self, vacancy_id: str) -> Dict:
        resp = self.session.get(f"{HH_API_BASE}/vacancies/{vacancy_id}", timeout=30)
        resp.raise_for_status()
        return resp.json()

    def aggregate_market_skills(self, query: str, limit: int) -> Dict[str, int]:
        per_page = 50
        pages = max(1, min(10, (limit + per_page - 1) // per_page))
        vacancies = self.search_vacancies(query=query, per_page=per_page, pages=pages)
        skills_frequency: Dict[str, int] = {}
        for item in vacancies[:limit]:
            try:
                details = self.get_vacancy_details(item["id"]) if "id" in item else item
            except requests.HTTPError:
                continue
            # key_skills is a list of {name: "Python"}
            key_skills = details.get("key_skills") or []
            for skill in key_skills:
                name = (skill.get("name") or "").strip()
                if not name:
                    continue
                key = name.lower()
                skills_frequency[key] = skills_frequency.get(key, 0) + 1
            # Extract from description text as a fallback (very naive)
            description = details.get("description") or ""
            for token in _tokenize_possible_skills(description):
                key = token.lower()
                skills_frequency[key] = skills_frequency.get(key, 0) + 1
            time.sleep(0.2)
        return skills_frequency


def _tokenize_possible_skills(text: str) -> Iterable[str]:
    # Very basic heuristic: split on non-letters/digits and keep medium-long tokens
    import re
    tokens = re.split(r"[^A-Za-zА-Яа-я0-9+#./-]+", text)
    for t in tokens:
        t = t.strip().strip(".,:;()[]{}")
        if len(t) < 2:
            continue
        if t.isdigit():
            continue
        yield t


def build_hh_client_from_env() -> HHClient:
    cfg = get_settings()
    return HHClient(user_agent=cfg.hh_user_agent, area_id=cfg.hh_area_id)