#!/usr/bin/env python3
"""Erzeugt App-Symbole (PWA) und das Logo ohne Rand aus dem Originallogo, ohne Farben oder Formen zu ändern.

Aus VAMIREO.recruiting übernommen. Nur nötig, wenn sich assets/branding/logo.webp ändert.
Aufruf: python3 scripts/make-app-icons.py   (benötigt Pillow)
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/branding/logo.webp"
TARGET = ROOT / "frontend/public/app/icons"
WIDE = ROOT / "assets/branding/logo-wide.webp"
THRESHOLD = 700  # Summe R+G+B; darüber gilt ein Pixel als Hintergrund


def mark_box(im: Image.Image) -> tuple[int, int, int, int]:
    """Erster zusammenhängender Block nicht-weißer Spalten von links: die Bildmarke „V“."""
    px = im.load()
    w, h = im.size
    ink = [x for x in range(w) if any(sum(px[x, y]) < THRESHOLD for y in range(h))]
    x0 = x1 = ink[0]
    for x in ink[1:]:
        if x != x1 + 1:
            break
        x1 = x
    rows = [y for y in range(h) if any(sum(px[x, y]) < THRESHOLD for x in range(x0, x1 + 1))]
    return x0, rows[0], x1 + 1, rows[-1] + 1


def icon(mark: Image.Image, size: int, fill: float) -> Image.Image:
    canvas = Image.new("RGB", (size, size), "white")
    scale = fill * size / max(mark.size)
    resized = mark.resize((round(mark.width * scale), round(mark.height * scale)), Image.Resampling.LANCZOS)
    canvas.paste(resized, ((size - resized.width) // 2, (size - resized.height) // 2))
    return canvas


def without_margin(im: Image.Image, padding: int = 24, width: int = 640) -> Image.Image:
    """Nur der leere Rand entfällt, damit das Logo in der Kopfzeile lesbar groß ist."""
    ink = im.convert("L").point(lambda v: 255 if v < THRESHOLD // 3 else 0).getbbox()
    left, top, right, bottom = ink
    wide = im.crop((left - padding, top - padding, right + padding, bottom + padding))
    return wide.resize((width, round(wide.height * width / wide.width)), Image.Resampling.LANCZOS)


def main() -> None:
    im = Image.open(SOURCE).convert("RGB")
    without_margin(im).save(WIDE, quality=92, method=6)
    print("erzeugt:", WIDE.relative_to(ROOT))
    left, top, right, bottom = mark_box(im)
    mark = im.crop((left - 4, top - 4, right + 4, bottom + 4))
    TARGET.mkdir(parents=True, exist_ok=True)
    for name, (size, fill) in {
        "icon-192.png": (192, 0.78),
        "icon-512.png": (512, 0.78),
        # „maskable“: Android schneidet bis zu 20 % am Rand ab
        "icon-maskable-512.png": (512, 0.56),
        "apple-touch-icon.png": (180, 0.72),
        "favicon-32.png": (32, 0.92),
    }.items():
        icon(mark, size, fill).save(TARGET / name, optimize=True)
        print("erzeugt:", TARGET.relative_to(ROOT) / name)


if __name__ == "__main__":
    main()
