"""Photo order, map positions, lighting and the two 18 fps edit timelines."""

import json
import math
from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

if __package__:
    from .exclude import BLOCKED, REMOVED_STOP_PHOTOS
else:
    from exclude import BLOCKED, REMOVED_STOP_PHOTOS


FPS = 18
LOOP = 625985 / 44100  # Sample offset of the repeated musical phrase.
LEN = 14.348480725624

# Each row is one pullback in the 30 fps reference. The isolated change at
# source frame 427 is outside the sixteen complete six-step pullbacks.
_PULLBACKS = (
    (9, 14, 18, 22, 27, 31),
    (35, 40, 44, 48, 53, 57),
    (61, 66, 70, 74, 79, 83),
    (88, 92, 96, 101, 105, 109),
    (114, 118, 122, 127, 131, 135),
    (140, 144, 148, 153, 157, 161),
    (166, 170, 175, 179, 183, 188),
    (192, 196, 201, 205, 209, 214),
    (218, 222, 227, 231, 235, 240),
    (244, 248, 253, 257, 262, 266),
    (270, 275, 279, 283, 288, 292),
    (296, 301, 305, 309, 314, 318),
    (322, 327, 331, 335, 340, 344),
    (349, 353, 357, 362, 366, 370),
    (375, 379, 383, 388, 392, 396),
    (401, 405, 409, 414, 418, 422),
)

_ROOT = Path(__file__).resolve().parent
_ORIGINAL = _ROOT / "original"
_TRIPS = json.loads((_ROOT / "trips.json").read_text(encoding="utf-8"))
sizes = json.loads((_ORIGINAL / "sizes.json").read_text(encoding="utf-8"))
sizes.update({"7451": 4 / 3, "7424": 4 / 3})

# Both Dover shots use the departure time. The mountain image is a video still.
_TIME_SOURCE = {"7451": "7046", "7424": "7046", "mtn": "1712"}


def sun(t: datetime) -> tuple[float, float]:
    """Calculate subsolar longitude and declination in radians at a UTC time."""
    hour = t.hour + t.minute / 60 + t.second / 3600
    k = 2 * math.pi / 365 * (t.timetuple().tm_yday - 1 + (hour - 12) / 24)
    correction = 229.18 * (
        0.000075 + 0.001868 * math.cos(k) - 0.032077 * math.sin(k)
        - 0.014615 * math.cos(2 * k) - 0.040849 * math.sin(2 * k)
    )
    declination = (
        0.006918 - 0.399912 * math.cos(k) + 0.070257 * math.sin(k)
        - 0.006758 * math.cos(2 * k) + 0.000907 * math.sin(2 * k)
        - 0.002697 * math.cos(3 * k) + 0.00148 * math.sin(3 * k)
    )
    return math.radians(180 - 15 * hour - correction / 4), declination


def illumination(key: str) -> np.ndarray:
    source = _TIME_SOURCE.get(key, key)
    if key in BLOCKED or source in BLOCKED:
        raise ValueError(f"Excluded photo {key}")
    try:
        timestamp = datetime.fromisoformat(_TRIPS[source]["utc"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Missing or invalid UTC timestamp for {key}") from error
    return np.array(sun(timestamp))


@dataclass(frozen=True)
class Visit:
    name: str
    country: str
    photos: tuple[str, ...]
    xy: tuple[float, float]
    at: np.ndarray = field(init=False, compare=False, repr=False)

    def __post_init__(self):
        lon, lat = self.xy
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f"Invalid location for {self.name}")
        x, y = map(math.radians, self.xy)
        direction = np.array([math.cos(x) * math.cos(y), math.sin(x) * math.cos(y), math.sin(y)])
        direction.flags.writeable = False
        object.__setattr__(self, "at", direction)

    @property
    def caption(self) -> str:
        return f"{self.name}, {self.country}" if self.country else self.name


def _visit(name, country, photos, anchor=None):
    keys = tuple(photos.split())
    if isinstance(anchor, tuple):
        xy = anchor
    else:
        metadata = _TRIPS[anchor or keys[0]]
        xy = (metadata["lon"], metadata["lat"])
    return Visit(name, country, keys, xy)


# The short edit selects from this same ordered itinerary. The two New York
# visits deliberately have separate anchors on either side of Newark.
journey = (
    _visit("dover", "uk", "7451 7424", anchor=(1.315, 51.128)),
    _visit("ghent", "belgium", "7057"),
    _visit("amsterdam", "netherlands", "7173 7186 7202 7221 7227"),
    _visit("kranenburg", "germany", "7257"),
    _visit("macharen", "netherlands", "7288 7300"),
    _visit("south holland", "netherlands", "7345"),
    _visit("calais", "france", "7407"),
    _visit("new york", "usa", "7725 7733 7756", anchor="7733"),
    _visit("ancram", "usa", "7781 7865 7886 7905 7939"),
    _visit("newark", "usa", "8037 8033"),
    _visit("new york", "usa", "8084"),
    _visit("north atlantic", "", "8101"),
    _visit("geneva", "switzerland", "1662 1669"),
    _visit("lausanne", "switzerland", "1703 1706 mtn 1740 1764"),
)
_REEL = frozenset("7451 7424 7057 7173 7221 7227 7257 7288 7345 7407 7725 7886 7939 8033 8101 1662 mtn".split())


def _validate_assets(keys):
    selected = set(keys)
    excluded = (selected | set(sizes)) & BLOCKED
    if excluded:
        raise ValueError(f"Excluded photos in edit: {sorted(excluded)}")
    if len(keys) != 32 or len(selected) != len(keys):
        raise ValueError("The itinerary must contain 32 distinct photos")
    if selected != set(sizes):
        raise ValueError(f"Photo and aspect ratio manifests differ: {sorted(selected ^ set(sizes))}")
    if len(_REEL) != 17 or not _REEL <= selected:
        raise ValueError("The Reel must select 17 photos from the itinerary")
    for key in keys:
        ratio = sizes[key]
        if not isinstance(ratio, (float, int)) or not math.isfinite(ratio) or ratio <= 0:
            raise ValueError(f"Invalid aspect ratio for {key}")
        # Preserve the historical cue indices without requiring removed images.
        if key in REMOVED_STOP_PHOTOS:
            continue
        image = _ORIGINAL / f"{key}.jpg"
        if not image.is_file() or image.stat().st_size == 0:
            raise FileNotFoundError(f"Missing or empty photo: {image}")
        illumination(key)


class Timeline:
    """Frame-indexed photo cues for one or two musical phrases."""

    def __init__(self, full: bool):
        self.full = full
        self.name = "All Photos" if full else "Reel"
        sequence = [(i, key) for i, visit in enumerate(journey) for key in visit.photos]
        _validate_assets([key for _, key in sequence])
        if not full:
            sequence = [(i, key) for i, key in sequence if key in _REEL]
        self.pic = [key for _, key in sequence]
        self.sites = [i for i, _ in sequence]
        self.changes = [i for i in range(1, len(self.pic)) if self.sites[i - 1] != self.sites[i]]
        self.length = LEN + (LOOP if full else 0.0)
        self.N = round(self.length * FPS)
        self.steps = [[0]]
        self.exact = [0.0]
        # Round after adding the sample-accurate offset so the repeat cannot drift.
        for start in ((0.0, LOOP) if full else (0.0,)):
            for row in _PULLBACKS:
                times = [start + frame / 30 for frame in row]
                frames = [round(t * FPS) for t in times]
                if len(frames) != 6 or frames[0] <= self.steps[-1][-1] or frames[-1] >= self.N:
                    raise ValueError(f"Invalid pullback timing: {frames}")
                if any(a >= b for a, b in zip(frames, frames[1:])):
                    raise ValueError(f"Overlapping pullback steps: {frames}")
                self.steps.append(frames)
                self.exact.append(times[0])
        self.f = [row[0] for row in self.steps]
        # Only the long edit uses the last cue to pull back to the globe.
        if len(self.f) != len(self.pic) + int(full):
            raise ValueError(f"Photo count and music cues disagree for {self.name}")
        self.end = self.f[-1] if full else self.N + 10
        self.merge = self.end / FPS

    def idx(self, n: float) -> int:
        return min(len(self.pic) - 1, bisect_right(self.f, n) - 1)
