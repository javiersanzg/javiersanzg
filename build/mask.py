"""Separate the person from the white studio background of the source photo.

The background is near-white and touches the top, left and right borders; the shirt is
white too but is enclosed by the suit, so a flood fill from those three borders only
takes the background. Writes a soft alpha mask next to the given output path.
"""
import sys
from pathlib import Path

import cv2
import numpy as np


def person_mask(img_bgr: np.ndarray) -> np.ndarray:
    h, w = img_bgr.shape[:2]
    rgb = img_bgr.astype(np.int16)
    mn = rgb.min(axis=2)
    spread = rgb.max(axis=2) - mn
    bg_like = ((mn > 228) & (spread < 18)).astype(np.uint8)
    # Seal hair gaps a little so the fill does not leak into skin highlights.
    bg_like = cv2.morphologyEx(bg_like, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, labels = cv2.connectedComponents(bg_like, connectivity=4)
    border = set(np.unique(labels[0, :])) | set(np.unique(labels[:, 0])) | set(np.unique(labels[:, -1]))
    border.discard(0)
    bg = np.isin(labels, list(border))
    person = (~bg).astype(np.uint8) * 255
    # Fill holes inside the person (skin highlights, shirt).
    cnts, _ = cv2.findContours(person, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    big = max(cnts, key=cv2.contourArea)
    solid = np.zeros_like(person)
    cv2.drawContours(solid, [big], -1, 255, thickness=cv2.FILLED)
    # Keep the curly outline of the hair: solid body, but hair gaps that are real background stay out.
    person = np.where(bg, 0, solid).astype(np.uint8)
    return cv2.GaussianBlur(person, (5, 5), 0)


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    img = cv2.imdecode(np.fromfile(str(src), np.uint8), cv2.IMREAD_COLOR)
    m = person_mask(img)
    cv2.imencode(".png", m)[1].tofile(str(out))
    print(img.shape, round(float((m > 127).mean()), 3))
