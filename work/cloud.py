"""Build the cloud layer from the local Blue Marble composite."""
from pathlib import Path

import cv2
import numpy as np


def cloud_layer(source: Path) -> np.ndarray:
    image = cv2.imread(str(source), cv2.IMREAD_GRAYSCALE)
    if image is None or image.shape != (1024, 2048):
        raise ValueError(f"Expected a 2048×1024 cloud map at {source}")
    x = image.astype("float32") / 255.
    base = cv2.resize(x, (8192, 4096), interpolation=cv2.INTER_CUBIC)
    base = np.clip(base, 0, 1)
    noise = np.tile(x - cv2.GaussianBlur(x, (0, 0), 4), (4, 4))
    noise += .45 * np.tile(cv2.resize(x - cv2.GaussianBlur(x, (0, 0), 7), (1024, 512)), (8, 8))
    base *= 1. + .89 * noise
    return np.clip(base * 283, 0, 255).astype(np.uint8)


if __name__ == "__main__":
    from textures import ensure_textures
    ensure_textures()
