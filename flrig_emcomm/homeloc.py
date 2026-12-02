"""Home location and going portable.

settings["home_lat"/"home_lon"/"home_label"] is the place distances are measured from
right now. settings["saved_home"] is the user's real home; while portable the two differ
and "Back to home" puts the saved home back. "recent_places" keeps the last few places.
"home_set" is False until the user has given a location (then the reminder strip hides).
"""
from .geo import DEFAULT_HOME, latlon_to_grid

MAX_RECENT = 5


def ensure(st):
    """Fill in the location settings for lists saved before 1.20."""
    if not isinstance(st.get("saved_home"), dict):
        st["saved_home"] = {"lat": st["home_lat"], "lon": st["home_lon"], "label": st["home_label"]}
    if not isinstance(st.get("recent_places"), list):
        st["recent_places"] = []


def _same(a_lat, a_lon, b_lat, b_lon):
    return abs(a_lat - b_lat) < 1e-4 and abs(a_lon - b_lon) < 1e-4


def is_portable(st):
    h = st["saved_home"]
    return not _same(st["home_lat"], st["home_lon"], h["lat"], h["lon"])


def use_location(st, lat, lon, label, make_home=False):
    """Measure distances from here. make_home=True also makes it the saved home."""
    label = (label or "").strip() or latlon_to_grid(lat, lon)
    st["home_lat"], st["home_lon"], st["home_label"] = lat, lon, label
    if make_home:
        st["saved_home"] = {"lat": lat, "lon": lon, "label": label}
    st["home_set"] = True
    place = {"lat": lat, "lon": lon, "label": label}
    st["recent_places"] = [place] + [p for p in st["recent_places"]
                                     if not _same(p["lat"], p["lon"], lat, lon)][:MAX_RECENT - 1]


def back_home(st):
    h = st["saved_home"]
    st["home_lat"], st["home_lon"], st["home_label"] = h["lat"], h["lon"], h["label"]


def chip_text(st):
    """'Home: FM05 · Raleigh, NC' or 'Portable: DM58 · Moab, UT'."""
    grid = latlon_to_grid(st["home_lat"], st["home_lon"])
    label = st["home_label"]
    word = "Portable" if is_portable(st) else "Home"
    if not st.get("home_set", True):
        word = "Home (not set)"
    shown = grid if label.upper() == grid else f"{grid} · {label}"
    return f"{word}: {shown}"


def default_is_in_use(st):
    return _same(st["home_lat"], st["home_lon"], DEFAULT_HOME[0], DEFAULT_HOME[1])
