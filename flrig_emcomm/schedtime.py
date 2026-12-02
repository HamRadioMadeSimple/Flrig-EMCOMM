"""Show schedule times in the viewer's time zone.

Schedules are stored as typed (Eastern time unless a zone is written after the time) and
only converted for display: "Mon, Wed, Fri 10:00 PM EST" can show as "Mon, Wed, Fri
7:00 PM PST" or "Tue, Thu, Sat 03:00 UTC". Days move when a time crosses midnight.
Text that isn't a time ("Daily", "24/7", "When needed") is left alone.

Standard library only: US daylight time is worked out here, and the viewer's own zone
comes from the computer's clock (datetime.astimezone()), so Windows needs no tzdata.
"""
import re
from datetime import date, datetime, timedelta, timezone

TARGETS = (("local", "My time zone"), ("eastern", "Eastern (as stored)"), ("utc", "UTC"))

# Hours from UTC. "Standard / daylight" pairs follow US daylight time; ET etc. pick by date.
_US = {"E": -5, "C": -6, "M": -7, "P": -8, "AK": -9}
_ZONE_RE = r"(?:UTC|GMT|Z|AKST|AKDT|AKT|HST|[ECMP][SD]T|[ECMP]T)"

_DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
_DAY_RE = re.compile(r"\b(mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)(day|nesday|sday|urday|rsday)?(s)?\b\.?",
                     re.I)
_WORDS = {"weekdays": "Mon–Fri", "weekends": "Sat, Sun"}

# A time: 10:00 PM, 9:30pm, 9 PM, 21:00, 2200Z, 0300 UTC, 9 ish / 9-ish, then an optional zone.
_TIME_RE = re.compile(
    r"(?<![\d:/.])(?:"
    r"(?P<h>\d{1,2}):(?P<m>\d{2})(?:\s*(?P<ap1>[ap])\.?\s*m\.?\b)?"           # 10:00 PM / 21:00
    r"|(?P<h2>\d{1,2})\s*(?P<ap2>[ap])\.?\s*m\.?\b"                            # 9 PM
    r"|(?P<h3>\d{1,2})(?=\s*-?\s*ish\b)"                                       # 9 ish
    r"|(?P<hhmm>[0-2]\d[0-5]\d)(?=\s*(?:" + _ZONE_RE + r")\b)"                  # 2200Z / 0300 UTC
    r")(?P<ish>\s*-?\s*ish\b)?"
    r"(?:\s*(?P<zone>" + _ZONE_RE + r")\b)?"
    r"(?:\s*local(?:\s+time)?\b)?", re.I)   # "19:30 Local": the zone we add replaces it


def us_daylight(d):
    """US daylight time: 2nd Sunday in March to 1st Sunday in November."""
    start = date(d.year, 3, 8 + (6 - date(d.year, 3, 1).weekday()) % 7)
    end = date(d.year, 11, 1 + (6 - date(d.year, 11, 1).weekday()) % 7)
    return start <= d < end


def _zone_offset(zone, d):
    """Hours from UTC for a written zone (no zone = Eastern) on date d."""
    z = (zone or "ET").upper()
    if z in ("UTC", "GMT", "Z"):
        return 0
    if z == "HST":
        return -10
    region = z[:2] if z.startswith("AK") else z[0]
    base = _US[region]
    kind = z[len(region):]          # "ST", "DT" or "T"
    if kind == "DT":
        return base + 1
    if kind == "ST":
        return base
    return base + (1 if us_daylight(d) else 0)


def _target_zone(target, utc_dt):
    """(datetime in the target zone, label) for a UTC datetime."""
    if target == "utc":
        return utc_dt, "UTC"
    if target == "eastern":
        dst = us_daylight(utc_dt.date())
        return utc_dt + timedelta(hours=-4 if dst else -5), ("EDT" if dst else "EST")
    local = utc_dt.replace(tzinfo=timezone.utc).astimezone()
    name = local.tzname() or ""
    if " " in name:                 # Windows: "Pacific Standard Time" -> "PST"
        name = "".join(w[0] for w in name.split())
    return local.replace(tzinfo=None), name


def zone_label(target, today=None):
    """Short name of the zone times are shown in, for the column heading."""
    now = datetime.combine(today or date.today(), datetime.min.time()) + timedelta(hours=12)
    return _target_zone(target, now)[1]


def _parse(m):
    """(hour, minute, had AM/PM) from a time match, or None if it isn't a real time."""
    if m.group("hhmm"):
        h, mi, ap = int(m.group("hhmm")[:2]), int(m.group("hhmm")[2:]), None
    else:
        h = int(m.group("h") or m.group("h2") or m.group("h3"))
        mi = int(m.group("m") or 0)
        ap = (m.group("ap1") or m.group("ap2") or "").lower() or None
    if ap:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if ap == "p" else 0)
    if h > 23 or mi > 59:
        return None
    return h, mi, bool(ap)


def _fmt(dt, twelve):
    if twelve:
        return dt.strftime("%I:%M %p").lstrip("0")
    return dt.strftime("%H:%M")


def _drop_other_season(text, today):
    """'10:00 PM EDT / 9:00 PM EST' -> keep only the one in use today."""
    t = r"\d{1,2}(?::\d{2})?\s*(?:[ap]\.?\s*m\.?)?\s*"
    pair = re.compile(r"(?P<a>" + t + r"[ECMP](?P<sa>[SD])T)\b\s*/\s*(?P<b>" + t
                      + r"[ECMP](?P<sb>[SD])T)\b", re.I)
    dst = us_daylight(today)

    def pick(m):
        a_dst, b_dst = m.group("sa").upper() == "D", m.group("sb").upper() == "D"
        if a_dst == b_dst:
            return m.group(0)
        return m.group("a") if a_dst == dst else m.group("b")
    return pair.sub(pick, text)


def _shift_days(text, delta):
    if not delta:
        return text
    for word, days in _WORDS.items():
        text = re.sub(r"\b" + word + r"\b", days, text, flags=re.I)

    def shift(m):
        i = _DAYS.index(m.group(1).lower()[:3])
        new = _DAYS[(i + delta) % 7]
        full = m.group(2) is not None
        names = {"mon": "Monday", "tue": "Tuesday", "wed": "Wednesday", "thu": "Thursday",
                 "fri": "Friday", "sat": "Saturday", "sun": "Sunday"}
        out = (names[new] if full else new.capitalize()) + (m.group(3) or "")
        return out.upper() if m.group(0).isupper() and len(m.group(0)) > 1 else out
    return _DAY_RE.sub(shift, text)


_T = r"(?:\d{1,2}:\d{2}|[0-2]\d[0-5]\d|\d{1,2})"
_RANGE_RE = re.compile(r"(?<![\d:/.])(?P<a>" + _T + r")(?P<sep>\s*(?:\u2013|-|to)\s*)(?P<b>" + _T
                       + r")(?P<tail>\s*(?:[ap]\.?\s*m\.?)?(?:\s*(?:" + _ZONE_RE + r")\b)?)", re.I)


def _fill_ranges(text):
    """'9:00–9:30 PM EST': the first time borrows the second's AM/PM and zone, so both
    convert the same way ('0200–0230Z' and '13:30–14:00 UTC' too)."""
    def fill(m):
        tail = m.group("tail")
        if not tail.strip():
            return m.group(0)
        return m.group("a") + tail + m.group("sep") + m.group("b") + tail
    return _RANGE_RE.sub(fill, text)


def _compact_ranges(text):
    """'9:00 PM EST–9:30 PM EST' -> '9:00–9:30 PM EST' after converting."""
    return re.sub(r"(\d{1,2}:\d{2})((?: [AP]M)?)( [A-Z]{1,5})?(\s*(?:\u2013|-|to)\s*)(\d{1,2}:\d{2})\2\3",
                  lambda m: m.group(1) + m.group(4) + m.group(5) + m.group(2) + (m.group(3) or ""), text)


_EVERY_DAY = re.compile(r"\b(daily|nightly|every ?day|evenings|mornings|weekdays|weekends)\b", re.I)


def sort_key(text, target="local", today=None):
    """Order schedules by time: every-day nets first, then Monday to Sunday, each by
    the time shown (in the zone picked); text with no time goes last."""
    shown = convert(text or "", target, today)
    m = _TIME_RE.search(_fill_ranges(shown))
    t = _parse(m) if m else None
    minutes = t[0] * 60 + t[1] if t else 24 * 60
    d = _DAY_RE.search(shown)
    if _EVERY_DAY.search(shown) and not (d and d.start() < _EVERY_DAY.search(shown).start()):
        day = -1
    elif d:
        day = _DAYS.index(d.group(1).lower()[:3])
    else:
        day = -1 if t else 8
    return (day, minutes, shown.lower())


def convert(text, target="local", today=None):
    """Schedule text with its times shown in the target zone ('local', 'eastern' or
    'utc'). Anything that can't be read is returned unchanged."""
    if not text or target not in dict(TARGETS):
        return text
    today = today or date.today()
    out = []
    for part in re.split(r"(;\s*)", _drop_other_season(text, today)):
        if part.startswith(";"):
            out.append(part)
            continue
        deltas = set()

        def repl(m):
            t = _parse(m)
            if t is None:
                return m.group(0)
            h, mi, twelve = t
            src = datetime.combine(today, datetime.min.time()) + timedelta(hours=h, minutes=mi)
            utc = src - timedelta(hours=_zone_offset(m.group("zone"), today))
            dt, label = _target_zone(target, utc)
            deltas.add((dt.date() - today).days)
            return f"{_fmt(dt, twelve and target != 'utc')} {label}".strip()  # UTC: 24-hour
        new = _compact_ranges(_TIME_RE.sub(repl, _fill_ranges(part)))
        if len(deltas) == 1:          # every time moved the same way: move the days too
            new = _shift_days(new, deltas.pop())
        out.append(new)
    return "".join(out)
