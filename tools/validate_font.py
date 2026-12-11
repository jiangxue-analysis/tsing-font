"""Check the internal capital master, source coverage, geometry and layout.

    python tools/validate_font.py

No assertion depends on a screen shot: blank glyphs, clipping, accidental
holes, duplicate winding, changed webfont outlines and lost kerning fail here.
"""

from __future__ import annotations

import argparse
import json
import string
from pathlib import Path

from build_font import (ROOT, ASCENT, DESCENT, UPM, CAP_HEIGHT, LINE_GAP, WHITESPACE,
                        read_kerning, read_source)
import pathops
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from validate_text_family import validate_english_repertoire, validate_retained_design


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def outline_signature(font, name):
    glyph = font["glyf"][name]
    require(not glyph.isComposite(), f"Unexpected composite glyph {name}")
    if glyph.numberOfContours == 0:
        return (), (), ()
    return (tuple(tuple(p) for p in glyph.coordinates), tuple(glyph.endPtsOfContours),
            tuple(int(flag) & 1 for flag in glyph.flags))


def gpos_pairs(font):
    if "GPOS" not in font:
        return {}
    table = font["GPOS"].table
    indices = set()
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == "kern":
            indices.update(record.Feature.LookupListIndex)
    require(bool(indices), "GPOS has no kern feature")
    pairs = {}
    for index in sorted(indices):
        lookup = table.LookupList.Lookup[index]
        require(lookup.LookupType in (2, 9), "Unexpected lookup type in kern feature")
        for subtable in lookup.SubTable:
            if lookup.LookupType == 9:
                require(subtable.ExtensionLookupType == 2, "Kerning extension is not pair positioning")
                subtable = subtable.ExtSubTable
            if subtable.Format == 1:
                for left, pairset in zip(subtable.Coverage.glyphs, subtable.PairSet):
                    for pair in pairset.PairValueRecord:
                        amount = getattr(pair.Value1, "XAdvance", 0) if pair.Value1 else 0
                        pairs[left, pair.SecondGlyph] = pairs.get((left, pair.SecondGlyph), 0) + amount
            elif subtable.Format == 2:
                # Support class pair positioning if the feature compiler groups it.
                for left in subtable.Coverage.glyphs:
                    class1 = subtable.ClassDef1.classDefs.get(left, 0)
                    for right in font.getGlyphOrder():
                        class2 = subtable.ClassDef2.classDefs.get(right, 0)
                        record = subtable.Class1Record[class1].Class2Record[class2]
                        amount = getattr(record.Value1, "XAdvance", 0) if record.Value1 else 0
                        if amount:
                            pairs[left, right] = pairs.get((left, right), 0) + amount
            else:
                raise AssertionError(f"Unsupported GPOS pair format {subtable.Format}")
    return {key: value for key, value in pairs.items() if value}


def check_geometry(font, cmap, *, require_distinction=False):
    glyph_set = font.getGlyphSet()
    stats = {"outer_contours": 0, "counter_contours": 0, "visible_glyphs": 0}
    for name in font.getGlyphOrder():
        glyph = font["glyf"][name]
        advance, lsb = font["hmtx"][name]
        require(0 < advance <= 32767, f"Invalid advance width for {name}: {advance}")
        codepoints = {cp for cp, mapped in cmap.items() if mapped == name}
        if codepoints and codepoints <= WHITESPACE:
            require(glyph.numberOfContours == 0, f"Whitespace {name} draws an outline")
            continue
        require(glyph.numberOfContours > 0, f"Visible glyph {name} is empty")
        require(glyph.xMin >= 0, f"{name} has an unintended negative left bearing")
        require(glyph.xMax <= advance, f"{name} extends beyond its advance width")
        require(lsb == glyph.xMin, f"hmtx left bearing differs from outline for {name}")
        require(glyph.yMin >= DESCENT and glyph.yMax <= ASCENT,
                f"{name} is clipped by line metrics: y={glyph.yMin}..{glyph.yMax}")
        path = pathops.Path()
        glyph_set[name].draw(path.getPen())
        contours = list(path.contours)
        require(all(contour.area > 0.1 for contour in contours), f"Degenerate contour in {name}")
        require(max(contours, key=lambda p: p.area).clockwise,
                f"Largest outline in {name} has reversed TrueType winding")
        stats["outer_contours"] += sum(contour.clockwise for contour in contours)
        stats["counter_contours"] += sum(not contour.clockwise for contour in contours)
        signed_area = AreaPen(glyph_set)
        glyph_set[name].draw(signed_area)
        cleaned = pathops.Path(path)
        cleaned.simplify(fix_winding=True, clockwise=True)
        require(cleaned.area > 1, f"No filled area in {name}")
        # A correct clockwise shape has negative signed area. Same-way nested
        # contours, overlaps and self crossings change this integral after union.
        require(signed_area.value < 0, f"{name} has incorrect overall contour direction")
        require(abs(-signed_area.value - cleaned.area) <= max(1, cleaned.area * 0.0001),
                f"{name} contains overlaps, self intersections or incorrectly directed counters")
        stats["visible_glyphs"] += 1
    for char in "BDOPQR0689":
        name = cmap[ord(char)]
        path = pathops.Path()
        glyph_set[name].draw(path.getPen())
        require(any(not contour.clockwise for contour in path.contours),
                f"Counter disappeared from {char}")
    # Small chamfers/end hooks previously made these pairs almost identical.
    # Compare baseline-aligned ink, independent of incidental side bearings.
    # Pair-specific floors guard contour changes, not human recognition rates.
    # B/S use small industrial modules rather than the previous oversized
    # shoulders/sloping middle; review them at 24/32/48 px as well.
    # Those later exploratory style constraints are optional: the selected
    # 2.000 baseline deliberately retains its original near-square structures.
    pair_floors = (("D","O",0.10),("B","8",0.06),("S","5",0.06)) if require_distinction else ()
    for left,right,floor in pair_floors:
        paths = []
        for char in (left,right):
            name = cmap[ord(char)]
            path = pathops.Path()
            glyph_set[name].draw(path.getPen())
            paths.append(path.transform(translateX=-font["glyf"][name].xMin))
        difference = pathops.op(*paths,pathops.PathOp.XOR).area
        combined = pathops.op(*paths,pathops.PathOp.UNION).area
        require(difference / combined >= floor,
                f"{left}/{right} silhouettes are too similar; restore their distinct structure")
    return stats


def validate(source, binaries, *, require_distinction=False):
    root, source_glyphs = read_source(source)
    expected_cmap = {glyph.codepoint: glyph.name for glyph in source_glyphs if glyph.codepoint is not None}
    fonts = [TTFont(path, recalcTimestamp=False) for path in binaries]
    reference = fonts[0]
    cmap = reference.getBestCmap()
    validate_english_repertoire(reference, "Tsing display")
    require(reference["name"].getDebugName(5) == "Version 2.001", "Display version must be 2.001")
    require(abs(reference["head"].fontRevision - 2.001) < .00002, "Display head revision must be 2.001")
    retained_design = validate_retained_design(reference, "Display")
    require(cmap == expected_cmap, "TTF cmap differs from selected Birdfont source glyphs")
    require(reference.getGlyphOrder()[0] == ".notdef", ".notdef must be the first glyph")
    require(set(range(0x20, 0x7F)) <= set(cmap), "Printable ASCII coverage is incomplete")
    require(0xA0 in cmap, "Nonbreaking space is missing")
    require(reference["hmtx"][cmap[0x20]][0] == reference["hmtx"][cmap[0xA0]][0],
            "Space and nonbreaking space have different advances")
    require(reference["head"].unitsPerEm == UPM, "Unexpected units per em")
    require((reference["hhea"].ascent, reference["hhea"].descent, reference["hhea"].lineGap)
            == (ASCENT, DESCENT, LINE_GAP), "Unexpected horizontal line metrics")
    os2 = reference["OS/2"]
    require((os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap)
            == (ASCENT, DESCENT, LINE_GAP), "Typographic metrics differ from horizontal metrics")
    require((os2.usWinAscent, os2.usWinDescent) == (ASCENT, -DESCENT), "Unexpected Windows line metrics")
    require(os2.fsSelection & (1 << 7), "USE_TYPO_METRICS is missing")
    require((os2.sCapHeight, os2.sxHeight) == (CAP_HEIGHT, CAP_HEIGHT), "Incorrect cap/x height metadata")
    require(os2.usWeightClass == 400 and os2.fsSelection & (1 << 6), "Release must be Regular 400")
    require(not (os2.fsSelection & ((1 << 5) | 1)) and reference["head"].macStyle == 0,
            "Regular font incorrectly advertises bold or italic")
    require(reference["name"].getDebugName(2) == "Regular", "Font style name is not Regular")
    glyph_set = reference.getGlyphSet()
    for source_glyph in source_glyphs:
        expected_advance = otRound((source_glyph.right - source_glyph.left) * (UPM / 100))
        require(reference["hmtx"][source_glyph.name][0] == expected_advance,
                f"Advance for {source_glyph.name} differs from Birdfont source")
        if not len(source_glyph.path):
            continue
        expected_path = source_glyph.path.transform(scaleX=UPM / 100, scaleY=UPM / 100)
        expected_path.simplify(fix_winding=True, clockwise=True)
        actual_area = AreaPen(glyph_set)
        glyph_set[source_glyph.name].draw(actual_area)
        # Integer coordinates can move an edge by up to sqrt(.5^2+.5^2).
        # Bound rounding error by perimeter times .75 units as well as the
        # usual 1%, so long thin punctuation does not fail a relative-only test.
        perimeter = PerimeterPen(None)
        expected_path.draw(perimeter)
        require(abs(expected_path.area + actual_area.value) <= max(2, expected_path.area * 0.01, perimeter.value * .75),
                f"Filled area for {source_glyph.name} differs materially from Birdfont source")
    for char in string.ascii_uppercase:
        glyph = reference["glyf"][cmap[ord(char)]]
        require(abs(glyph.yMax - CAP_HEIGHT) <= 1,
                f"Capital {char} does not align to the cap height")
        if char != "Q":  # The Q tail deliberately descends below the baseline.
            require(abs(glyph.yMin) <= 1, f"Capital {char} does not align to the baseline")
    for lower, upper in zip(string.ascii_lowercase, string.ascii_uppercase):
        require(outline_signature(reference, cmap[ord(lower)]) == outline_signature(reference, cmap[ord(upper)]),
                f"Small-cap {lower}/{upper} outlines differ")
        require(reference["hmtx"][cmap[ord(lower)]] == reference["hmtx"][cmap[ord(upper)]],
                f"Small-cap {lower}/{upper} spacing differs")
    digit_widths = {reference["hmtx"][cmap[ord(char)]][0] for char in string.digits}
    require(len(digit_widths) == 1, "Digits are not tabular")
    stats = check_geometry(reference, cmap, require_distinction=require_distinction)
    expected_pairs = read_kerning(root, cmap, UPM / 100)
    pairs = gpos_pairs(reference)
    require(pairs == expected_pairs, "GPOS kerning differs from native Birdfont kerning")
    legacy = {key: value for subtable in reference["kern"].kernTables for key, value in subtable.kernTable.items()}
    require(legacy == pairs, "Legacy kern table differs from GPOS")
    for pair in ("AV", "TA", "To", "av", "ta", "to"):
        key = tuple(cmap[ord(char)] for char in pair)
        require(pairs.get(key, 0) < 0, f"Missing negative optical kerning for {pair}")
    # Equal-looking small caps need equal layout adjustments, including mixed case.
    for (left, right), value in pairs.items():
        left_chars = [chr(cp) for cp, name in cmap.items() if name == left and cp < 128]
        right_chars = [chr(cp) for cp, name in cmap.items() if name == right and cp < 128]
        if left_chars and right_chars and left_chars[0].isalpha() and right_chars[0].isalpha():
            for left_char in {left_chars[0].lower(), left_chars[0].upper()}:
                for right_char in {right_chars[0].lower(), right_chars[0].upper()}:
                    require(pairs.get((cmap[ord(left_char)], cmap[ord(right_char)])) == value,
                            f"Kerning differs for equivalent small caps {left_char}{right_char}")
    for path, candidate in zip(binaries[1:], fonts[1:]):
        validate_english_repertoire(candidate, path.name)
        require(candidate.getBestCmap() == cmap, f"{path.name}: cmap differs from TTF")
        require(candidate.getGlyphOrder() == reference.getGlyphOrder(), f"{path.name}: glyph order differs")
        require(candidate["hmtx"].metrics == reference["hmtx"].metrics, f"{path.name}: spacing differs from TTF")
        for name in reference.getGlyphOrder():
            require(outline_signature(candidate, name) == outline_signature(reference, name),
                    f"{path.name}: outline differs for {name}")
        for tag in ("OS/2", "hhea", "name", "post", "GPOS", "kern"):
            require(candidate[tag].compile(candidate) == reference[tag].compile(reference),
                    f"{path.name}: {tag} table differs from TTF")
        require(gpos_pairs(candidate) == pairs, f"{path.name}: GPOS pair interpretation differs")
    return {"characters": len(cmap), "glyphs": len(reference.getGlyphOrder()),
            "kerning_pairs": len(pairs), "tabular_digit_advance": digit_widths.pop(),
            "cap_height": CAP_HEIGHT, "ascent": ASCENT, "descent": DESCENT, **stats,
            "formats": [path.suffix[1:] for path in binaries],
            "retainedDesign": retained_design}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "sources/display/Tsing.bf")
    parser.add_argument("--font", type=Path, default=ROOT / ".cache/build/Tsing-master.ttf")
    parser.add_argument("--json", type=Path, help="Optional validation report destination")
    parser.add_argument("--require-distinction", action="store_true",
                        help="Apply additional shape-difference floors used by the later exploratory designs")
    args = parser.parse_args()
    binaries = [args.font]
    for binary in binaries:
        require(binary.is_file(), f"Missing output {binary}")
    report = validate(args.source, binaries, require_distinction=args.require_distinction)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("PASS: " + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
