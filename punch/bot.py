import datetime as dt
import json
import random
from dataclasses import dataclass

from loguru import logger

from punch import browser
from punch.config import ROOT, Config
from punch.holiday import Calendar
from punch.switch import Switch, SwitchReader

STATE_PATH = ROOT / ".state.json"
MAX_SWITCH_ERRORS = 3  # after this many failed checks in a row, assume active
ONCE_GRACE = dt.timedelta(minutes=30)  # a once-punch noticed later than this is dropped
END_MARGIN = dt.timedelta(minutes=1)  # keep random targets clear of the window end (tick is 30 s)


@dataclass(frozen=True)
class Window:
    start: dt.time
    end: dt.time

    def contains(self, t: dt.time) -> bool:
        return self.start <= t < self.end


MORNING = Window(dt.time(7, 30), dt.time(8, 0))
EVENING = Window(dt.time(17, 0), dt.time(18, 0))
WINDOWS = (MORNING, EVENING)
POLL_HOURS = Window(dt.time(7, 0), dt.time(18, 0))  # wiki is only checked on workdays in this range


def random_target(window: Window, now: dt.datetime) -> dt.datetime:
    """Random time inside the window, not earlier than now."""
    start = max(now, dt.datetime.combine(now.date(), window.start, now.tzinfo))
    end = dt.datetime.combine(now.date(), window.end, now.tzinfo) - END_MARGIN
    if start >= end:
        return start
    return start + dt.timedelta(seconds=random.randint(0, int((end - start).total_seconds())))


def _load_last_once() -> str | None:
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8")).get("last_once")
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _save_last_once(value: str) -> None:
    STATE_PATH.write_text(json.dumps({"last_once": value}), encoding="utf-8")


class Bot:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.reader = SwitchReader()
        self.calendar = Calendar()
        self.switch = Switch()
        self.switch_errors = 0
        self.last_poll: dt.datetime | None = None
        self.targets: dict[Window, dt.datetime] = {}  # today's random punch time per window
        self.done: dict[Window, dt.date] = {}
        self.last_once = _load_last_once()

    @property
    def active(self) -> bool:
        return self.switch.active or self.switch_errors >= MAX_SWITCH_ERRORS

    def tick(self, now: dt.datetime) -> None:
        self._poll(now)
        self._check_once(now)
        self._check_windows(now)

    def _poll(self, now: dt.datetime) -> None:
        if not POLL_HOURS.contains(now.time()) or not self.calendar.is_workday(now.date()):
            return
        if self.last_poll and now - self.last_poll < dt.timedelta(minutes=self.config.poll_minutes):
            return
        self.last_poll = now
        try:
            self.switch = self.reader.read()
            self.switch_errors = 0
        except Exception as e:
            self.switch_errors += 1
            logger.warning(f"switch check failed ({self.switch_errors}/{MAX_SWITCH_ERRORS}): {e}")

    def _check_once(self, now: dt.datetime) -> None:
        once = self.switch.once
        if once is None or once.isoformat() == self.last_once:
            return
        if once <= now < once + ONCE_GRACE:
            self.last_once = once.isoformat()
            _save_last_once(self.last_once)
            self._punch(f"once {once:%Y-%m-%d %H:%M}")

    def _check_windows(self, now: dt.datetime) -> None:
        if not self.calendar.is_workday(now.date()):
            return
        for w in WINDOWS:
            if self.done.get(w) == now.date() or not w.contains(now.time()):
                continue
            target = self.targets.get(w)
            if target is None or target.date() != now.date():
                target = self.targets[w] = random_target(w, now)
                logger.info(f"window {w.start:%H:%M}-{w.end:%H:%M}: punch at {target:%H:%M:%S}")
            if now >= target and self.active:
                self.done[w] = now.date()
                self._punch(f"window {w.start:%H:%M}")

    def _punch(self, reason: str) -> None:
        logger.info(f"punch ({reason})")
        try:
            result = browser.punch(self.config.user_id, self.config.user_password)
            logger.info(f"punch success: {result}")
        except Exception:
            logger.exception("punch failed")
