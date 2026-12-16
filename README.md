# Punch

Punches in/out on the intranet attendance page with Chrome (Selenium).

- Workdays (Taipei time): punches once at a random time in 07:30–08:00 and once in 17:00–18:00,
  if `active`. If the switch is off at that time, it waits; turned on before the range ends, it
  punches right away, otherwise that punch is skipped. Never punches outside these ranges.
- Workdays 07:00–18:00: checks the wiki switch every `POLL_MINUTES` (default 10).
  Each check is a ~0.5 KB request; the wiki page itself is only downloaded after it was edited.
- `once`: punches one extra time at that moment (workdays 07:00–18:00, when the wiki is checked).
- Workdays come from the Taiwan government office calendar
  ([ruyut/TaiwanCalendar](https://github.com/ruyut/TaiwanCalendar) via jsDelivr), so national
  holidays and make-up days off are skipped. Cached in `.calendar/`, refreshed weekly; if it
  can't be downloaded, Mon–Fri is used.

Chrome is required; chromedriver is downloaded automatically by Selenium Manager.
(Edge cannot be automated on this machine: `DeveloperToolsAvailability` policy is 2.)

## Wiki switch

Put one line of JSON on the [wiki home page](https://github.com/elsonly/punch_bot/wiki):

```
{"active": true, "once": "2026-12-15 12:00"}
```

- `active`: allow the scheduled morning / evening punches.
- `once`: optional, Taipei time with full date. Set it at least `POLL_MINUTES` ahead so it
  fires on time; if noticed up to 30 min late it still fires, later than that it is dropped.
  Each value fires only once (remembered in `.state.json`, survives restarts).

## .env

```
USER_ID=UserId
USER_PASSWORD=Password
POLL_MINUTES=10  # optional
```

## Run

```
uv run python -m punch
```

or `punch.bat`.

## Layout

```
punch/
  __main__.py  entry point + 30 s tick loop
  bot.py       random window punches, once-punch, switch polling
  browser.py   Chrome login + punch
  switch.py    wiki switch reader
  clock.py     Taipei time
  holiday.py   Taiwan workday calendar
  config.py    .env loading
```
