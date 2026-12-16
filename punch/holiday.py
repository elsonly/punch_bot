import datetime as dt
import json
import time

import requests
from loguru import logger

from punch.config import ROOT

# Taiwan government office calendar (DGPA data, includes make-up holidays / workdays), served via jsDelivr
CALENDAR_URL = "https://cdn.jsdelivr.net/gh/ruyut/TaiwanCalendar/data/{year}.json"
CACHE_DIR = ROOT / ".calendar"
REFRESH_SECONDS = 7 * 24 * 3600  # re-download a cached year at most weekly, in case the calendar is revised
RETRY_SECONDS = 3600  # after a failed download, wait this long before trying again
TIMEOUT = 10


class Calendar:
    def __init__(self) -> None:
        self._holidays: dict[int, dict[str, bool]] = {}  # year -> {"YYYYMMDD": is_holiday}
        self._checked: dict[int, float] = {}  # year -> last download attempt / cache load time

    def is_workday(self, day: dt.date) -> bool:
        holidays = self._get(day.year)
        if holidays is None:  # no calendar available: fall back to Mon-Fri
            return day.weekday() < 5
        return not holidays.get(day.strftime("%Y%m%d"), day.weekday() >= 5)

    def _get(self, year: int) -> dict[str, bool] | None:
        last = self._checked.get(year)
        if last is not None and time.time() - last < (REFRESH_SECONDS if year in self._holidays else RETRY_SECONDS):
            return self._holidays.get(year)
        self._checked[year] = time.time()

        path = CACHE_DIR / f"{year}.json"
        if year not in self._holidays and path.is_file():
            self._holidays[year] = _parse(path.read_text(encoding="utf-8"))
            if time.time() - path.stat().st_mtime < REFRESH_SECONDS:
                return self._holidays[year]
        try:
            resp = requests.get(CALENDAR_URL.format(year=year), timeout=TIMEOUT)
            resp.raise_for_status()
            self._holidays[year] = _parse(resp.text)
            CACHE_DIR.mkdir(exist_ok=True)
            path.write_text(resp.text, encoding="utf-8")
            logger.info(f"calendar {year} updated")
        except Exception as e:
            logger.warning(f"calendar {year} download failed: {e}")
        return self._holidays.get(year)


def _parse(text: str) -> dict[str, bool]:
    return {d["date"]: bool(d["isHoliday"]) for d in json.loads(text)}
