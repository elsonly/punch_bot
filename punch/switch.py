import datetime as dt
import json
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup
from loguru import logger

from punch.clock import TPE

# Remote switch: a <p> on the wiki page holding JSON, e.g.
#   {"active": true, "once": "2026-12-15 12:00"}
# active: allow the scheduled morning / evening punches
# once:   punch one extra time at this Taipei time (full date required)
WIKI_URL = "https://github.com/elsonly/punch_bot/wiki"
# ~0.5 KB git endpoint that changes whenever the wiki is edited; the ~130 KB page is only fetched then
WIKI_REFS_URL = "https://github.com/elsonly/punch_bot.wiki.git/info/refs?service=git-upload-pack"
TIMEOUT = 10


@dataclass(frozen=True)
class Switch:
    active: bool = False
    once: dt.datetime | None = None


def parse(text: str) -> Switch:
    data = json.loads(text)
    once = None
    if data.get("once"):
        try:
            once = dt.datetime.fromisoformat(data["once"]).replace(tzinfo=TPE)
        except ValueError:
            logger.warning(f"invalid once value: {data['once']!r}, expected 'YYYY-MM-DD HH:MM'")
    return Switch(active=bool(data.get("active", False)), once=once)


class SwitchReader:
    def __init__(self) -> None:
        self._version: bytes | None = None
        self._switch = Switch()

    def read(self) -> Switch:
        version = self._get(WIKI_REFS_URL)
        if version != self._version:
            self._switch = self._fetch()
            self._version = version
            logger.info(f"switch updated: {self._switch}")
        return self._switch

    def _fetch(self) -> Switch:
        soup = BeautifulSoup(self._get(WIKI_URL), "html.parser")
        for p in soup.find_all("p"):
            if "active" in p.text:
                return parse(p.text)
        return Switch()

    @staticmethod
    def _get(url: str) -> bytes:
        resp = requests.get(url, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp.content
