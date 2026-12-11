"""Verify that the installable TTC preserves all seven released TTF faces.

    python tools/validate_collection.py --json docs/text-collection-validation.json

Checks all source tables (only head.checkSumAdjustment may differ), every
glyph's coordinates and metrics, naming, character coverage, and FreeType
rendering by collection index. On Windows, the default also briefly loads the
collection into this process with AddFontMemResourceEx and removes it in a
finally block. This does not install fonts into the system.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.cache/python'))

from fontTools.ttLib import TTCollection, TTFont
from validate_text_family import validate_english_repertoire
from PIL import Image, ImageChops, ImageDraw, ImageFont


STYLES = (
    ("ExtraLight", 200), ("Light", 300), ("Regular", 400),
    ("Medium", 500), ("Bold", 700), ("ExtraBold", 800), ("Black", 900),
)
SAMPLES = (
    "Jiangxue analysis / SECURITY / office flag / AV Ta To rn",
    "0123456789 / (hello!) [Aa] {Bb} – — ‘quote’ “type”… © ¥ ÷ − ∞ ≈",
)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def raw_table(font, tag):
    """Read saved table data without recompiling or changing either font."""
    data = font.reader[tag]
    if tag == "head":
        # A collection has different offsets and no per-face standalone SFNT
        # checksum. All remaining header fields must still match byte for byte.
        data = data[:8] + b"\0\0\0\0" + data[12:]
    return data


def compare_outlines(reference, candidate, style):
    left, right = reference["glyf"], candidate["glyf"]
    for name in reference.getGlyphOrder():
        a, b = left[name], right[name]
        require(a.numberOfContours == b.numberOfContours,
                f"{style}: contour count changed for {name}")
        ac, ae, af = a.getCoordinates(left)
        bc, be, bf = b.getCoordinates(right)
        require(ac == bc and list(ae) == list(be) and list(af) == list(bf),
                f"{style}: outline changed for {name}")
        require(getattr(a, "program", None) == getattr(b, "program", None),
                f"{style}: glyph instructions changed for {name}")


def render(font, text):
    box = font.getbbox(text)
    image = Image.new("L", (max(1, box[2] - box[0] + 12),
                           max(1, box[3] - box[1] + 12)), 255)
    ImageDraw.Draw(image).text((6 - box[0], 6 - box[1]), text, font=font, fill=0)
    return box, font.getlength(text), image


def compare_renders(collection_path, source_path, index, style):
    checks = 0
    for size in (16, 24, 48):
        source = ImageFont.truetype(str(source_path), size)
        face = ImageFont.truetype(str(collection_path), size, index=index)
        require(source.getname() == face.getname(),
                f"{style}: FreeType names differ at collection index {index}")
        for text in SAMPLES:
            a_box, a_width, a = render(source, text)
            b_box, b_width, b = render(face, text)
            require(a_box == b_box and a_width == b_width and a.size == b.size,
                    f"{style}: rendered metrics changed at {size}px")
            require(ImageChops.difference(a, b).getbbox() is None,
                    f"{style}: rendered pixels changed at {size}px")
            checks += 1
    return checks


def windows_private_load(path):
    if os.name != "nt":
        return {"status": "skipped", "reason": "Windows-only private GDI API"}
    gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    add = gdi.AddFontMemResourceEx
    add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p,
                    ctypes.POINTER(ctypes.c_uint32)]
    add.restype = ctypes.c_void_p
    remove = gdi.RemoveFontMemResourceEx
    remove.argtypes = [ctypes.c_void_p]
    remove.restype = ctypes.c_int
    data = path.read_bytes()
    require(len(data) < 2**32, "TTC exceeds GDI DWORD size")
    buffer = ctypes.create_string_buffer(data)
    count = ctypes.c_uint32(0)
    handle = add(ctypes.cast(buffer, ctypes.c_void_p), len(data), None,
                 ctypes.byref(count))
    require(handle, f"Windows rejected private TTC load (error {ctypes.get_last_error()})")
    try:
        require(count.value >= len(STYLES),
                f"Windows reported only {count.value} loaded font resources")
        result = {"status": "passed", "font_resources_reported": count.value,
                  "scope": "process-private memory", "removed": False}
    finally:
        removed = bool(remove(handle))
        require(removed, "Could not remove private GDI font resource")
    result["removed"] = True
    return result


def validate(path, source_dir, *, private_gdi=True):
    require(path.is_file(), f"Missing collection: {path}")
    blob = path.read_bytes()
    require(blob[:4] == b"ttcf", "File is not a TrueType Collection")
    collection = TTCollection(path, lazy=True, checkChecksums=2,
                              recalcTimestamp=False, recalcBBoxes=False)
    reports, postscript_names, common_coverage = [], set(), None
    try:
        require(len(collection.fonts) == len(STYLES), "Collection must contain exactly seven faces")
        for index, ((style, weight), face) in enumerate(zip(STYLES, collection.fonts)):
            source_path = source_dir / f"TsingText-{style}.ttf"
            require(source_path.is_file(), f"Missing source face: {source_path}")
            with TTFont(source_path, lazy=True, checkChecksums=2,
                        recalcTimestamp=False, recalcBBoxes=False) as reference:
                names = {str(n): face["name"].getDebugName(n) for n in (1, 2, 4, 5, 6, 16, 17)}
                require(names["16"] == "Tsing Text" and names["17"] == style,
                        f"Index {index}: unexpected typographic family/style: {names}")
                require(names["6"] == f"TsingText-{style}", f"{style}: wrong PostScript name")
                require(names["6"] not in postscript_names, "Duplicate PostScript face name")
                postscript_names.add(names["6"])
                require(face["OS/2"].usWeightClass == weight,
                        f"{style}: wrong weight class")
                require(face.getGlyphOrder() == reference.getGlyphOrder(),
                        f"{style}: glyph order differs from source")
                coverage = face.getBestCmap()
                require(coverage == reference.getBestCmap(), f"{style}: cmap differs from source")
                validate_english_repertoire(face, style + " TTC")
                require(names["5"] == "Version 1.010", f"{style}: expected current 1.010 version")
                require(set(range(32, 127)) <= set(coverage), f"{style}: ASCII coverage incomplete")
                if common_coverage is None:
                    common_coverage = set(coverage)
                require(set(coverage) == common_coverage, f"{style}: inconsistent family coverage")
                require(face["hmtx"].metrics == reference["hmtx"].metrics,
                        f"{style}: advance widths or bearings changed")
                tags = set(reference.reader.keys())
                require(set(face.reader.keys()) == tags, f"{style}: SFNT table set changed")
                hashes = {}
                for tag in sorted(tags):
                    original, actual = raw_table(reference, tag), raw_table(face, tag)
                    require(actual == original, f"{style}: {tag} table differs from source")
                    hashes[str(tag)] = digest(actual)
                compare_outlines(reference, face, style)
                checks = compare_renders(path, source_path, index, style)
                reports.append({
                    "index": index, "style": style, "weight": weight, "names": names,
                    "codepoints": len(coverage), "glyphs": len(face.getGlyphOrder()),
                    "outline_and_metrics_match": True, "pixel_comparisons": checks,
                    "source_sha256": digest(source_path.read_bytes()),
                    "normalized_table_sha256": hashes,
                })
    finally:
        collection.close()
    gdi = windows_private_load(path) if private_gdi else {"status": "skipped", "reason": "disabled by flag"}
    return {
        "status": "passed", "collection": str(path.resolve()),
        "bytes": len(blob), "sha256": digest(blob), "faces": reports,
        "font_count": len(reports), "pixel_comparisons": sum(x["pixel_comparisons"] for x in reports),
        "windows_private_gdi": gdi,
        "source_tables_preserved_except": ["head.checkSumAdjustment"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", type=Path, default=ROOT / "fonts" / "TsingText-family.ttc")
    parser.add_argument("--source-dir", type=Path, default=ROOT / "fonts/ttf")
    parser.add_argument("--json", type=Path, help="Optional machine-readable validation report")
    parser.add_argument("--skip-private-gdi", action="store_true",
                        help="Skip the temporary process-private Windows font load")
    args = parser.parse_args()
    report = validate(args.collection, args.source_dir, private_gdi=not args.skip_private_gdi)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("PASS: " + json.dumps({key: value for key, value in report.items() if key != "faces"},
                               ensure_ascii=False))
    for face in report["faces"]:
        print(f"  [{face['index']}] {face['style']} {face['weight']}: "
              f"{face['codepoints']} code points, {face['glyphs']} matching outlines; "
              f"{face['pixel_comparisons']} identical renders")


if __name__ == "__main__":
    main()
