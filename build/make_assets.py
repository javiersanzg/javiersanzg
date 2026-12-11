"""Build the profile images from the code in javier_sanz.py.

    python -I build/make_assets.py <out_dir>

contributions.svg  JAVIER SANZ written on a GitHub contribution calendar, in amber, the
                   squares lighting up week by week.
terminal.svg       a terminal that types three commands against javier_sanz.py and prints
                   what they really print (each one is run at build time), on a loop, with
                   the file itself drifting by behind it.

Both are self-contained: no script, no web font, no external reference, so GitHub serves
them through <img>. Motion is CSS only and stops under prefers-reduced-motion; without
animation support the finished screen is what shows.
"""
import re
import shlex
import subprocess
import sys
from html import escape
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent

# Palette "Ambar sobre editor"
CANVAS = "#0b0e14"     # card
HEADBAR = "#0f131b"    # tab bar
FRAME = "#1d2430"      # hairlines
MUTED = "#8b97a8"      # secondary text, 6.6:1 on CANVAS
AMBER = "#f5a524"      # the one accent
INK = "#e6edf3"        # typed commands
OUT = "#b7c2d0"        # program output, 10:1 on CANVAS
STRING = "#9fd8a7"     # quoted strings
DRIFT = "#151c26"      # the code drifting behind the terminal
LEVELS = ["#161b22", "#3d2709", "#7a470d", "#c27413", "#f5a524"]  # contribution levels 0-4

MONO = "ui-monospace, 'Cascadia Mono', 'SFMono-Regular', Menlo, Consolas, 'Liberation Mono', monospace"
W = 880


def code_stream() -> str:
    text = (HERE / "javier_sanz.py").read_text(encoding="utf-8")
    return re.sub(r"\s+", " ", text).strip() + " "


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
    weeks = 72  # six weeks a month, so the month labels fall at even steps
    margin = (weeks - len(glyph_cols)) // 2
    on = np.zeros((7, weeks), bool)
    for c, col in enumerate(glyph_cols):
        on[:, margin + c] = col

    # Levels: the letters at 3-4, a deterministic scatter of 0-2 around them, like a real year.
    rng = np.random.default_rng(1126)
    level = np.where(rng.random((7, weeks)) < 0.16, np.where(rng.random((7, weeks)) < 0.8, 1, 2), 0)
    # No scatter touching a letter: the name keeps a clean edge.
    near = np.zeros_like(on)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            near |= np.roll(np.roll(on, dy, 0), dx, 1)
    level = np.where(near, 0, level)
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
        wk = m * weeks // 12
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


# The session the terminal plays. Every output line is captured by running the command
# for real at build time, so the card can never say what the code does not print.
SESSION = [
    "python javier_sanz.py",
    'python -c "from javier_sanz import JavierSanz; print(JavierSanz.focus)"',
    'python -c "import javier_sanz as j; print(j.JavierSanz.__doc__)"',
]


def run(cmd: str) -> list[str]:
    args = shlex.split(cmd)
    args[0] = sys.executable
    p = subprocess.run(args, cwd=HERE, capture_output=True, text=True, encoding="utf-8", check=True)
    return p.stdout.rstrip("\n").split("\n")


def paint_command(cmd: str) -> str:
    """The command with its quoted part in the string colour."""
    parts = re.split(r'("[^"]*")', cmd)
    return "".join(f'<tspan class="s">{escape(p)}</tspan>' if p.startswith('"') else escape(p) for p in parts)


def paint_output(line: str) -> str:
    """Key before ': ' in amber, quoted strings in the string colour."""
    if line.startswith("(") and "'" in line:
        return re.sub(r"('[^']*')", lambda m: f'<tspan class="s">{m.group(1)}</tspan>', escape(line, quote=False))
    if ": " in line and not line.startswith(" "):
        k, v = line.split(": ", 1)
        return f'<tspan class="k">{escape(k)}</tspan>: {escape(v)}'
    return escape(line)


def terminal() -> str:
    fs, lh, cw = 13.5, 25, 13.5 * 0.6
    head, pad, prompt_w = 40, 30, 2 * cw
    lines = []  # (kind, text, start, duration)
    t = 0.8
    for cmd in SESSION:
        typing = 0.75 + len(cmd) * 0.028
        lines.append(("cmd", cmd, t, typing))
        t += typing + 0.45
        for out in run(cmd):
            lines.append(("out", out, t, 0))
            t += 0.12
        lines.append(("gap", "", t, 0))
        t += 0.9
    lines.append(("end", "", t, 0))
    cycle = t + 6.5  # the finished screen stays a while before the loop starts again
    H = int(head + pad + len(lines) * lh + pad - 6)

    def pct(s: float) -> float:
        return round(100 * s / cycle, 3)

    css, body = [], []
    hold, gone = 96.0, 99.0
    for i, (kind, text, start, dur) in enumerate(lines):
        y = head + pad + i * lh + fs
        s0, s1 = pct(start), pct(start + dur)
        if kind == "cmd":
            n = len(text)
            css.append(
                f"@keyframes c{i} {{ 0%, {s0}% {{ opacity: 0; clip-path: inset(0 100% 0 0); animation-timing-function: steps(1, end); }} "
                f"{s0 + 0.01}% {{ opacity: 1; clip-path: inset(0 100% 0 0); animation-timing-function: steps({n}, end); }} "
                f"{s1}%, {hold}% {{ opacity: 1; clip-path: inset(0 0 0 0); }} {gone}%, 100% {{ opacity: 0; clip-path: inset(0 0 0 0); }} }}"
            )
            css.append(
                f"@keyframes p{i} {{ 0%, {s0}% {{ opacity: 0; }} {s0 + 0.01}%, {hold}% {{ opacity: 1; }} {gone}%, 100% {{ opacity: 0; }} }}"
            )
            # The caret rides the typing, one step per character, and leaves when the line is done.
            css.append(
                f"@keyframes k{i} {{ 0%, {s0}% {{ opacity: 0; transform: translateX(0); animation-timing-function: steps(1, end); }} "
                f"{s0 + 0.01}% {{ opacity: 1; transform: translateX(0); animation-timing-function: steps({n}, end); }} "
                f"{s1}% {{ opacity: 1; transform: translateX({n * cw:.1f}px); }} {pct(start + dur + 0.35)}%, 100% {{ opacity: 0; transform: translateX({n * cw:.1f}px); }} }}"
            )
            body.append(f'<text class="pr" x="{pad}" y="{y}" style="animation: p{i} {cycle:.2f}s linear infinite">❯</text>')
            body.append(f'<text class="cm" x="{pad + prompt_w:.1f}" y="{y}" textLength="{len(text) * cw:.1f}" style="animation: c{i} {cycle:.2f}s linear infinite">{paint_command(text)}</text>')
            body.append(f'<rect class="ct" x="{pad + prompt_w:.1f}" y="{y - fs + 1:.1f}" width="{cw:.1f}" height="{fs + 3:.1f}" style="animation: k{i} {cycle:.2f}s linear infinite"/>')
        elif kind == "out":
            css.append(f"@keyframes o{i} {{ 0%, {s0}% {{ opacity: 0; }} {pct(start + 0.12)}%, {hold}% {{ opacity: 1; }} {gone}%, 100% {{ opacity: 0; }} }}")
            body.append(f'<text class="ou" x="{pad}" y="{y}" style="animation: o{i} {cycle:.2f}s linear infinite">{paint_output(text)}</text>')
        elif kind == "end":
            css.append(f"@keyframes e{i} {{ 0%, {s0}% {{ opacity: 0; }} {s0 + 0.01}%, {hold}% {{ opacity: 1; }} {gone}%, 100% {{ opacity: 0; }} }}")
            body.append(f'<g style="animation: e{i} {cycle:.2f}s linear infinite"><text class="pr" x="{pad}" y="{y}">❯</text>'
                        f'<rect class="blink" x="{pad + prompt_w:.1f}" y="{y - fs + 1:.1f}" width="{cw:.1f}" height="{fs + 3:.1f}" fill="{AMBER}"/></g>')

    # Behind it, javier_sanz.py itself drifts by, barely there.
    stream = code_stream()
    bg_cw, bg_lh = 4.8, 8.6
    bg_cols = int(W // bg_cw) + 2
    bg_rows = int((H - head) // bg_lh) + 1
    drift = []
    for r in range(bg_rows):
        start = (r * bg_cols * 5) % len(stream)
        line = (stream * 3)[start:start + bg_cols]
        drift.append(f'<text x="0" y="{head + 6 + (r + 1) * bg_lh:.1f}" textLength="{2 * bg_cols * bg_cw:.0f}">{escape(line + line)}</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="A terminal that runs javier_sanz.py and prints what it really outputs">
<title>python javier_sanz.py</title>
<defs>
  <linearGradient id="veil" x1="0" x2="0" y1="0" y2="1">
    <stop offset="0" stop-color="{CANVAS}" stop-opacity=".35"/><stop offset="1" stop-color="{CANVAS}" stop-opacity=".85"/>
  </linearGradient>
  <radialGradient id="halo" cx="15%" cy="0%" r="70%">
    <stop offset="0" stop-color="{AMBER}" stop-opacity=".08"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<style>
  text {{ font-family: {MONO}; white-space: pre; }}
  .drift text {{ font-size: 8px; fill: {DRIFT}; }}
  .drift {{ animation: drift 90s linear infinite; }}
  @keyframes drift {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-{bg_cols * bg_cw:.0f}px); }} }}
  .pr, .cm, .ou {{ font-size: {fs}px; }}
  .pr {{ fill: {AMBER}; font-weight: 700; }}
  .cm {{ fill: {INK}; }}
  .ou {{ fill: {OUT}; }}
  .k {{ fill: #ffc46b; }}
  .s {{ fill: {STRING}; }}
  .ct {{ fill: {AMBER}; opacity: 0; }}
  .tab {{ font-size: 12px; fill: {MUTED}; }}
  .blink {{ animation: blink 1.05s steps(1, end) infinite; }}
  @keyframes blink {{ 50% {{ opacity: 0; }} }}
  {chr(10).join("  " + c for c in css)}
  @media (prefers-reduced-motion: reduce) {{ .drift, .blink, .pr, .cm, .ou, .ct, g {{ animation: none !important; }} }}
</style>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="{CANVAS}"/>
  <g class="drift">{"".join(drift)}</g>
  <rect y="{head}" width="{W}" height="{H - head}" fill="url(#veil)"/>
  <rect width="{W}" height="{H}" fill="url(#halo)"/>
  <rect width="{W}" height="{head}" fill="{HEADBAR}"/>
  <rect x="18" y="{head - 2}" width="132" height="2" fill="{AMBER}"/>
  <circle cx="28" cy="{head / 2}" r="3.5" fill="{AMBER}"/>
  <text class="tab" x="40" y="{head / 2 + 4}">~/javiersanzg</text>
  <rect y="{head}" width="{W}" height="1" fill="{FRAME}"/>
  {chr(10).join("  " + b for b in body)}
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="13.5" fill="none" stroke="{FRAME}"/>
</svg>
'''


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "contributions.svg").write_text(contributions(), encoding="utf-8", newline="\n")
    (out / "terminal.svg").write_text(terminal(), encoding="utf-8", newline="\n")
    for f in ("contributions.svg", "terminal.svg"):
        print(f, (out / f).stat().st_size)
