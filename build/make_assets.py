"""Build the two profile images from the portrait photo and the code in javier_sanz.py.

    python -I build/make_assets.py <photo> <out_dir>

portrait.svg     the photo redrawn with the characters of javier_sanz.py. The code is a mask
                 over the photo's colours, so the lines flow sideways like a live editor while
                 the face stays where it is: he is made of code that keeps running.
contributions.svg  JAVIER SANZ written on a GitHub contribution calendar, in amber, the
                 squares lighting up week by week.

Both are self-contained: no script, no web font, no external reference, so GitHub serves
them through <img>. Motion is CSS only and stops under prefers-reduced-motion; without
animation support the finished frame is what shows.
"""
import base64
import re
import sys
from html import escape
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from mask import person_mask  # noqa: E402

HERE = Path(__file__).parent

# Palette "Ambar sobre editor"
CANVAS = "#0b0e14"     # card
HEADBAR = "#0f131b"    # editor tab bar
FRAME = "#1d2430"      # hairlines
DIM = (0x18, 0x21, 0x2b)  # code outside the person
GUTTER = "#3a4555"     # line numbers, 2.2:1, decorative only
MUTED = "#8b97a8"      # secondary text, 6.6:1 on CANVAS
AMBER = "#f5a524"      # the one accent
LEVELS = ["#161b22", "#3d2709", "#7a470d", "#c27413", "#f5a524"]  # contribution levels 0-4

MONO = "ui-monospace, 'Cascadia Mono', 'SFMono-Regular', Menlo, Consolas, 'Liberation Mono', monospace"
W = 880


def code_stream() -> str:
    text = (HERE / "javier_sanz.py").read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", text).strip() + " "


def lift(rgb: np.ndarray) -> np.ndarray:
    """Photo colours (float RGB 0-255, HxWx3) -> glyph colours on the dark canvas.

    Hue kept, lightness on a curve that separates brows, eyes and lips from the cheeks,
    with a floor so the dark suit still reads.
    """
    hls = cv2.cvtColor((rgb / 255).astype(np.float32), cv2.COLOR_RGB2HLS)
    hls[..., 1] = np.minimum(0.97, 0.20 + 0.80 * np.power(hls[..., 1], 1.35))
    hls[..., 2] = np.minimum(1.0, hls[..., 2] * 0.80)
    return cv2.cvtColor(hls, cv2.COLOR_HLS2RGB) * 255


def data_uri(arr_rgb_or_rgba: np.ndarray, fmt: str) -> str:
    if fmt == "jpg":
        ok, buf = cv2.imencode(".jpg", cv2.cvtColor(arr_rgb_or_rgba, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
        mime = "image/jpeg"
    else:
        ok, buf = cv2.imencode(".png", cv2.cvtColor(arr_rgb_or_rgba, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        mime = "image/png"
    assert ok
    return f"data:{mime};base64," + base64.b64encode(buf.tobytes()).decode()


def portrait(photo: Path) -> str:
    img = cv2.imdecode(np.fromfile(str(photo), np.uint8), cv2.IMREAD_COLOR)
    alpha = person_mask(img).astype(np.float32) / 255
    h, w = img.shape[:2]
    # Crop the empty studio space above the hair, keep the full width.
    top = int(h * 0.035)
    img, alpha = img[top:], alpha[top:]
    h = img.shape[0]
    # Studio white caught between the curls: above the collar nothing near-white is him.
    near_white = (img.min(axis=2) > 205) & (np.ptp(img, axis=2) < 40)
    above_collar = np.arange(h)[:, None] < int(h * 0.66)
    alpha = np.where(near_white & above_collar, 0.0, alpha).astype(np.float32)

    # Local contrast on lightness only, so the features survive the drop to ~90 rows.
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    lab[..., 0] = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(8, 8)).apply(lab[..., 0])
    rgb = cv2.cvtColor(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR), cv2.COLOR_BGR2RGB).astype(np.float32)

    pad, gutter, head = 18, 44, 40
    cw, lh, fs = 4.8, 8.6, 8
    cols = int((W - 2 * pad - gutter) // cw)
    rows = int(round(cols * cw / lh * h / w))
    field_w, field_h = cols * cw, rows * lh
    x0, y0 = pad + gutter, pad + head + 2
    H = int(y0 + field_h + pad + 6)

    # Colour plate at 3 px per glyph column: what the code is painted with.
    pw, ph = cols * 3, int(round(field_h / field_w * cols * 3))
    p_rgb = cv2.resize(rgb * alpha[..., None], (pw, ph), interpolation=cv2.INTER_AREA)
    p_a = cv2.resize(alpha, (pw, ph), interpolation=cv2.INTER_AREA)
    with np.errstate(invalid="ignore", divide="ignore"):
        p_rgb = np.nan_to_num(p_rgb / p_a[..., None])
    glyph = lift(p_rgb)
    # Rim light: an amber line on the silhouette, so the dark suit and the curls read.
    solid = (p_a > 0.45).astype(np.uint8)
    rim = cv2.GaussianBlur((solid - cv2.erode(solid, np.ones((5, 5), np.uint8))).astype(np.float32), (5, 5), 0)
    amber = np.array([0xF5, 0xA5, 0x24], np.float32)
    glyph = glyph * (1 - 0.6 * rim[..., None]) + amber * 0.6 * rim[..., None]
    a3 = np.clip(p_a, 0, 1)[..., None]
    plate = glyph * a3 + np.array(DIM, np.float32) * (1 - a3)
    plate_uri = data_uri(np.clip(plate, 0, 255).astype(np.uint8), "jpg")

    # Backing light: the same colours, soft and faint, under the code, so the face reads
    # at a glance while every sharp mark is still a character.
    bw, bh = cols, rows * 2
    b_rgb = cv2.resize(glyph, (bw, bh), interpolation=cv2.INTER_AREA)
    b_a = cv2.resize(p_a, (bw, bh), interpolation=cv2.INTER_AREA)
    back = np.dstack([np.clip(b_rgb, 0, 255), np.clip(b_a * 255, 0, 255)]).astype(np.uint8)
    back_uri = data_uri(back, "png")

    stream = code_stream()
    code_rows, nums = [], []
    for y in range(rows):
        start = (y * cols * 7) % len(stream)  # each row its own stretch of the file
        line = (stream * 3)[start:start + cols]
        by = y0 + (y + 1) * lh - 2.3
        # Twice the line, so sliding one field width loops without a seam.
        code_rows.append(f'<text x="{x0}" y="{by:.1f}" textLength="{2 * field_w:.0f}">{escape(line + line)}</text>')
        nums.append(f'<text x="{x0 - 14}" y="{by:.1f}">{y + 1}</text>')

    reveal = field_h + 40
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Retrato de Javier Sanz hecho con el codigo de javier_sanz.py, que fluye a traves de la imagen">
<title>Javier Sanz, retrato en codigo</title>
<defs>
  <linearGradient id="fade" x1="0" x2="0" y1="0" y2="1">
    <stop offset="0" stop-color="#fff"/><stop offset=".97" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="beam" x1="0" x2="1" y1="0" y2="0">
    <stop offset="0" stop-color="{AMBER}" stop-opacity="0"/><stop offset=".5" stop-color="{AMBER}"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="edges" x1="0" x2="1" y1="0" y2="0">
    <stop offset="0" stop-color="#000"/><stop offset=".025" stop-color="#fff"/><stop offset=".975" stop-color="#fff"/><stop offset="1" stop-color="#000"/>
  </linearGradient>
  <radialGradient id="halo" cx="50%" cy="40%" r="60%">
    <stop offset="0" stop-color="{AMBER}" stop-opacity=".06"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/>
  </radialGradient>
  <filter id="soft" x="-2%" y="-2%" width="104%" height="104%"><feGaussianBlur stdDeviation="1.4"/></filter>
  <filter id="glow" x="-3%" y="-3%" width="106%" height="106%">
    <feGaussianBlur stdDeviation="1.5" result="b"/>
    <feColorMatrix in="b" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 .5 0" result="bb"/>
    <feMerge><feMergeNode in="bb"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <mask id="code" maskUnits="userSpaceOnUse" x="{x0}" y="{y0}" width="{field_w:.0f}" height="{field_h:.0f}">
    <rect x="{x0}" y="{y0}" width="{field_w:.0f}" height="{field_h:.0f}" fill="#000"/>
    <g class="flow" fill="#fff">{"".join(code_rows)}</g>
  </mask>
  <mask id="reveal" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">
    <rect class="sweep" x="0" y="{y0 - 20}" width="{W}" height="{reveal}" fill="url(#fade)"/>
  </mask>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<style>
  text {{ font-family: {MONO}; font-size: {fs}px; white-space: pre; }}
  .flow text {{ font-weight: 600; }}
  .num text {{ fill: {GUTTER}; text-anchor: end; font-size: 7px; }}
  .tab {{ fill: {MUTED}; font-size: 12px; }}
  .flow {{ animation: flow 70s linear infinite; }}
  @keyframes flow {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-{field_w:.0f}px); }} }}
  .sweep {{ animation: sweep 2.6s cubic-bezier(.45,.05,.35,1) .3s both; }}
  @keyframes sweep {{ from {{ transform: translateY(-{reveal}px); }} to {{ transform: translateY(0); }} }}
  .beam {{ animation: beam 2.6s cubic-bezier(.45,.05,.35,1) .3s both; }}
  @keyframes beam {{ 0% {{ transform: translateY(0); opacity: 1; }} 92% {{ opacity: 1; }} 100% {{ transform: translateY({field_h + 20:.0f}px); opacity: 0; }} }}
  .caret {{ animation: blink 1.1s steps(1, end) 3s infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  @media (prefers-reduced-motion: reduce) {{ .flow, .sweep, .beam, .caret {{ animation: none; }} .beam {{ opacity: 0; }} }}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="{CANVAS}"/>
  <rect width="{W}" height="{H}" fill="url(#halo)"/>
  <rect width="{W}" height="{head}" fill="{HEADBAR}"/>
  <rect x="{pad}" y="{head - 2}" width="150" height="2" fill="{AMBER}"/>
  <circle cx="{pad + 10}" cy="{head / 2}" r="3.5" fill="{AMBER}"/>
  <text class="tab" x="{pad + 22}" y="{head / 2 + 4}">javier_sanz.py</text>
  <text class="tab" x="{W - pad}" y="{head / 2 + 4}" text-anchor="end" fill="{GUTTER}">Python</text>
  <rect y="{head}" width="{W}" height="1" fill="{FRAME}"/>
  <g class="num">{"".join(nums)}</g>
  <g mask="url(#reveal)">
    <image href="{back_uri}" x="{x0}" y="{y0}" width="{field_w:.0f}" height="{field_h:.0f}" preserveAspectRatio="none" opacity=".5" filter="url(#soft)"/>
    <g><image href="{plate_uri}" x="{x0}" y="{y0}" width="{field_w:.0f}" height="{field_h:.0f}" preserveAspectRatio="none" mask="url(#code)"/></g>
  </g>
  <rect class="beam" x="{x0 - 10}" y="{y0 - 1}" width="{field_w + 20:.0f}" height="2" fill="url(#beam)" opacity="0"/>
  <rect class="caret" x="{x0 + field_w + 3:.1f}" y="{y0 + field_h - lh + 1:.1f}" width="5" height="{lh - 1:.0f}" fill="{AMBER}"/>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="13.5" fill="none" stroke="{FRAME}"/>
</svg>
'''


# 5x7 letters, the size of one GitHub week column by seven weekdays.
FONT = {
    "J": ["  ###", "    #", "    #", "    #", "#   #", "#   #", " ### "],
    "A": [" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"],
    "V": ["#   #", "#   #", "#   #", "#   #", " # # ", " # # ", "  #  "],
    "I": ["###", " # ", " # ", " # ", " # ", " # ", "###"],
    "E": ["#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"],
    "R": ["#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"],
    "S": [" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "],
    "N": ["#   #", "##  #", "# # #", "#  ##", "#   #", "#   #", "#   #"],
    "Z": ["#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"],
    " ": ["  ", "  ", "  ", "  ", "  ", "  ", "  "],
}


def contributions(name: str = "JAVIER SANZ") -> str:
    glyph_cols: list[list[bool]] = []
    for i, ch in enumerate(name):
        g = FONT[ch]
        if i:
            glyph_cols.append([False] * 7)
        for c in range(len(g[0])):
            glyph_cols.append([g[r][c] == "#" for r in range(7)])
    margin = 3
    weeks = len(glyph_cols) + 2 * margin
    on = np.zeros((7, weeks), bool)
    for c, col in enumerate(glyph_cols):
        on[:, margin + c] = col

    # Levels: the letters at 3-4, a deterministic scatter of 0-2 around them, like a real year.
    rng = np.random.default_rng(1126)
    level = np.where(rng.random((7, weeks)) < 0.16, np.where(rng.random((7, weeks)) < 0.8, 1, 2), 0)
    level = np.where(on, 4, level)

    left, label_w = 40, 34
    pitch = (W - 2 * left - label_w) / weeks
    size = pitch * 0.8
    gx, gy = left + label_w, 64
    grid_h = 7 * pitch
    H = int(gy + grid_h + 96)

    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_labels = []
    for m in range(12):
        wk = int(round(m * weeks / 12))
        month_labels.append(f'<text x="{gx + wk * pitch:.1f}" y="{gy - 12}">{months[m]}</text>')
    day_labels = "".join(
        f'<text x="{gx - 10}" y="{gy + r * pitch + size * 0.82:.1f}" text-anchor="end">{d}</text>'
        for r, d in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )

    cells = []
    for c in range(weeks):
        sq = []
        for r in range(7):
            sq.append(f'<rect x="{gx + c * pitch:.1f}" y="{gy + r * pitch:.1f}" width="{size:.1f}" height="{size:.1f}" rx="2" class="l{level[r, c]}"/>')
        cells.append(f'<g class="wk" style="animation-delay:{0.25 + c * 0.028:.3f}s">{"".join(sq)}</g>')

    # The light that passes over the letters every few seconds.
    letter_rects = "".join(
        f'<rect x="{gx + c * pitch:.1f}" y="{gy + r * pitch:.1f}" width="{size:.1f}" height="{size:.1f}" rx="2"/>'
        for c in range(weeks) for r in range(7) if on[r, c]
    )

    legend_y = gy + grid_h + 22
    legend_x = W - left - 5 * pitch - 40
    legend = "".join(
        f'<rect x="{legend_x + i * pitch:.1f}" y="{legend_y - size + 2:.1f}" width="{size:.1f}" height="{size:.1f}" rx="2" fill="{LEVELS[i]}"/>'
        for i in range(5)
    )
    tag = "applied AI for business  ·  LLM systems  ·  agents  ·  evals"
    sub_y = legend_y + 42

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Javier Sanz, escrito en un calendario de contribuciones de GitHub">
<title>Javier Sanz</title>
<defs>
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" x2="120" y1="0" y2="0">
    <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff2d6" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <radialGradient id="halo" cx="50%" cy="42%" r="55%">
    <stop offset="0" stop-color="{AMBER}" stop-opacity=".09"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/>
  </radialGradient>
  <filter id="glow" x="-5%" y="-30%" width="110%" height="160%">
    <feGaussianBlur stdDeviation="4" result="b"/>
    <feColorMatrix in="b" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 .45 0" result="bb"/>
    <feMerge><feMergeNode in="bb"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <clipPath id="letters">{letter_rects}</clipPath>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<style>
  text {{ font-family: {MONO}; font-size: 12px; fill: {MUTED}; white-space: pre; }}
  .l0 {{ fill: {LEVELS[0]}; }} .l1 {{ fill: {LEVELS[1]}; }} .l2 {{ fill: {LEVELS[2]}; }} .l3 {{ fill: {LEVELS[3]}; }} .l4 {{ fill: {LEVELS[4]}; }}
  .lit {{ opacity: .55; animation: lit 1s ease-out {0.25 + weeks * 0.028:.2f}s both; }}
  @keyframes lit {{ from {{ opacity: 0; }} to {{ opacity: .55; }} }}
  .wk {{ animation: week .5s ease-out both; }}
  @keyframes week {{ from {{ opacity: .12; }} to {{ opacity: 1; }} }}
  .shine {{ animation: shine 6s cubic-bezier(.4,0,.6,1) 2.6s infinite; }}
  @keyframes shine {{ 0% {{ transform: translateX(-160px); }} 40%, 100% {{ transform: translateX({W + 40}px); }} }}
  .tag {{ font-size: 15px; }}
  .type {{ animation: type 1.8s steps({len(tag) + 2}, end) 2.2s both; }}
  @keyframes type {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
  @media (prefers-reduced-motion: reduce) {{ .wk, .lit, .shine, .type {{ animation: none; }} .shine {{ display: none; }} }}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="{CANVAS}"/>
  <rect width="{W}" height="{H}" fill="url(#halo)"/>
  {"".join(month_labels)}
  {day_labels}
  {"".join(cells)}
  <g class="lit"><g filter="url(#glow)" fill="{AMBER}">{letter_rects}</g></g>
  <g clip-path="url(#letters)"><rect class="shine" x="0" y="{gy - 4}" width="120" height="{grid_h + 8:.0f}" fill="url(#shine)"/></g>
  <text x="{legend_x - 10:.1f}" y="{legend_y}" text-anchor="end">Less</text>
  {legend}
  <text x="{legend_x + 5 * pitch + 6:.1f}" y="{legend_y}">More</text>
  <g transform="translate({W / 2} {sub_y:.0f})">
    <text class="tag type" text-anchor="middle"><tspan fill="{AMBER}">❯ </tspan>{escape(tag)}</text>
  </g>
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="13.5" fill="none" stroke="{FRAME}"/>
</svg>
'''


if __name__ == "__main__":
    photo, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    (out / "portrait.svg").write_text(portrait(photo), encoding="utf-8", newline="\n")
    (out / "contributions.svg").write_text(contributions(), encoding="utf-8", newline="\n")
    for f in ("portrait.svg", "contributions.svg"):
        print(f, (out / f).stat().st_size)
