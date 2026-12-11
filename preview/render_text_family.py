"""Render current English-only fonts at native pixel sizes.

    python preview/render_text_family.py

No archived font, external font source, supersampling or synthetic stroke is
required. Every specimen uses current release TTF outlines and pair spacing.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".cache" / "python"))
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

WIDTH, PAD, SAMPLE_X = 1000, 32, 182
INK, MUTED, LINE, BLUE = "#141613", "#60665f", "#d7ded5", "#0047ff"
WEIGHTS = [("ExtraLight", 200), ("Light", 300), ("Regular", 400),
           ("Medium", 500), ("Bold", 700), ("ExtraBold", 800), ("Black", 900)]
NAVIGATION = "ABOUT PROJECT LAB INVESTORS"
READING_SAMPLE = "Open file / Save as..."
WEIGHT_SAMPLE = "TSING / Aa 0123"
TEXT_VERSION = "1.010"


def label_font(size):
    for candidate in (Path("C:/Windows/Fonts/segoeui.ttf"),
                      Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")):
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default(size=size)


def face(style, size):
    return ImageFont.truetype(str(ROOT / "fonts/ttf" / f"TsingText-{style}.ttf"), size)


def text(draw, x, y, value, size=14, fill=INK):
    draw.text((x, y), value, font=label_font(size), fill=fill, anchor="lt")


@lru_cache(maxsize=16)
def layout_metadata(path):
    with TTFont(path) as font:
        pairs = {}
        for table in font["kern"].kernTables:
            if table.coverage & 1 and not table.coverage & 6:
                pairs.update(table.kernTable)
        return font["head"].unitsPerEm, font.getBestCmap(), dict(font["hmtx"].metrics), pairs


def specimen(draw, baseline, value, font, *, x=SAMPLE_X, fill=INK, page_width=WIDTH):
    upm, cmap, metrics, pairs = layout_metadata(str(Path(font.path).resolve()))
    missing = set(map(ord, value)) - set(cmap)
    if missing:
        raise ValueError(f"Missing specimen characters: {sorted(missing)}")
    glyphs = [cmap[ord(char)] for char in value]
    scale = font.size / upm
    width = (sum(metrics[name][0] for name in glyphs) +
             sum(pairs.get(pair, 0) for pair in zip(glyphs, glyphs[1:]))) * scale
    if x + width > page_width - PAD:
        raise ValueError(f"Specimen overflow: {value!r}, {font.size}px, width={width:.2f}")
    previous = None
    for char, name in zip(value, glyphs):
        if previous is not None:
            x += pairs.get((previous, name), 0) * scale
        draw.text((x, baseline), char, font=font, fill=fill, anchor="ls")
        x += metrics[name][0] * scale
        previous = name


def verify_inputs():
    expected_cmap = None
    for style, weight in WEIGHTS:
        path = ROOT / "fonts/ttf" / f"TsingText-{style}.ttf"
        with TTFont(path) as font:
            cmap = set(font.getBestCmap())
            if font["OS/2"].usWeightClass != weight:
                raise ValueError(f"{path.name}: wrong weight class")
            if font["name"].getDebugName(5) != f"Version {TEXT_VERSION}":
                raise ValueError(f"{path.name}: expected version {TEXT_VERSION}")
            if len(cmap) != 109:
                raise ValueError(f"{path.name}: expected 109 English characters")
            if expected_cmap is None:
                expected_cmap = cmap
            elif cmap != expected_cmap:
                raise ValueError(f"{path.name}: family coverage differs")


def render_small_sizes(output):
    sizes = [12, 14, 16, 20, 24]
    row_heights = {size: 2 * (size + 8) + 12 for size in sizes}
    blocks = {size: 38 + 3 * row_heights[size] + 12 for size in sizes}
    height = 110 + sum(blocks.values()) + 42
    image = Image.new("RGB", (WIDTH, height), "#ffffff")
    draw = ImageDraw.Draw(image)
    text(draw, PAD, 23, "Tsing Text / Small sizes", 28)
    text(draw, PAD, 67, "Matched sizes, original pixels. View at 100% to compare strokes and spacing.", 14, MUTED)
    y = 110
    for index, size in enumerate(sizes):
        if index % 2 == 0:
            draw.rectangle((0, y, WIDTH, y + blocks[size]), fill="#f4f6f3")
        draw.line((PAD, y, WIDTH - PAD, y), fill=LINE)
        text(draw, PAD, y + 10, f"{size} px", 17, BLUE)
        row_y = y + 38
        variants = [("Regular / 400", face("Regular", size)),
                    ("Medium / 500", face("Medium", size)), ("Bold / 700", face("Bold", size))]
        for name, font in variants:
            baseline = row_y + size + 2
            text(draw, PAD, row_y + 2, name, 14, MUTED)
            specimen(draw, baseline, NAVIGATION, font)
            specimen(draw, baseline + size + 8, READING_SAMPLE, font)
            row_y += row_heights[size]
        y += blocks[size]
    text(draw, PAD, height - 29, f"Tsing Text {TEXT_VERSION}. Native outlines and spacing; no extra stroke.", 12, MUTED)
    image.save(output)
    print(f"Saved {output.relative_to(ROOT)}: {WIDTH}x{height}, native 12/14/16/20/24px")


def render_weights(output):
    row_height = 114
    height = 118 + len(WEIGHTS) * row_height + 46
    image = Image.new("RGB", (WIDTH, height), "#ffffff")
    draw = ImageDraw.Draw(image)
    text(draw, PAD, 22, "Tsing Text / Seven weights", 28)
    text(draw, PAD, 68, f"Version {TEXT_VERSION}. Each row uses its actual TTF: 32 px above, 20 px below.", 14, MUTED)
    y = 118
    for index, (style, weight) in enumerate(WEIGHTS):
        if index % 2 == 0:
            draw.rectangle((0, y, WIDTH, y + row_height), fill="#f4f6f3")
        draw.line((PAD, y, WIDTH - PAD, y), fill=LINE)
        text(draw, PAD, y + 20, style, 17)
        text(draw, PAD, y + 51, str(weight), 14, BLUE)
        specimen(draw, y + 43, WEIGHT_SAMPLE, face(style, 32))
        specimen(draw, y + 85, "Security team is cool.", face(style, 20))
        y += row_height
    text(draw, PAD, height - 31, "Original wide capitals, independent lowercase, tabular figures and English punctuation.", 14, MUTED)
    image.save(output)
    print(f"Saved {output.relative_to(ROOT)}: {WIDTH}x{height}, native 32/20px")


def main():
    verify_inputs()
    render_small_sizes(ROOT / "preview/text-small-size.png")
    render_weights(ROOT / "preview/text-weights.png")


if __name__ == "__main__":
    main()
