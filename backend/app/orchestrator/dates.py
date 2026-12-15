"""Read a delivery date the way sellers write it: 'monday', 'tomorrow', '20 dec', '20/12'."""

import re
from datetime import date, timedelta

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
_WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "dozen": 12,
    "fifteen": 15, "twenty": 20, "thirty": 30, "fifty": 50, "hundred": 100,
}  # fmt: skip


def _weekday(word: str) -> int | None:
    for n, name in enumerate(WEEKDAYS):
        if len(word) >= 3 and name.startswith(word):
            return n
    return None


def _month(word: str) -> int | None:
    return MONTHS.index(word[:3]) + 1 if len(word) >= 3 and word[:3] in MONTHS else None


def _future(day: date, today: date) -> date:
    """A day/month without a year: this year, or next year if it has passed."""
    return day if day >= today else day.replace(year=day.year + 1)


def parse_date(text: str | None, today_iso: str) -> str | None:
    """ISO date (YYYY-MM-DD) for the delivery date written, or None. Never in the past."""
    if not text:
        return None
    today = date.fromisoformat(today_iso)
    t = text.lower().strip()

    iso = re.search(r"\b(20\d\d)-(\d{1,2})-(\d{1,2})\b", t)
    if iso:
        try:
            found = date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
        except ValueError:
            return None
        return found.isoformat() if found >= today else None

    t = re.sub(r"\b(\d{1,2})(st|nd|rd|th)\b", r"\1", t)  # "20th" -> "20"
    if "day after tomorrow" in t:
        return (today + timedelta(days=2)).isoformat()
    if re.search(r"\b(tomorrow|tmrw|tmr|kal)\b", t):
        return (today + timedelta(days=1)).isoformat()
    if re.search(r"\b(today|aaj)\b", t):
        return today.isoformat()
    in_days = re.search(r"\bin\s+(\d+|[a-z]+)\s+days?\b", t)
    if in_days:
        raw = in_days.group(1)
        n = int(raw) if raw.isdigit() else _WORD_NUMBERS.get(raw)
        if n is not None and 0 <= n <= 90:
            return (today + timedelta(days=n)).isoformat()
    if re.search(r"\bnext week\b", t):
        return (today + timedelta(days=7)).isoformat()

    numeric = re.search(r"\b(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?\b", t)
    if numeric:  # Indian order: day/month
        d, m, y = int(numeric.group(1)), int(numeric.group(2)), numeric.group(3)
        try:
            if y:
                year = int(y) + (2000 if len(y) == 2 else 0)
                found = date(year, m, d)
                return found.isoformat() if found >= today else None
            return _future(date(today.year, m, d), today).isoformat()
        except ValueError:
            return None

    words = re.findall(r"[a-z]+|\d+", t)
    for i, word in enumerate(words):
        month = _month(word)
        if month is None:
            continue
        before = words[i - 1] if i > 0 else ""
        after = words[i + 1] if i + 1 < len(words) else ""
        day_text = before if before.isdigit() else after if after.isdigit() else None
        if day_text:
            try:
                return _future(date(today.year, month, int(day_text)), today).isoformat()
            except ValueError:
                return None
    for word in words:
        wd = _weekday(word)
        if wd is not None:
            ahead = (wd - today.weekday()) % 7 or 7  # "monday" on a Monday = next Monday
            return (today + timedelta(days=ahead)).isoformat()
    return None


def parse_quantity(text: str | None) -> int | None:
    """'2', '2 jars', 'two', 'a dozen' -> a whole number of jars (1 to 10000)."""
    if not text:
        return None
    t = text.lower()
    number = re.search(r"\b(\d{1,5})\b", t)
    if number:
        n = int(number.group(1))
        return n if 1 <= n <= 10000 else None
    for word in re.findall(r"[a-z]+", t):
        if word in _WORD_NUMBERS:
            return _WORD_NUMBERS[word]
    return None
