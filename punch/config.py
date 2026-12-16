import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"


@dataclass(frozen=True)
class Config:
    user_id: str
    user_password: str
    poll_minutes: int  # minutes between wiki switch checks


def load_config() -> Config:
    if not ENV_PATH.is_file():
        raise FileNotFoundError(f"please provide {ENV_PATH}")
    load_dotenv(ENV_PATH)
    return Config(
        user_id=os.environ["USER_ID"],
        user_password=os.environ["USER_PASSWORD"],
        poll_minutes=int(os.environ.get("POLL_MINUTES", 10)),
    )
