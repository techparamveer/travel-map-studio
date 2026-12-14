"""Decode and check either travel export without loading the renderer."""

import json
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np

if __package__:
    from .timeline import FPS, LEN, LOOP
else:
    from timeline import FPS, LEN, LOOP


REFERENCE = Path(__file__).with_name("newref.mp4")
SAMPLE_RATE = 44_100
WIDTH, HEIGHT = 1080, 1920
PICTURE_HEIGHT = WIDTH * 3 // 4
TOP = (HEIGHT - PICTURE_HEIGHT) // 2
BOTTOM = TOP + PICTURE_HEIGHT
SAMPLE_WIDTH = 128


class VerificationError(ValueError):
    """The file could not be measured or does not match the requested cut."""


def _require(condition, message):
    if not condition:
        raise VerificationError(message)


def _run(*args):
    try:
        return subprocess.run(args, check=True, capture_output=True).stdout
    except subprocess.CalledProcessError as exc:
        raise VerificationError(f"{args[0]} failed: {exc.stderr.decode(errors='replace').strip()}") from exc
    except OSError as exc:
        raise VerificationError(f"Could not run {args[0]}: {exc}") from exc


def _decode(path, stream, *options):
    return _run("ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", str(path),
                "-map", f"0:{stream}:0", *options, "pipe:1")


def _metadata(streams, full):
    by_type = {s["codec_type"]: s for s in streams}
    _require(len(streams) == 2 and set(by_type) == {"video", "audio"},
             "Expected one video and one audio stream")
    video, audio = by_type["video"], by_type["audio"]
    dimensions = video["width"], video["height"]
    _require(dimensions == (WIDTH, HEIGHT) and video.get("sample_aspect_ratio", "1:1") == "1:1",
             f"Expected {WIDTH}x{HEIGHT} square pixels, got {dimensions}")
    fps = Fraction(video["avg_frame_rate"])
    _require(fps == FPS and Fraction(video["r_frame_rate"]) == FPS, f"Expected {FPS} fps, got {fps}")
    length = LEN + (LOOP if full else 0)
    count = round(length * FPS)
    _require(int(video["nb_frames"]) == count, f"Expected {count} frames, got {video['nb_frames']}")
    _require(audio["codec_name"] == "aac" and int(audio["sample_rate"]) == SAMPLE_RATE
             and audio["channels"] == 2, "Expected 44.1 kHz stereo AAC")
    vs, aus = float(video["duration"]), float(audio["duration"])
    _require(abs(vs - count / FPS) < .001, f"Wrong video duration {vs}s for {count} frames")
    _require(abs(aus - length) < .001 and abs(vs - aus) <= .5 / FPS,
             f"Wrong A/V durations: video {vs}s, audio {aus}s, target {length:.6f}s")
    _require(max(abs(float(s["start_time"])) for s in streams) < .001,
             "Both video and audio must start at zero")
    return dict(width=WIDTH, height=HEIGHT, fps=float(fps), frames=count,
                video_seconds=vs, audio_seconds=aus)


def _pictures(frames):
    # Each row keeps its original vertical coordinate. Horizontal averaging
    # suppresses single-pixel compression noise without hiding matte movement.
    row_means = np.empty((len(frames), HEIGHT), dtype=np.float32)
    grain_std, max_change = [], 0.
    min_std = float("inf")
    previous = None
    for index, frame in enumerate(frames):
        row_means[index] = frame.mean(axis=1)
        contrast = float(frame[TOP:BOTTOM].std())
        _require(contrast > 5, f"Blank or low-contrast picture at frame {index} (std {contrast:.2f})")
        min_std = min(min_std, contrast)
        # Ignore codec bleed at the two picture edges.
        matte = np.stack((frame[:TOP-8:2], frame[BOTTOM+8::2])).astype(np.float32)
        grain_std.append(matte.std(axis=(1, 2)))
        if previous is not None:
            change = np.abs(matte - previous).mean(axis=(1, 2))
            max_change = max(max_change, float(change.max()))
        previous = matte

    # In these edits both bars are a single textured still. Each active row
    # changes substantially over the whole cut, including the two boundary rows.
    moving = np.flatnonzero(row_means.std(axis=0) > 4.)
    _require(moving.size, "No changing picture detected")
    bounds = [int(moving[0]), int(moving[-1]) + 1]
    _require(bounds == [TOP, BOTTOM], f"Expected a 4:3 window at rows [{TOP}, {BOTTOM}), got {bounds}")
    grain = np.mean(grain_std, axis=0)
    _require(np.all(grain > .5), f"Missing matte grain (top/bottom std {grain})")
    _require(max_change < 1.5, f"Matte grain moves by up to {max_change:.2f} luma levels per frame")
    return dict(active_rows=bounds, min_picture_std=min_std, grain_std=float(grain.mean()),
                max_grain_change=max_change)


def _video(path, count):
    # Decode one extra frame if present to detect a false container frame count.
    raw = _decode(path, "v", "-vf", f"scale={SAMPLE_WIDTH}:{HEIGHT}:flags=area,format=gray",
                  "-fps_mode", "passthrough", "-frames:v", str(count+1), "-f", "rawvideo")
    stride = SAMPLE_WIDTH * HEIGHT
    _require(len(raw) == count * stride,
             f"Expected {count} decoded frames, received {len(raw)/stride:.3f}")
    return _pictures(np.frombuffer(raw, np.uint8).reshape(count, HEIGHT, SAMPLE_WIDTH))


def _pcm(path):
    raw = _decode(path, "a", "-f", "s16le")
    _require(len(raw) % 4 == 0, f"Incomplete stereo sample in {path}")
    return np.frombuffer(raw, "<i2").reshape(-1, 2)


def _compare(name, expected, actual):
    # AAC encoding changes samples. Check both waveform agreement and level.
    left, right = expected.astype(float).ravel(), actual.astype(float).ravel()
    _require(left.std() > 0 and right.std() > 0, f"Silent {name} audio")
    correlation = float(np.corrcoef(left, right)[0, 1])
    error = np.sqrt(np.mean((left - right)**2) / np.mean(left**2))
    _require(correlation > .98 and error < .15,
             f"Wrong {name} audio: correlation {correlation:.5f}, relative error {error:.5f}")
    return correlation


def _repeat_audio(reference, actual):
    offset = round(LOOP * SAMPLE_RATE)
    expected_count = len(reference) + offset
    _require(len(actual) == expected_count,
             f"Expected {expected_count} decoded stereo samples, got {len(actual)}")
    # Compare the two untouched sections directly to the source. The overlap
    # begins 8 ms into the repeat and finishes at 61 ms.
    start, end = int(.008 * SAMPLE_RATE), int(.061 * SAMPLE_RATE)
    incoming = np.sin(np.linspace(0., np.pi/2, end-start))[:, None]**2
    outgoing = reference[offset+start:offset+end]
    target = (1.-incoming)*outgoing + incoming*reference[start:end]
    return {
        "first": _compare("first section", reference[:offset+start], actual[:offset+start]),
        "join": _compare("crossfade", target, actual[offset+start:offset+end]),
        "repeat": _compare("repeat", reference[end:], actual[offset+end:]),
    }


def _audio_hash(path):
    return _decode(path, "a", "-c:a", "copy", "-f", "hash", "-hash", "sha256").decode().strip()


def _audio(path, full):
    reference = _pcm(REFERENCE)
    _require(len(reference) == round(LEN * SAMPLE_RATE), "Unexpected reference audio length")
    actual = _pcm(path)
    if full:
        return {"audio_correlations": _repeat_audio(reference, actual)}
    signature = _audio_hash(path)
    _require(signature == _audio_hash(REFERENCE), "Reel AAC bitstream differs from reference")
    _require(np.array_equal(actual, reference), "Reel decoded audio differs from reference")
    return {"audio_sha256": signature.removeprefix("SHA256=")}


def verify_export(path, full: bool) -> dict:
    """Return JSON-compatible measurements, raising VerificationError on any failed check."""
    path = Path(path).resolve()
    try:
        info = json.loads(_run("ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)))
        metrics = _metadata(info["streams"], full)
        audio = _audio(path, full)
        video = _video(path, metrics["frames"])
    except VerificationError as exc:
        raise VerificationError(f"{path.name}: {exc}") from exc
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        raise VerificationError(f"{path.name}: malformed stream data ({exc})") from exc
    return {"path": str(path), "full": full, **metrics, **audio, **video}
