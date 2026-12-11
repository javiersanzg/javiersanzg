"""The profile picture: the photo, cut from the studio white, on the card's dark canvas
with the same amber rim as the portrait. Square, head and shoulders, centred.

    python -I build/make_avatar.py <photo> <out.png>

The output is a local file for the GitHub avatar setting; it is not kept in the repo.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from mask import person_mask  # noqa: E402

CANVAS = np.array([0x14, 0x0E, 0x0B], np.float32)  # #0b0e14 in BGR
AMBER = np.array([0x24, 0xA5, 0xF5], np.float32)    # #f5a524 in BGR

photo, out = Path(sys.argv[1]), Path(sys.argv[2])
img = cv2.imdecode(np.fromfile(str(photo), np.uint8), cv2.IMREAD_COLOR).astype(np.float32)
a = person_mask(img.astype(np.uint8)).astype(np.float32) / 255
h, w = a.shape
near_white = (img.min(axis=2) > 205) & (np.ptp(img, axis=2) < 40)
a = np.where(near_white & (np.arange(h)[:, None] < int(h * 0.66)), 0.0, a)
# Pull the edge in a little: the curls keep a fringe of studio white otherwise.
a = cv2.erode(a, np.ones((5, 5), np.uint8))
a = cv2.GaussianBlur(a, (5, 5), 0)

# Soft amber glow just outside the silhouette.
solid = (a > 0.5).astype(np.uint8)
ring = cv2.dilate(solid, np.ones((9, 9), np.uint8)) - solid
glow = cv2.GaussianBlur(ring.astype(np.float32), (31, 31), 0) * 0.55
bg = CANVAS[None, None, :] * (1 - glow[..., None]) + AMBER[None, None, :] * glow[..., None]

comp = img * a[..., None] + bg * (1 - a[..., None])
# Head and shoulders: a square from just above the hair to the knot of the tie.
side = int(w * 0.98)
x0 = (w - side) // 2
y0 = int(h * 0.0)
crop = comp[y0:y0 + side, x0:x0 + side]
crop = cv2.resize(crop, (920, 920), interpolation=cv2.INTER_AREA)
cv2.imencode(".png", np.clip(crop, 0, 255).astype(np.uint8))[1].tofile(str(out))
print(out, crop.shape)
