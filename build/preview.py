"""Render the README images the way GitHub shows them (<img> in a 830 px column) to PNG.

    python -I build/preview.py <assets_dir> <out_dir> [--theme dark|light] [--at SECONDS]
"""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

THEMES = {"dark": ("#0d1117", "#e6edf3"), "light": ("#ffffff", "#1f2328")}

ap = argparse.ArgumentParser()
ap.add_argument("assets")
ap.add_argument("out")
ap.add_argument("--theme", default="dark")
ap.add_argument("--at", type=float, default=4.0)
ap.add_argument("--width", type=int, default=830)
ap.add_argument("--reduced", action="store_true")
ap.add_argument("--frames", type=float, nargs="*", default=[], help="also capture these seconds after load")
a = ap.parse_args()

assets, out = Path(a.assets).resolve(), Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)
bg, fg = THEMES[a.theme]
html = f"""<!doctype html><meta charset=utf-8><body style="margin:0;background:{bg};color:{fg};font:16px -apple-system,Segoe UI,sans-serif">
<div style="width:{a.width}px;padding:24px">
<p align=center><img src="{(assets / 'contributions.svg').as_uri()}" width="100%"></p>
<p align=center><img src="{(assets / 'portrait.svg').as_uri()}" width="100%"></p>
</div>"""
page_file = out / "preview.html"
page_file.write_text(html, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": a.width + 48, "height": 900}, device_scale_factor=2,
                        reduced_motion="reduce" if a.reduced else "no-preference")
    pg = ctx.new_page()
    pg.goto(page_file.as_uri(), wait_until="commit" if a.frames else "load")
    if a.frames:
        t = 0.0
        for at in a.frames:
            pg.wait_for_timeout(int((at - t) * 1000))
            t = at
            pg.screenshot(path=str(out / f"frame-{at:g}s.png"), full_page=True)
    pg.wait_for_timeout(int(max(0.0, a.at - (a.frames[-1] if a.frames else 0)) * 1000))
    name = f"preview-{a.theme}-{a.width}{'-reduced' if a.reduced else ''}-{a.at:g}s.png"
    pg.screenshot(path=str(out / name), full_page=True)
    b.close()
print(out / name)
