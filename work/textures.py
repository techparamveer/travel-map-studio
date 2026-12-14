"""Prepare the six map textures in the exact binding order of globe.metal."""
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import hashlib
import json
from pathlib import Path
import struct
import tempfile

import cv2
import numpy as np
import shapefile

if __package__:
    from .cloud import cloud_layer
else:
    from cloud import cloud_layer

ROOT = Path(__file__).resolve().parent
HEADER = struct.Struct("<iii")


def _read(source, flag=cv2.IMREAD_COLOR):
    image = cv2.imread(str(source), flag)
    if image is None:
        raise ValueError(f"Cannot decode map source {source}")
    return image


def _world(maps):
    day = _read(maps / "day.jpg", cv2.IMREAD_REDUCED_COLOR_2)
    night = _read(maps / "night.jpg", cv2.IMREAD_GRAYSCALE)
    rgba = cv2.cvtColor(day, cv2.COLOR_BGR2RGBA)
    rgba[:, :, 3] = cv2.resize(night, (10800, 5400), interpolation=cv2.INTER_AREA)
    return rgba


def _region(maps, x0, x1, y0, y1):
    # The 500 m tiles cover 90 degrees apiece at 240 pixels per degree.
    pic = np.zeros(((y1-y0)*240, (x1-x0)*240, 4), np.uint8)
    for side, offset in [("B1", -90), ("C1", 0)]:
        left, right = max(x0, offset), min(x1, offset+90)
        if right <= left:
            continue
        reg = np.s_[(90-y1)*240:(90-y0)*240, (left-offset)*240:(right-offset)*240]
        data = pic[:, (left-x0)*240:(right-x0)*240]
        data[:, :, :3] = _read(maps / f"{side}.jpg")[reg][:, :, ::-1]
        data[:, :, 3] = _read(maps / f"N{side}.jpg", cv2.IMREAD_GRAYSCALE)[reg]
    return pic


def _borders(maps):
    image = np.zeros((6400, 15360), np.uint8)
    with shapefile.Reader(str(maps / "ne_10m_admin_0_countries.shp")) as shp:
        for shape in shp.iterShapes(bbox=(-92, 20, 36, 73)):
            pts = (np.array(shape.points) - [-92, 73]) * [120, -120]
            paths = np.split(np.rint(pts).astype(np.int32), list(shape.parts)[1:])
            cv2.polylines(image, paths, True, 255, 1, cv2.LINE_AA)
    return image


@dataclass(frozen=True)
class Layer:
    name: str
    layout: tuple[int, int, int]
    sources: tuple[str, ...]
    build: object


LAYERS = (
    Layer("world", (10800, 5400, 4), ("day.jpg", "night.jpg"), _world),
    Layer("europe", (12000, 9600, 4), ("B1.jpg", "C1.jpg", "NB1.jpg", "NC1.jpg"),
          lambda maps: _region(maps, -18, 32, 29, 69)),
    Layer("america", (9840, 9600, 4), ("B1.jpg", "NB1.jpg"),
          lambda maps: _region(maps, -90, -49, 23, 63)),
    Layer("clouds", (8192, 4096, 1), ("clouds2.jpg",), lambda maps: cloud_layer(maps / "clouds2.jpg")),
    Layer("bathy", (10800, 5400, 1), ("bathy.jpg",),
          lambda maps: cv2.cvtColor(_read(maps / "bathy.jpg", cv2.IMREAD_REDUCED_COLOR_2), cv2.COLOR_BGR2GRAY)),
    Layer("borders", (15360, 6400, 1), tuple("ne_10m_admin_0_countries." + ext
                                             for ext in ("dbf", "shp", "shx")), _borders),
)


@contextmanager
def build_lock(cache):
    cache.mkdir(parents=True, exist_ok=True)
    with (cache / ".build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


@contextmanager
def staged(path):
    """Swap a completed file into place, keeping a working copy on failure."""
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=path.suffix, delete=False) as tmp:
        candidate = Path(tmp.name)
    try:
        yield candidate
        candidate.replace(path)
    finally:
        candidate.unlink(missing_ok=True)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _write(path, layer, maps):
    image = layer.build(maps)
    w, h, c = layer.layout
    shape = (h, w, c) if c > 1 else (h, w)
    if image.dtype != np.uint8 or image.shape != shape:
        raise ValueError(f"Invalid {layer.name} texture: expected uint8 {shape}, got {image.dtype} {image.shape}")
    with staged(path) as candidate, candidate.open("wb") as out:
        out.write(HEADER.pack(w, h, c))
        image.tofile(out)


def _valid(path, layer, record):
    w, h, c = layer.layout
    if not path.is_file() or path.stat().st_size != HEADER.size + w*h*c:
        return False
    with path.open("rb") as file:
        if file.read(HEADER.size) != HEADER.pack(w, h, c):
            return False
    return record.get("digest") == digest(path)


def ensure_textures(root=ROOT):
    maps = root / "maps"
    cache = root / "art"
    manifest = cache / "cache.json"
    with build_lock(cache):
        try:
            previous = json.loads(manifest.read_text())
        except (FileNotFoundError, ValueError):
            previous = {}
        if not isinstance(previous, dict):
            previous = {}
        version = digest(Path(__file__)) + cv2.__version__
        inputs = {name: digest(maps / name) for layer in LAYERS for name in layer.sources}
        current = {}
        paths = []
        for layer in LAYERS:
            path = cache / (layer.name + ".bin")
            paths.append(path)
            signature = version + "".join(inputs[name] for name in layer.sources)
            if layer.name == "clouds":
                signature += digest(ROOT / "cloud.py")
            record = previous.get(layer.name)
            if not (isinstance(record, dict) and record.get("source") == signature
                    and _valid(path, layer, record)):
                _write(path, layer, maps)
                record = {"source": signature, "digest": digest(path)}
            current[layer.name] = record
        if previous != current:
            with staged(manifest) as tmp:
                tmp.write_text(json.dumps(current, indent=2) + "\n")
    return paths


if __name__ == "__main__":
    ensure_textures()
