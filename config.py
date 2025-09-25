import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


load_dotenv()


@dataclass
class Settings:
    telegram_bot_token: str
    hh_area_id: Optional[str]
    hh_user_agent: str
    n_vacancies: int
    openai_api_key: Optional[str]

    @property
    def openai_enabled(self) -> bool:
        return bool(self.openai_api_key)


def get_settings() -> Settings:
    return Settings(
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        hh_area_id=os.getenv("HH_AREA_ID") or None,
        hh_user_agent=os.getenv("HH_USER_AGENT", "TelegramBotSkillAnalyzer/1.0"),
        n_vacancies=int(os.getenv("N_VACANCIES", "80")),
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
    )