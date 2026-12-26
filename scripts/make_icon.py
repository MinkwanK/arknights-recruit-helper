"""Convert the pixel-art cat image into a transparent PNG/ICO with an Originium diamond pixel badge."""

from __future__ import annotations

import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

# 11x13 crisp pixel-art Originium diamond (◆) badge with gold + cyan crystal facets
# Legend:
#   '.' = transparent
#   'K' = dark outline (#10141C)
#   'G' = bright gold highlight (#FFE066)
#   'A' = rich amber/gold (#F59E0B)
#   'D' = deep gold shade (#B45309)
#   'C' = bright cyan facet (#38BDF8)
#   'B' = deep cyan shade (#0284C7)
#   'W' = white sparkle (#FFFFFF)
ORIGINIUM_BADGE = [
    ".....K.....",
    "....KWK....",
    "...KWGCK...",
    "..KWGACCK..",
    ".KWGAACCBK.",
    "KWGGAAABBBK",
    "KGGAAADBBBK",
    ".KGAAADBBK.",
    "..KAADDBK..",
    "...KADBK...",
    "....KDK....",
    ".....K.....",
]

PALETTE = {
    "K": (16, 20, 28, 255),
    "W": (255, 255, 255, 255),
    "G": (255, 224, 102, 255),
    "A": (245, 166, 24, 255),
    "D": (180, 88, 12, 255),
    "C": (72, 212, 255, 255),
    "B": (14, 140, 210, 255),
}


def remove_outer_white_background(img: Image.Image) -> Image.Image:
    rgba = np.array(img.convert("RGBA"), dtype=np.uint8)
    h, w = rgba.shape[:2]

    is_bg_candidate = (
        (rgba[:, :, 0] >= 220)
        & (rgba[:, :, 1] >= 220)
        & (rgba[:, :, 2] >= 220)
    )
    visited = np.zeros((h, w), dtype=bool)
    queue: deque[tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if is_bg_candidate[y, x] and not visited[y, x]:
                visited[y, x] = True
                queue.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg_candidate[y, x] and not visited[y, x]:
                visited[y, x] = True
                queue.append((y, x))

    while queue:
        cy, cx = queue.popleft()
        rgba[cy, cx, 3] = 0
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_candidate[ny, nx]:
                visited[ny, nx] = True
                queue.append((ny, nx))

    for _ in range(2):
        alpha = rgba[:, :, 3]
        transparent = alpha == 0
        near_trans = np.zeros((h, w), dtype=bool)
        near_trans[1:, :] |= transparent[:-1, :]
        near_trans[:-1, :] |= transparent[1:, :]
        near_trans[:, 1:] |= transparent[:, :-1]
        near_trans[:, :-1] |= transparent[:, 1:]

        brightness = rgba[:, :, :3].mean(axis=2)
        fringe = (~transparent) & near_trans & (brightness >= 150)
        rgba[fringe, 3] = 0

    return Image.fromarray(rgba, mode="RGBA")


def build_originium_badge(pixel_size: int) -> Image.Image:
    rows = len(ORIGINIUM_BADGE)
    cols = len(ORIGINIUM_BADGE[0])
    small = Image.new("RGBA", (cols, rows), (0, 0, 0, 0))
    px = small.load()
    for y, row in enumerate(ORIGINIUM_BADGE):
        for x, ch in enumerate(row):
            if ch in PALETTE:
                px[x, y] = PALETTE[ch]
    return small.resize((cols * pixel_size, rows * pixel_size), Image.Resampling.NEAREST)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/make_icon.py <source_image_path>")
        raise SystemExit(1)
    src_image = Path(sys.argv[1])
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    img = Image.open(src_image)
    cutout = remove_outer_white_background(img)

    bbox = cutout.getbbox()
    if bbox:
        cutout = cutout.crop(bbox)

    # Place cat slightly up-left on a 256x256 canvas so bottom-right Originium badge fits cleanly
    canvas_size = 256
    cat_max = 224
    cw, ch = cutout.size
    scale = min(cat_max / cw, cat_max / ch)
    new_w = int(round(cw * scale))
    new_h = int(round(ch * scale))
    cat_resized = cutout.resize((new_w, new_h), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    cat_x = (canvas_size - new_w) // 2 - 4
    cat_y = (canvas_size - new_h) // 2 - 4
    canvas.paste(cat_resized, (cat_x, cat_y), cat_resized)

    # Pixel block size matches the cat's pixel art scale (~8px per pixel on 256x256)
    badge = build_originium_badge(pixel_size=8)
    bx = canvas_size - badge.width - 4
    by = canvas_size - badge.height - 4
    canvas.paste(badge, (bx, by), badge)

    png_path = ASSETS_DIR / "app_icon.png"
    canvas.save(png_path, format="PNG")

    ico_path = ASSETS_DIR / "app_icon.ico"
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    canvas.save(ico_path, format="ICO", sizes=sizes)

    print(f"Saved {png_path} and {ico_path}")


if __name__ == "__main__":
    main()
