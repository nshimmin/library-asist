"""Upcoming library programs and events, read live from the library's calendar.

Events are NOT put in the search index: a saved copy goes stale within days.
Instead, when someone asks about programs or events, the assistant calls the
get_upcoming_events tool (in app.py), which reads the calendar's iCal feed,
keeps it for an hour, and hands the assistant the upcoming events, grouped by
title with their dates and times.

Permission: WhoFi's robots.txt asks automated tools not to crawl the site.
North Liberty Library has WhoFi's permission to fetch this feed (Dec 2026).
Another library: get your calendar vendor's feed address (iCal) and their
permission, then change EVENTS_FEED_URL and EVENTS_PAGE_URL below.

Check what the assistant would see (run in Codespaces, not from the app):
  python events.py               # the next 14 days
  python events.py 30            # the next 30 days
  python events.py 30 storytime  # the next 30 days, only events matching "storytime"
  python events.py --raw         # the first events exactly as the feed sends them
"""
import html
import re
import sys
import threading
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

# ---- Settings (another library would change these) --------------------------
EVENTS_FEED_URL = "https://northliberty-ia.whofi.com/calendar/ical"
EVENTS_PAGE_URL = "https://northliberty-ia.whofi.com/calendar"   # where people see the full calendar
TIMEZONE = ZoneInfo("America/Chicago")
USER_AGENT = "MordecAI (North Liberty Library assistant; feed use permitted by WhoFi)"

CACHE_SECONDS = 3600      # read the feed at most once an hour
DEFAULT_DAYS = 14         # how far ahead to look unless asked
MAX_DAYS = 60
MAX_TITLES = 40           # keeps the list short enough for the AI model's limits
MAX_DATES_PER_TITLE = 6
DESCRIPTION_CHARS = 200

_cache = {"time": 0.0, "feed": None}
_lock = threading.Lock()


def fetch_feed():
    """The feed's contents, re-downloaded at most once an hour."""
    with _lock:
        if _cache["feed"] and time.time() - _cache["time"] < CACHE_SECONDS:
            return _cache["feed"]
        response = requests.get(EVENTS_FEED_URL, headers={"User-Agent": USER_AGENT}, timeout=20)
        response.raise_for_status()
        _cache.update(time=time.time(), feed=response.content)
        return response.content


def _local(value):
    """A start or end value as (datetime in local time, all_day)."""
    if isinstance(value, datetime):
        if value.tzinfo is None:            # "floating" time: already local
            return value.replace(tzinfo=TIMEZONE), False
        return value.astimezone(TIMEZONE), False
    if isinstance(value, date):             # a date with no time: all-day event
        return datetime(value.year, value.month, value.day, tzinfo=TIMEZONE), True
    return None, False


def _text(value):
    """Plain text from a feed field, without HTML tags or extra spaces."""
    if not value:
        return ""
    text = html.unescape(re.sub(r"<[^>]+>", " ", str(value)))
    return " ".join(text.split())


def _clean_url(url):
    """The event page's address. WhoFi adds "?method=ical", which downloads a
    calendar file instead of opening the page."""
    url = str(url or "").strip()
    url = re.sub(r"[?&]method=ical\b", "", url)
    return url


def _clean_description(text, calendar_name, url):
    """Drop what every description repeats: the calendar's name at the start
    and the event's own link at the end (it has its own line)."""
    if calendar_name and text.startswith(calendar_name):
        text = text[len(calendar_name):]
    text = re.sub(r"https?://\S*/calendar/event/\S*", "", text)   # the event's link, any form
    if url:
        text = text.replace(url, "")
    return " ".join(text.split())


def _categories(event):
    value = event.get("CATEGORIES")
    if not value:
        return []
    out = []
    for item in value if isinstance(value, list) else [value]:
        cats = getattr(item, "cats", None)
        out += [str(c) for c in cats] if cats is not None else [str(item)]
    return [c for c in out if c.strip()]


def feed_reaches(feed=None):
    """The date of the last event in the feed: vendors often list only a few
    weeks ahead, so "nothing in February" may just mean "not posted yet"."""
    import icalendar
    calendar = icalendar.Calendar.from_ical(feed if feed is not None else fetch_feed())
    last = None
    for ev in calendar.walk("VEVENT"):
        if ev.get("RRULE"):
            return None          # a repeating event reaches indefinitely
        begins, _ = _local(ev.decoded("DTSTART")) if ev.get("DTSTART") else (None, False)
        if begins and (last is None or begins > last):
            last = begins
    return last


def upcoming(days=DEFAULT_DAYS, keyword="", now=None, feed=None):
    """Upcoming events as a list of dicts, soonest first."""
    import icalendar
    import recurring_ical_events

    calendar = icalendar.Calendar.from_ical(feed if feed is not None else fetch_feed())
    calendar_name = _text(calendar.get("X-WR-CALNAME"))
    start = now or datetime.now(TIMEZONE)
    end = start + timedelta(days=days)
    words = [w for w in re.findall(r"\w+", keyword.lower()) if len(w) >= 3]

    events = []
    # recurring_ical_events expands repeating events (e.g. "every Friday") into dates
    for ev in recurring_ical_events.of(calendar).between(start, end):
        if str(ev.get("STATUS", "")).upper() == "CANCELLED":
            continue
        begins, all_day = _local(ev.decoded("DTSTART") if ev.get("DTSTART") else None)
        if begins is None:
            continue
        ends, _ = _local(ev.decoded("DTEND")) if ev.get("DTEND") else (None, False)
        # 4: an event from midnight to nearly midnight is really all day
        if (not all_day and ends and begins.hour == 0 and begins.minute == 0
                and ends.date() == begins.date() and ends.hour == 23 and ends.minute >= 45):
            all_day = True
        url = _clean_url(ev.get("URL"))
        item = {
            "title": _text(ev.get("SUMMARY")) or "(untitled event)",
            "start": begins, "end": ends, "all_day": all_day,
            "location": _text(ev.get("LOCATION")),
            "categories": _categories(ev),
            "description": _clean_description(_text(ev.get("DESCRIPTION")), calendar_name, url),
            "url": url,
        }
        if words:
            haystack = " ".join([item["title"], item["description"], item["location"],
                                 " ".join(item["categories"])]).lower()
            if not any(w in haystack for w in words):
                continue
        events.append(item)
    events.sort(key=lambda e: e["start"])
    return events


def _when(e, now):
    day = e["start"].strftime("%a %b %-d")
    if e["all_day"]:
        return f"{day} (all day)"
    text = f"{day}, {e['start'].strftime('%-I:%M %p')}"
    if e["end"] and e["end"].date() == e["start"].date() and e["end"] > e["start"]:
        text += f"–{e['end'].strftime('%-I:%M %p')}"
    if e["start"] < now:
        text += " (happening now)"
    return text


def format_events(events, days, keyword="", now=None, reaches=None):
    """The events as text for the assistant: one entry per title, with its dates."""
    now = now or datetime.now(TIMEZONE)
    today = now.strftime("%A, %B %-d, %Y")
    scope = f"the next {days} days" + (f", matching \"{keyword}\"" if keyword else "")
    reach_note = ""
    if reaches and reaches < now + timedelta(days=days):
        reach_note = (f" The calendar only lists events through {reaches.strftime('%A, %B %-d')} so far;"
                      " later events may not be posted yet.")
    if not events:
        tip = " Try again without a keyword or with more days." if keyword else ""
        return (f"No events on the library's calendar for {scope} (today is {today}).{tip}{reach_note} "
                f"Full calendar: {EVENTS_PAGE_URL}")

    # The place most events share (usually the library's address) is said once
    # (only when every event lists a place, so a blank one isn't mistaken for it)
    places = [e["location"] for e in events]
    usual_place = max(set(places), key=places.count) if all(places) else ""

    groups = {}   # title -> occurrences, in date order (dicts keep insertion order)
    for e in events:
        groups.setdefault(e["title"], []).append(e)

    lines = [f"Upcoming events from the library's calendar, {scope} (today is {today})."
             + reach_note + f" Source: Library Events Calendar ({EVENTS_PAGE_URL})"]
    if usual_place:
        lines.append(f"Events are at {usual_place} unless another place is listed.")
    lines.append("")
    for title, items in list(groups.items())[:MAX_TITLES]:
        first = items[0]
        tags = "; ".join(first["categories"])
        header = f"- {title}" + (f" [{tags}]" if tags else "")
        if first["location"] and first["location"] != usual_place:
            header += f", at {first['location']}"
        lines.append(header)
        dates = [_when(e, now) for e in items[:MAX_DATES_PER_TITLE]]
        more = len(items) - MAX_DATES_PER_TITLE
        lines.append("  When: " + "; ".join(dates) + (f"; and {more} more" if more > 0 else ""))
        if first["description"]:
            about = first["description"]
            if len(about) > DESCRIPTION_CHARS:
                about = about[:DESCRIPTION_CHARS].rsplit(" ", 1)[0] + "…"
            lines.append(f"  About: {about}")
        if first["url"]:
            lines.append(f"  Link: {first['url']}")
    hidden = len(groups) - MAX_TITLES
    if hidden > 0:
        lines.append(f"\n({hidden} more programs not shown; ask about fewer days or a specific program.)")
    return "\n".join(lines)


def upcoming_events_text(days=DEFAULT_DAYS, keyword=""):
    """What the get_upcoming_events tool returns. Never raises: if the calendar
    can't be read, it says so, so the assistant can point people to the calendar."""
    try:
        days = max(1, min(int(days or DEFAULT_DAYS), MAX_DAYS))
    except (TypeError, ValueError):
        days = DEFAULT_DAYS
    keyword = (keyword or "").strip()
    try:
        return format_events(upcoming(days, keyword), days, keyword, reaches=feed_reaches())
    except Exception as err:   # network trouble, or a feed the parser can't read
        print(f"events: couldn't read the calendar feed: {err!r}")
        return ("The library's event calendar couldn't be reached right now. "
                f"Tell the person to check the calendar directly: {EVENTS_PAGE_URL}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--raw" in args:
        text = fetch_feed().decode("utf-8", errors="replace")
        starts = [m.start() for m in re.finditer("BEGIN:VEVENT", text)]
        print(text[: starts[3] if len(starts) > 3 else 4000])
        print(f"\n... {len(starts)} events in the feed. Repeating events (RRULE): {text.count('RRULE:')}")
        sys.exit()
    days = int(args[0]) if args and args[0].isdigit() else DEFAULT_DAYS
    keyword = " ".join(a for a in args if not a.isdigit())
    started = time.time()
    output = upcoming_events_text(days, keyword)
    print(output)
    print(f"\n[{len(output)} characters, about {len(output) // 4} tokens; {time.time() - started:.1f} seconds]")
