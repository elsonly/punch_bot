import time

from loguru import logger

from punch.bot import POLL_HOURS, WINDOWS, Bot
from punch.clock import now
from punch.config import load_config

TICK_SECONDS = 30


def main() -> None:
    config = load_config()
    bot = Bot(config)
    logger.info(
        f"windows: {[f'{w.start:%H:%M}-{w.end:%H:%M}' for w in WINDOWS]}, "
        f"wiki check every {config.poll_minutes} min on workdays {POLL_HOURS.start:%H:%M}-{POLL_HOURS.end:%H:%M}"
    )
    while True:
        try:
            bot.tick(now())
        except Exception:
            logger.exception("tick failed")
        time.sleep(TICK_SECONDS)


if __name__ == "__main__":
    main()
