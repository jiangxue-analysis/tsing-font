"""Build the internal capital master from the editable Birdfont source.

    python -m pip install -r tools/requirements.txt
    python tools/build_font.py

Birdfont uses 100 drawing units per em: HeadTable.init sets UNITS to UPM / 100.
Its XML path language is NOT SVG. B starts a cubic contour, M draws a straight
segment, C draws a cubic, and T ties editor handles without changing the curve.
Other path commands deliberately fail here instead of silently losing geometry.
See the upstream BirdFontFile.vala get_point_data / parse_path_data and
OpenFontFormat/HeadTable.vala in https://github.com/johanmattssonm/birdfont.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL_DEPS = ROOT / ".cache" / "python"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))

import pathops
from fontTools.agl import UV2AGL
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildValue
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0
from fontTools.ttLib.tables import otTables as ot
from english_charset import ENGLISH_CODEPOINTS

UPM = 1000
ASCENT = 960
DESCENT = -240
CAP_HEIGHT = 720
LINE_GAP = 0
WHITESPACE = {0x20, 0xA0}
ORIGINAL_EMPTY = {0xA5, 0x192}
_POINT = re.compile(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)),([+-]?(?:\d+(?:\.\d*)?|\.\d+))\Z")


@dataclass
class SourceGlyph:
    codepoint: int | None
    name: str
    left: float
    right: float
    path: pathops.Path


def xml_text(root: ET.Element, name: str, fallback: str = "") -> str:
    return (root.findtext(name) or fallback).strip()


def parse_birdfont_path(element: ET.Element) -> pathops.Path:
    """Parse the exact cubic subset used by Tsing, including closed strokes."""
    unsupported = set(element.attrib) - {"data", "stroke", "cap", "skew"}
    if unsupported:
        raise ValueError(f"Unsupported Birdfont path attributes: {sorted(unsupported)}")
    if float(element.get("skew", "0")) != 0:
        raise ValueError("Birdfont path skew is not supported; expand it in the source")
    tokens = element.get("data", "").split()
    if len(tokens) < 2 or tokens[0] != "B":
        raise ValueError("Every Tsing path must begin with B and an x,y point")
    result = pathops.Path()
    cursor = 0
    segments = 0

    def point() -> tuple[float, float]:
        nonlocal cursor
        if cursor >= len(tokens) or not (match := _POINT.fullmatch(tokens[cursor])):
            raise ValueError(f"Expected x,y point at path token {cursor}")
        cursor += 1
        return float(match[1]), float(match[2])

    while cursor < len(tokens):
        command = tokens[cursor]
        cursor += 1
        if command == "B" and cursor == 1:
            result.moveTo(*point())
        elif command == "M":
            result.lineTo(*point())
            segments += 1
        elif command == "C":
            result.cubicTo(*point(), *point(), *point())
            segments += 1
        elif command == "T":
            # BirdFontFile.parse_path_data sets only tie_handles on this node.
            pass
        else:
            raise ValueError(f"Unsupported Birdfont path command {command!r}")
    if segments < 2:
        raise ValueError("A closed filled/stroked contour needs at least two segments")
    result.close()
    stroke = float(element.get("stroke", "0"))
    if stroke < 0:
        raise ValueError("A stroke width cannot be negative")
    if stroke:
        caps = {"butt": pathops.LineCap.BUTT_CAP,
                "round": pathops.LineCap.ROUND_CAP,
                "square": pathops.LineCap.SQUARE_CAP}
        cap = element.get("cap", "butt")
        if cap not in caps:
            raise ValueError(f"Unsupported Birdfont stroke cap {cap!r}")
        result.stroke(stroke, caps[cap], pathops.LineJoin.MITER_JOIN, 4)
        result.convertConicsToQuads(0.005)
    return result


def glyph_name(codepoint: int) -> str:
    return UV2AGL.get(codepoint, f"uni{codepoint:04X}" if codepoint <= 0xFFFF else f"u{codepoint:05X}")


def selected_glyph(collection: ET.Element) -> ET.Element:
    selected = collection.find("selected")
    chosen = selected.get("id") if selected is not None else None
    versions = collection.findall("glyph")
    if chosen is None and len(versions) == 1:
        return versions[0]
    for candidate in versions:
        if candidate.get("id") == chosen:
            return candidate
    raise ValueError(f"No selected glyph version in {collection.attrib}")


def read_source(source: Path, *, original: bool = False) -> tuple[ET.Element, list[SourceGlyph]]:
    root = ET.parse(source).getroot()
    if root.tag != "font":
        raise ValueError(f"{source} is not a Birdfont font")
    glyphs = []
    seen = set()
    for collection in root.findall("collection"):
        unicode_value = collection.get("unicode")
        if unicode_value is not None:
            if not re.fullmatch(r"U\+[0-9a-fA-F]{1,6}", unicode_value):
                raise ValueError(f"Invalid Unicode value {unicode_value!r}")
            codepoint = int(unicode_value[2:], 16)
            if codepoint > 0x10FFFF or 0xD800 <= codepoint <= 0xDFFF:
                raise ValueError(f"Invalid Unicode scalar {unicode_value!r}")
            name = glyph_name(codepoint)
        else:
            codepoint = None
            name = collection.get("name", "")
            if name != ".notdef":
                raise ValueError(f"Unsupported unencoded collection {name!r}")
        if name in seen:
            raise ValueError(f"Duplicate glyph {name}; variable masters are unsupported")
        seen.add(name)
        glyph = selected_glyph(collection)
        if glyph.get("zero_width", "false") == "true":
            raise ValueError(f"Zero-width glyph not expected in this display font: {name}")
        left, right = float(glyph.get("left", "0")), float(glyph.get("right", "0"))
        if right <= left:
            raise ValueError(f"Nonpositive advance width for {name}")
        combined = pathops.Path()
        # Hidden editing layers are intentionally excluded. Nested layers work too.
        def add_visible_layers(parent: ET.Element) -> None:
            for child in parent:
                if child.tag == "path":
                    try:
                        combined.addPath(parse_birdfont_path(child))
                    except (ValueError, pathops.PathOpsError) as error:
                        raise ValueError(f"{name}: {error}") from error
                elif child.tag == "layer" and child.get("visible", "true") != "false":
                    add_visible_layers(child)
        add_visible_layers(glyph)
        if codepoint in WHITESPACE:
            if len(combined):
                raise ValueError(f"Whitespace {name} must have no outline")
        elif not len(combined):
            if original and codepoint in ORIGINAL_EMPTY:
                print(f"Original preview: omit originally empty U+{codepoint:04X}")
                continue
            raise ValueError(f"Visible glyph {name} is empty")
        glyphs.append(SourceGlyph(codepoint, name, left, right, combined))
    if ".notdef" not in {glyph.name for glyph in glyphs}:
        raise ValueError("Birdfont source must contain a visible .notdef glyph")
    if not {0x20, *range(0x21, 0x7F)} <= {glyph.codepoint for glyph in glyphs}:
        raise ValueError("Birdfont source must cover all printable ASCII characters")
    return root, sorted(glyphs, key=lambda glyph: (-1 if glyph.codepoint is None else glyph.codepoint))


def parse_kerning_range(value: str) -> list[int]:
    """Birdfont GlyphRange syntax: actual characters, ranges, or serialized names."""
    if re.fullmatch(r"U\+[0-9a-fA-F]{1,6}", value):
        return [int(value[2:], 16)]
    if value == " ":
        return [0x20]
    result = []
    aliases = {"space": " ", "divis": "-", "quote": '"', "ampersand": "&"}
    for item in value.split():
        item = aliases.get(item, item)
        if len(item) == 1:
            result.append(ord(item))
        elif len(item) == 3 and item[1] == "-" and ord(item[0]) <= ord(item[2]):
            result.extend(range(ord(item[0]), ord(item[2]) + 1))
        else:
            raise ValueError(f"Unsupported Birdfont kerning range {value!r}")
    if not result:
        raise ValueError("Empty Birdfont kerning range")
    return result


def read_kerning(root: ET.Element, cmap: dict[int, str], scale: float) -> dict[tuple[str, str], int]:
    pairs = {}
    for kern in root.findall("kerning"):
        if set(kern.attrib) != {"left", "right", "hadjustment"}:
            raise ValueError(f"Invalid Birdfont kerning attributes {kern.attrib}")
        amount = otRound(float(kern.attrib["hadjustment"]) * scale)
        for left in parse_kerning_range(kern.attrib["left"]):
            for right in parse_kerning_range(kern.attrib["right"]):
                if left not in cmap or right not in cmap:
                    raise ValueError(f"Kerning refers to missing U+{left:04X}/U+{right:04X}")
                key = cmap[left], cmap[right]
                if key in pairs and pairs[key] != amount:
                    raise ValueError(f"Conflicting native kerning for {key}")
                if amount:
                    pairs[key] = amount
    return pairs


def make_glyf(glyph: SourceGlyph, scale: float):
    path = glyph.path.transform(scaleX=scale, scaleY=scale, translateX=-glyph.left * scale)
    if len(path):
        # Union overlaps and normalize TrueType outer/counter winding together.
        path.simplify(fix_winding=True, keep_starting_points=True, clockwise=True)
        path.convertConicsToQuads(0.05)
        if path.area < 1:
            raise ValueError(f"Glyph {glyph.name} collapses after overlap removal")
    pen = TTGlyphPen(None)
    quadratic = Cu2QuPen(pen, max_err=0.25, reverse_direction=False)
    path.draw(quadratic)
    outline = pen.glyph()
    outline.recalcBounds(None)
    advance = otRound((glyph.right - glyph.left) * scale)
    lsb = outline.xMin if outline.numberOfContours else 0
    return outline, (advance, lsb)


def add_gpos_kerning(font: TTFont, pairs: dict[tuple[str, str], int]) -> None:
    """Create one standard kern feature for Latin and default-script shapers."""
    table = newTable("GPOS")
    table.table = ot.GPOS()
    table.table.Version = 0x00010000
    table.table.ScriptList = ot.ScriptList()
    table.table.ScriptList.ScriptRecord = []
    for tag in ("DFLT", "latn"):
        record = ot.ScriptRecord()
        record.ScriptTag = tag
        record.Script = ot.Script()
        record.Script.DefaultLangSys = ot.LangSys()
        record.Script.DefaultLangSys.LookupOrder = None
        record.Script.DefaultLangSys.ReqFeatureIndex = 0xFFFF
        record.Script.DefaultLangSys.FeatureIndex = [0]
        record.Script.DefaultLangSys.FeatureCount = 1
        record.Script.LangSysRecord = []
        record.Script.LangSysCount = 0
        table.table.ScriptList.ScriptRecord.append(record)
    table.table.ScriptList.ScriptCount = 2
    table.table.FeatureList = ot.FeatureList()
    feature_record = ot.FeatureRecord()
    feature_record.FeatureTag = "kern"
    feature_record.Feature = ot.Feature()
    feature_record.Feature.FeatureParams = None
    feature_record.Feature.LookupListIndex = [0]
    feature_record.Feature.LookupCount = 1
    table.table.FeatureList.FeatureRecord = [feature_record]
    table.table.FeatureList.FeatureCount = 1
    table.table.LookupList = ot.LookupList()
    values = {pair: (buildValue({"XAdvance": amount}), None) for pair, amount in pairs.items()}
    table.table.LookupList.Lookup = [buildLookup(buildPairPosGlyphs(values, font.getReverseGlyphMap()))]
    table.table.LookupList.LookupCount = 1
    font["GPOS"] = table


def build(source: Path, output: Path, *, original: bool = False,
          web: bool = True, scale: float | None = None) -> list[Path]:
    root, source_glyphs = read_source(source, original=original)
    scale = (20 if original else UPM / 100) if scale is None else scale
    if not original:
        if int(xml_text(root, "units_per_em", "1000")) != UPM:
            raise ValueError("Release source units_per_em must be 1000")
        for field, expected in (("top_position", CAP_HEIGHT), ("x-height", CAP_HEIGHT),
                                ("top_limit", ASCENT), ("bottom_limit", DESCENT),
                                ("bottom_position", DESCENT), ("base_line", 0),
                                ("line_gap", LINE_GAP)):
            actual = float(xml_text(root, f"horizontal/{field}", "nan")) * scale
            if not abs(actual - expected) <= 0.01:
                raise ValueError(f"Source horizontal/{field} must map to {expected} font units")
    cmap = {glyph.codepoint: glyph.name for glyph in source_glyphs if glyph.codepoint is not None}
    if not original and set(cmap) != ENGLISH_CODEPOINTS:
        raise ValueError('Release source must match the 109-character English repertoire')
    glyphs, metrics = {}, {}
    for glyph in source_glyphs:
        glyphs[glyph.name], metrics[glyph.name] = make_glyf(glyph, scale)
    pairs = read_kerning(root, cmap, scale)
    family = "Tsing Source" if original else xml_text(root, "name", "Tsing")
    style = "Regular" if original else xml_text(root, "subfamily", "Regular")
    full_name = f"{family} {style}" if original else xml_text(root, "full_name", f"{family} {style}")
    ps_name = "Tsing-Source" if original else xml_text(root, "postscript_name", "Tsing")
    version = xml_text(root, "version", "Version 1.0")
    names = {"familyName": family, "styleName": style,
             "uniqueFontIdentifier": (f"{family};{style};{version}" if original else
                                      xml_text(root, "unique_identifier", f"{family};{style};{version}")),
             "fullName": full_name, "psName": ps_name, "version": version,
             "typographicFamily": family, "typographicSubfamily": style}
    for xml_name, name_id in (("copyright", 0), ("trademark", 7), ("manufacturer", 8),
                              ("designer", 9), ("description", 10), ("vendor_url", 11),
                              ("designer_url", 12), ("license", 13), ("license_url", 14)):
        if value := xml_text(root, xml_name):
            names[name_id] = value
    builder = FontBuilder(UPM, isTTF=True)
    builder.setupGlyphOrder(list(glyphs))
    builder.setupCharacterMap(cmap)
    builder.setupGlyf(glyphs)
    builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, lineGap=LINE_GAP)
    builder.setupNameTable(names)
    bold = style.lower() == "bold"
    italic = xml_text(root, "italic", "false") == "true" and not original
    fs_selection = (1 << 7) | (1 if italic else 0) | ((1 << 5) if bold else 0)
    if not bold and not italic:
        fs_selection |= 1 << 6
    builder.setupOS2(version=4, usWeightClass=int(xml_text(root, "weight", "400")),
                     usWidthClass=5, fsType=0, fsSelection=fs_selection,
                     sTypoAscender=ASCENT, sTypoDescender=DESCENT, sTypoLineGap=LINE_GAP,
                     usWinAscent=ASCENT, usWinDescent=-DESCENT,
                     sxHeight=CAP_HEIGHT, sCapHeight=CAP_HEIGHT,
                     achVendID=xml_text(root, "vendor_id", "Bird")[:4].ljust(4))
    builder.setupPost(italicAngle=float(xml_text(root, "italic_angle", "0")),
                      underlinePosition=otRound(float(xml_text(root, "underline_position", "-10")) * scale),
                      underlineThickness=otRound(float(xml_text(root, "underline_thickness", "3.5")) * scale),
                      isFixedPitch=0)
    builder.setupMaxp()
    font = builder.font
    font["head"].macStyle = (1 if bold else 0) | (2 if italic else 0)
    revision = re.search(r"\d+(?:\.\d+)?", version)
    font["head"].fontRevision = float(revision[0]) if revision else 1.0
    # A fixed default makes a rebuild byte reproducible. SOURCE_DATE_EPOCH may override it.
    timestamp = int(os.environ.get("SOURCE_DATE_EPOCH", "1767225600")) + 2082844800
    font["head"].created = font["head"].modified = timestamp
    font.recalcTimestamp = False
    if pairs:
        add_gpos_kerning(font, pairs)
        kern_table = newTable("kern")
        kern_table.version = 0
        subtable = KernTable_format_0()
        subtable.version, subtable.coverage = 0, 1
        subtable.kernTable = dict(pairs)
        kern_table.kernTables = [subtable]
        font["kern"] = kern_table
    output.parent.mkdir(parents=True, exist_ok=True)
    font.save(output)
    outputs = [output]
    if web:
        for flavor in ("woff", "woff2"):
            webfont = TTFont(output, recalcTimestamp=False)
            webfont.flavor = flavor
            target = output.with_suffix(f".{flavor}")
            webfont.save(target)
            outputs.append(target)
    print(f"Built {source.relative_to(ROOT) if source.is_relative_to(ROOT) else source}: "
          f"{len(cmap)} characters, {len(glyphs)} glyphs, {len(pairs)} kerning pairs, scale {scale:g}")
    for target in outputs:
        print(f"  {target} ({target.stat().st_size:,} bytes)")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "sources/display/Tsing.bf",
                        help="Editable capital master")
    parser.add_argument("--output", type=Path, default=ROOT / ".cache/build/Tsing-master.ttf",
                        help="Internal TTF intermediate; final releases are built by build_text_family.py")
    parser.add_argument("--scale", type=float, help="Explicit source-to-font scale for diagnostics")
    args = parser.parse_args()
    source, output = args.source, args.output
    if output.suffix.lower() != ".ttf":
        parser.error("--output must have a .ttf suffix")
    build(source.resolve(), output.resolve(), web=False, scale=args.scale)


if __name__ == "__main__":
    main()
