"""Independently validate all seven Tsing Text releases and their web equivalents.

    python tools/validate_text_family.py

English-only coverage is an explicit allowlist, not inferred from the builder.
Every retained outline, metric and kerning pair is frozen against the selected
1.009 design. Checks include all cmap tables, unencoded glyph removal, the
editable lowercase sources, actual filled geometry and web/archive equivalence.
No Chinese source, source font cache or previous binary release is required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.cache/python'))
import pathops
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont

VERSION = '1.010'
CAP_HEIGHT = 720
X_HEIGHT = 560
STYLES = [('ExtraLight', 200), ('Light', 300), ('Regular', 400), ('Medium', 500),
          ('Bold', 700), ('ExtraBold', 800), ('Black', 900)]
WHITESPACE = {0x20, 0xA0}
EXPECTED_CODEPOINTS = frozenset(range(0x20, 0x7F)) | {
    0x00A0, 0x00A5, 0x00A9, 0x00F7, 0x2013, 0x2014,
    0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2212, 0x221E, 0x2248,
}
LOWERCASE = set(map(ord, 'abcdefghijklmnopqrstuvwxyz'))
LOWERCASE_TOPOLOGY = {char: (1, 0) for char in 'cfhklmnrstuvwxyz'}
LOWERCASE_TOPOLOGY.update({char: (1, 1) for char in 'abdegopq'})
LOWERCASE_TOPOLOGY.update({'i': (2, 0), 'j': (2, 0)})


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_archive():
    archive = ROOT / 'fonts/TsingText-family.zip'
    expected = {f'{format}/TsingText-{style}.{format}': ROOT / f'fonts/{format}/TsingText-{style}.{format}'
                for style, _ in STYLES for format in ('ttf', 'woff', 'woff2')}
    expected.update({'TsingText-family.ttc': ROOT / 'fonts/TsingText-family.ttc',
                     'OFL.txt': ROOT / 'licenses/TsingText-OFL.txt',
                     'tsing-text.css': ROOT / 'fonts/tsing-text.css',
                     'README.md': ROOT / 'docs/text-family.md'})
    with zipfile.ZipFile(archive) as packaged:
        require(packaged.testzip() is None, 'Family ZIP has a corrupt entry')
        names = packaged.namelist()
        require(len(names) == len(set(names)), 'Family ZIP has duplicate entries')
        require(set(names) == set(expected), 'Family ZIP has missing or unexpected entries')
        for name, source in expected.items():
            require(packaged.read(name) == source.read_bytes(), f'Family ZIP has a stale {name}')
    return {'entries': len(expected), 'bytes': archive.stat().st_size, 'sha256': digest(archive),
            'matchesCurrentFontsLicensesCssReadme': True}


def outline_signature(font, name):
    glyph = font['glyf'][name]
    coordinates, ends, flags = glyph.getCoordinates(font['glyf'])
    return (list(coordinates), list(ends), list(flags), font['hmtx'][name])


def nonlowercase_digest(font, codepoints, *, exclude_lowercase=True):
    """Hash every retained outline and metric without storing old binary fonts."""
    cmap = font.getBestCmap()
    signature = hashlib.sha256()
    for cp in [-1] + sorted(set(codepoints) - (LOWERCASE if exclude_lowercase else set())):
        name = '.notdef' if cp == -1 else cmap[cp]
        signature.update(json.dumps([cp, *outline_signature(font, name)],
                                    separators=(',', ':')).encode('ascii'))
        signature.update(b'\n')
    return signature.hexdigest()


def filled_path(font, name):
    path = pathops.Path()
    font.getGlyphSet()[name].draw(path.getPen())
    path.simplify(fix_winding=True, clockwise=True)
    return path


def topology_signature(path):
    return (sum(c.clockwise for c in path.contours),
            sum(not c.clockwise for c in path.contours))


def box_path(x0, y0, x1, y1):
    box = pathops.Path()
    box.moveTo(x0, y0)
    box.lineTo(x1, y0)
    box.lineTo(x1, y1)
    box.lineTo(x0, y1)
    box.close()
    return box


def vertical_ink_intervals(path, x, low, high):
    ink = pathops.op(path, box_path(x-.25, low, x+.25, high),
                     pathops.PathOp.INTERSECTION, clockwise=True)
    intervals = sorted((contour.bounds[1], contour.bounds[3]) for contour in ink.contours)
    merged = []
    for start, end in intervals:
        if merged and start <= merged[-1][1] + .01:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def vertical_ink_gap(path, x, low, high):
    """Measure a white passage between two strokes at a narrow vertical slice."""
    merged = vertical_ink_intervals(path, x, low, high)
    return max((second[0]-first[1] for first, second in zip(merged, merged[1:])), default=0)


def validate_english_repertoire(font, label):
    """Reject removed code points in every cmap and any leftover glyph."""
    cmap = font.getBestCmap()
    require(set(cmap) == EXPECTED_CODEPOINTS,
            f'{label}: expected exactly 109 English letters, digits, punctuation and symbols')
    for table in font['cmap'].tables:
        if table.isUnicode():
            require(set(table.cmap) == EXPECTED_CODEPOINTS,
                    f'{label}: unexpected Unicode coverage in cmap {table.platformID}/{table.platEncID}')
        else:
            require(set(table.cmap.values()) <= set(cmap.values()),
                    f'{label}: legacy cmap still exposes removed glyphs')
    require(set(font.getGlyphOrder()) == set(cmap.values()) | {'.notdef'},
            f'{label}: unencoded or removed glyphs remain in the font')
    require(font.getGlyphOrder()[0] == '.notdef', f'{label}: .notdef must be first')
    return {'characters': len(cmap), 'glyphs': len(font.getGlyphOrder()),
            'allCmapTablesChecked': len(font['cmap'].tables), 'noUnencodedGlyphs': True}


def validate_web_equivalent(font, web, style, format):
    label = format.upper()
    require(web.flavor == format, f'{style}: expected a {label} container')
    require(web.sfntVersion == font.sfntVersion, f'{style}: {label} SFNT version differs')
    require(web.getGlyphOrder() == font.getGlyphOrder(), f'{style}: {label} glyph order differs')
    require(web.getBestCmap() == font.getBestCmap(), f'{style}: {label} coverage differs')
    for name in font.getGlyphOrder():
        require(outline_signature(font, name) == outline_signature(web, name),
                f'{style} {name}: {label} outline/metric mismatch')
    required_tables = {'name', 'OS/2', 'hhea', 'kern', 'GPOS'}
    require(required_tables <= set(font.reader.keys()), f'{style}: missing required SFNT tables')
    checked_tables = sorted(font.reader.keys())
    require(set(web.reader.keys()) == set(checked_tables), f'{style}: {label} SFNT table set differs')
    # WOFF2 sets the standard lossless-compression flag. Container checksums
    # also change; every other head field and every remaining table must match.
    expected_flags = font['head'].flags | (0x0800 if format == 'woff2' else 0)
    require(web['head'].flags == expected_flags, f'{style}: {label} head flags differ')
    for tag in checked_tables:
        original, actual = font[tag].compile(font), web[tag].compile(web)
        if tag == 'head':
            original = original[:8] + b'\0\0\0\0' + original[12:]
            actual = actual[:8] + b'\0\0\0\0' + actual[12:]
            actual = actual[:16] + original[16:18] + actual[18:]
        require(original == actual, f'{style}: {label} {tag} table differs')
    return {'allGlyphsAndMetrics': True, 'identicalNormalizedSfntTables': checked_tables,
            'containerOnlyExceptions': ['head.checkSumAdjustment'] +
            (['head.flags.bit11'] if format == 'woff2' else [])}


def lowercase_style_checks(font, cmap, style):
    """Guard the shared right-angle construction, without freezing all points."""
    orthogonal = 'acefgijlostu'
    for char in orthogonal:
        glyph = font['glyf'][cmap[ord(char)]]
        points, ends, flags = glyph.getCoordinates(font['glyf'])
        require(all(flag & 1 for flag in flags), f'{style} {char}: unexpected curved corner')
        start = 0
        for end in ends:
            contour = list(points[start:end+1])
            for first, second in zip(contour, contour[1:]+contour[:1]):
                require(first[0] == second[0] or first[1] == second[1],
                        f'{style} {char}: diagonal corner conflicts with the square master')
            start = end+1
    for char in 'Oo':
        contours = list(filled_path(font, cmap[ord(char)]).contours)
        require(len(contours) == 2, f'{style} {char}: expected a rectangular frame')
        for contour in contours:
            x0, y0, x1, y1 = contour.bounds
            require(abs(contour.area-(x1-x0)*(y1-y0)) <= 1,
                    f'{style} {char}: frame has cut or curved corners')
    s = filled_path(font, cmap[ord('s')])
    x0, _, x1, _ = s.bounds
    waist = []
    for fraction in (.25, .50, .75):
        bands = vertical_ink_intervals(s, x0+(x1-x0)*fraction, X_HEIGHT*.28, X_HEIGHT*.72)
        center = [band for band in bands if band[0] <= X_HEIGHT/2 <= band[1]]
        require(len(center) == 1, f'{style} s: missing continuous middle stroke')
        waist.append(center[0])
    require(all(abs(level[0]-waist[0][0]) <= 1 and abs(level[1]-waist[0][1]) <= 1
                for level in waist), f'{style} s: middle stroke is slanted')
    k = filled_path(font, cmap[ord('k')])
    x0, _, x1, _ = k.bounds
    top = pathops.op(k, box_path(x0, CAP_HEIGHT-2, x1, CAP_HEIGHT),
                     pathops.PathOp.INTERSECTION, clockwise=True)
    stem_left, _, stem_right, _ = top.bounds
    above_xheight = pathops.op(k, box_path(x0, X_HEIGHT, x1, CAP_HEIGHT),
                               pathops.PathOp.INTERSECTION, clockwise=True)
    excess = pathops.op(above_xheight, box_path(stem_left, X_HEIGHT, stem_right, CAP_HEIGHT),
                        pathops.PathOp.XOR, clockwise=True)
    require(excess.area <= 1, f'{style} k: diagonal arms extend above the x-height')
    u = filled_path(font, cmap[ord('u')])
    x0, _, x1, _ = u.bounds
    tops = pathops.op(u, box_path(x0, X_HEIGHT-2, x1, X_HEIGHT),
                      pathops.PathOp.INTERSECTION, clockwise=True)
    contours = list(tops.contours)
    require(len(contours) == 2 and all(abs(c.bounds[3]-X_HEIGHT) <= 1 for c in contours),
            f'{style} u: upright tops do not both reach the x-height')
    return {'orthogonalLowercase': orthogonal, 'squareOoFrames': True,
            'horizontalSWaist': True, 'kArmsWithinXHeight': True, 'levelUUprights': True}


def lowercase_apertures(font, cmap, style):
    """Protect the small-size openings specifically reviewed for 1.003.

    These are vector clearance checks, not a claim that every rasterizer or
    tiny point size will be readable. Native-size specimens remain visual QA.
    """
    measured = {}
    for char, limit in [('a', 64), ('c', 160), ('e', 108), ('f', 96), ('g', 100)]:
        path = filled_path(font, cmap[ord(char)])
        x0, _, x1, _ = path.bounds
        width = x1-x0
        if char == 'a':
            # Sample the exposed upper mouth above the lower bowl, rather than
            # confusing the enclosed lower counter with this opening.
            gap = min(vertical_ink_gap(path, x0+width*fraction, X_HEIGHT*.35, X_HEIGHT)
                      for fraction in (.06, .08, .10, .12))
        elif char == 'c':
            gap = vertical_ink_gap(path, x1-1, 0, X_HEIGHT)
        elif char == 'e':
            # The lower terminal is set back by its corner cut. Sample just
            # inside it, below the upper counter, rather than the extreme right
            # edge where a thin weight legitimately has no lower stroke.
            gap = min(vertical_ink_gap(path, x1-width*fraction, 0, X_HEIGHT*.6)
                      for fraction in (.08, .10, .12))
        elif char == 'f':
            gap = vertical_ink_gap(path, x0+width*.75, X_HEIGHT*.6, CAP_HEIGHT)
        else:
            gap = vertical_ink_gap(path, x0+width*.4, -200, X_HEIGHT*.25)
        require(gap >= limit, f'{style} {char}: aperture {gap:.2f} is below {limit} UPM units')
        measured[char+'OpenPassage'] = round(gap, 3)
        if char in 'ae':
            holes = [contour for contour in path.contours if not contour.clockwise]
            height = min(contour.bounds[3]-contour.bounds[1] for contour in holes)
            minimum = 96 if char == 'a' else 84
            require(height >= minimum, f'{style} {char}: counter height {height:.2f} below {minimum}')
            measured[char+'CounterHeight'] = round(height, 3)
    for char in 'ij':
        outlines = [contour for contour in filled_path(font, cmap[ord(char)]).contours
                    if contour.clockwise]
        dots = [contour for contour in outlines if contour.bounds[1] > X_HEIGHT]
        body = [contour for contour in outlines if contour.bounds[1] <= X_HEIGHT]
        require(dots and body, f'{style} {char}: missing body or distinct dot')
        gap = min(c.bounds[1] for c in dots)-max(c.bounds[3] for c in body)
        require(gap >= 64, f'{style} {char}: dot clearance {gap:.2f} below 64 UPM units')
        measured[char+'DotClearance'] = round(gap, 3)
    return measured


def validate_lowercase_source(font, cmap, style):
    """Read the editable master and compare its 26 lowercase glyphs in memory."""
    from build_font import read_source
    source = ROOT / f'sources/text-latin/TsingText-{style}.bf'
    xml, glyphs = read_source(source)
    require(xml.findtext('version') == f'Version {VERSION}', f'{style}: stale BF source version')
    require(float(xml.findtext('horizontal/x-height'))*10 == X_HEIGHT,
            f'{style}: incorrect BF x-height')
    by_codepoint = {glyph.codepoint: glyph for glyph in glyphs}
    require(set(by_codepoint) - {None} == EXPECTED_CODEPOINTS,
            f'{style}: editable source retains removed characters or misses English coverage')
    maximum_error = 0
    for cp in sorted(LOWERCASE):
        glyph = by_codepoint[cp]
        path = glyph.path.transform(scaleX=10, scaleY=10, translateX=-glyph.left*10)
        path.simplify(fix_winding=True, clockwise=True)
        require(len(path) and path.area > 0, f'{style} U+{cp:04X}: empty BF lowercase')
        require(topology_signature(path) == LOWERCASE_TOPOLOGY[chr(cp)],
                f'{style} U+{cp:04X}: incorrect BF lowercase topology')
        require(round((glyph.right-glyph.left)*10) == font['hmtx'][cmap[cp]][0],
                f'{style} U+{cp:04X}: BF advance differs from the font')
        output = filled_path(font, cmap[cp])
        require(all(abs(a-b) <= 1 for a, b in zip(path.bounds, output.bounds)),
                f'{style} U+{cp:04X}: BF design zones differ from the font')
        delta = pathops.op(path, output, pathops.PathOp.XOR, clockwise=True)
        error = delta.area/output.area
        require(error <= .01, f'{style} U+{cp:04X}: BF outline differs beyond coordinate rounding')
        maximum_error = max(maximum_error, error)
    return {'glyphsChecked': len(LOWERCASE), 'sourceSha256': digest(source),
            'maximumOutlineXorFraction': round(maximum_error, 8), 'readOnly': True}


def gpos_pairs(font):
    """Read the explicit PairPos structure used by the original Latin master."""
    result = {}
    for lookup in font['GPOS'].table.LookupList.Lookup:
        require(lookup.LookupType == 2, 'Unexpected non-PairPos Latin GPOS lookup')
        for subtable in lookup.SubTable:
            require(subtable.Format == 1, 'Unexpected non-explicit Latin GPOS format')
            for left, pair_set in zip(subtable.Coverage.glyphs, subtable.PairSet):
                for pair in pair_set.PairValueRecord:
                    first = vars(pair.Value1) if pair.Value1 is not None else {}
                    second = vars(pair.Value2) if pair.Value2 is not None else {}
                    result[left, pair.SecondGlyph] = (first, second)
    return result


def validate_retained_design(font, style):
    baseline = json.loads((ROOT/'docs/english-baseline-1.009.json').read_text(encoding='utf-8'))
    points = baseline['codepoints']
    require(set(points) == EXPECTED_CODEPOINTS, 'English design baseline has unexpected coverage')
    outline_hash = nonlowercase_digest(font, points, exclude_lowercase=False)
    names = set(font.getGlyphOrder())
    raw_kern = font['kern'].kernTables[0].kernTable
    raw_gpos = gpos_pairs(font)
    require(all(a in names and b in names for a, b in set(raw_kern) | set(raw_gpos)),
            f'{style}: kerning references removed glyphs')
    kern = sorted([a, b, value] for (a, b), value in raw_kern.items())
    gpos = sorted([a, b, first, second] for (a, b), (first, second) in raw_gpos.items())
    kerning_hash = hashlib.sha256(json.dumps([kern, gpos], sort_keys=True,
                                           separators=(',', ':')).encode()).hexdigest()
    expected = baseline['faces'][style]
    require(outline_hash == expected['outlineMetricSha256'],
            f'{style}: a retained 1.009 outline or metric changed')
    require(kerning_hash == expected['kerningSha256'], f'{style}: retained 1.009 kerning changed')
    return {'characters': len(points), 'outlineMetricSha256': outline_hash,
            'kerningSha256': kerning_hash, 'sourceSha256': expected['sourceSha256']}


def latin_geometry(font, cmap, style, reference):
    glyphs = font.getGlyphSet()
    areas, topology = {}, {}
    original_cmap = reference.getBestCmap()
    for cp, original_name in original_cmap.items():
        if cp in WHITESPACE:
            continue
        name = cmap[cp]
        path = pathops.Path()
        glyphs[name].draw(path.getPen())
        contours = list(path.contours)
        require(all(c.area > .1 for c in contours), f'{style} U+{cp:04X}: degenerate contour')
        signed = AreaPen(None)
        path.draw(signed)
        clean = pathops.Path(path)
        clean.simplify(fix_winding=True, clockwise=True)
        require(abs(-signed.value - clean.area) <= max(1, clean.area * .0001),
                f'{style} U+{cp:04X}: inconsistent winding or overlapping ink')
        char = chr(cp)
        expected_topology = (LOWERCASE_TOPOLOGY[char] if cp in LOWERCASE else
                             topology_signature(filled_path(reference, original_name)))
        actual_topology = topology_signature(clean)
        require(actual_topology == expected_topology,
                f'{style} U+{cp:04X}: expected topology {expected_topology}, got {actual_topology}')
        topology[char] = list(actual_topology)
        if char in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789' or cp in LOWERCASE:
            areas[char] = round(clean.area, 4)
    return areas, topology


def inspect(path, style, weight, reference):
    font = TTFont(path, recalcTimestamp=False)
    cmap = font.getBestCmap()
    coverage_check = validate_english_repertoire(font, style)
    require(font['head'].unitsPerEm == 1000, f'{style}: incorrect UPM')
    require(font['OS/2'].usWeightClass == weight, f'{style}: incorrect weight metadata')
    require(font['OS/2'].sCapHeight == CAP_HEIGHT, f'{style}: incorrect cap height')
    require(font['OS/2'].sxHeight == X_HEIGHT, f'{style}: incorrect lowercase x-height')
    require(font['name'].getDebugName(5) == f'Version {VERSION}', f'{style}: incorrect version')
    require(abs(font['head'].fontRevision - float(VERSION)) < .00002,
            f'{style}: incorrect head revision')
    require(font['name'].getDebugName(16) == 'Tsing Text', f'{style}: incorrect family')
    require(font['name'].getDebugName(17) == style, f'{style}: incorrect style')
    require(font['name'].getDebugName(6) == f'TsingText-{style}', f'{style}: incorrect PostScript name')
    require(bool(font['head'].macStyle & 1) == (style == 'Bold'), f'{style}: broken legacy style linking')
    require(bool(font['OS/2'].fsSelection & 32) == (style == 'Bold'),
            f'{style}: inconsistent OS/2 bold style bit')
    require(font['OS/2'].fsSelection & 128, f'{style}: missing USE_TYPO_METRICS')
    require(font['OS/2'].sTypoAscender == 1050 and font['OS/2'].sTypoDescender == -350,
            f'{style}: inconsistent line metrics')
    require(font['gasp'].gaspRange == {65535: 10}, f'{style}: missing declared smoothing preference')
    points_by_name = {}
    for cp, name in cmap.items():
        points_by_name.setdefault(name, set()).add(cp)
    for name in font.getGlyphOrder():
        glyph = font['glyf'][name]
        require(not glyph.isComposite(), f'{style} {name}: undecomposed composite')
        advance, lsb = font['hmtx'][name]
        require(advance > 0, f'{style} {name}: invalid advance')
        if not glyph.numberOfContours:
            require(points_by_name.get(name, set()) <= WHITESPACE and name != '.notdef',
                    f'{style} {name}: empty visible glyph')
            continue
        coordinates, ends, flags = glyph.getCoordinates(font['glyf'])
        require(all(math.isfinite(x) and math.isfinite(y) for x, y in coordinates),
                f'{style} {name}: nonfinite coordinate')
        # TrueType's control box includes off-curve points. Curved parentheses
        # can place a control point outside the advance without painted ink
        # leaving it, so inspect exact curve extrema for such cases.
        if not (0 <= glyph.xMin <= glyph.xMax <= advance and
                -350 <= glyph.yMin <= glyph.yMax <= 1050):
            ink = pathops.Path()
            glyph.draw(ink.getPen(), font['glyf'])
            x_min, y_min, x_max, y_max = ink.bounds
            require(0 <= x_min <= x_max <= advance, f'{style} {name}: horizontal clipping')
            require(-350 <= y_min <= y_max <= 1050, f'{style} {name}: vertical clipping')
        require(lsb == glyph.xMin, f'{style} {name}: incorrect left bearing')
        require(all(b-a >= 3 for a, b in zip([-1] + list(ends[:-1]), ends)),
                f'{style} {name}: contour has fewer than three points')
    for cp in sorted(LOWERCASE):
        char = chr(cp)
        upper = ord(char.upper())
        require(cmap[cp] != cmap[upper] and
                outline_signature(font, cmap[cp]) != outline_signature(font, cmap[upper]),
                f'{style}: U+{cp:04X} is still an uppercase alias')
        shape = filled_path(font, cmap[cp])
        x_min, y_min, x_max, y_max = shape.bounds
        require(-201 <= y_min < y_max <= 721, f'{style} {char}: outside lowercase design zones')
        if char in 'acemnorsuvwxz':
            require(abs(y_min) <= 1 and abs(y_max-X_HEIGHT) <= 1,
                    f'{style} {char}: incorrect x-height/baseline')
        if char in 'bdfhkl':
            require(abs(y_min) <= 1 and abs(y_max-CAP_HEIGHT) <= 1,
                    f'{style} {char}: incorrect ascender/baseline')
        if char in 'gpqy':
            require(abs(y_min+200) <= 1 and abs(y_max-X_HEIGHT) <= 1,
                    f'{style} {char}: incorrect descender/x-height')
        if char == 'j':
            require(abs(y_min+200) <= 1, f'{style} j: missing descender')
        if char in 'ij':
            require(y_max > X_HEIGHT + 40, f'{style} {char}: dot/diacritic is missing')
    require(len({font['hmtx'][cmap[cp]][0] for cp in range(48, 58)}) == 1,
            f'{style}: figures are no longer tabular')
    # This reference is the released Regular, independently checked against
    # the frozen 1.009 design before any face is inspected. No old binary or
    # build cache is needed to validate a downloadable release.
    original = reference
    for cp, original_name in original.getBestCmap().items():
        if cp in LOWERCASE:
            continue
        require(font['hmtx'][cmap[cp]][0] == original['hmtx'][original_name][0],
                f'{style} U+{cp:04X}: original advance changed')
        if style == 'Regular':
            require(outline_signature(font, cmap[cp]) == outline_signature(original, original_name),
                    f'Regular U+{cp:04X}: original outline or bearings changed')
    if style == 'Regular':
        require(outline_signature(font, '.notdef') == outline_signature(original, '.notdef'),
                'Regular .notdef differs from the original')
    lowercase_names = {original.getBestCmap()[cp] for cp in LOWERCASE} | {cmap[cp] for cp in LOWERCASE}
    def retained_pairs(pairs):
        return {pair: value for pair, value in pairs.items()
                if not any(name in lowercase_names for name in pair)}
    kern = font['kern'].kernTables[0].kernTable
    pairs = gpos_pairs(font)
    require(retained_pairs(kern) == retained_pairs(original['kern'].kernTables[0].kernTable),
            f'{style}: existing kerning without lowercase changed')
    require(retained_pairs(pairs) == retained_pairs(gpos_pairs(original)),
            f'{style}: existing GPOS pairs without lowercase changed')
    require(set(kern) == set(pairs) and
            all(pairs[pair] == ({'XAdvance': value}, {}) for pair, value in kern.items()),
            f'{style}: GPOS and legacy kerning disagree')
    lowercase_pairs = {pair: amount for pair, amount in kern.items()
                       if any(name in lowercase_names for name in pair)}
    for (left, right), amount in lowercase_pairs.items():
        first = filled_path(font, left)
        second = filled_path(font, right).transform(translateX=font['hmtx'][left][0]+amount)
        overlap = pathops.op(first, second, pathops.PathOp.INTERSECTION, clockwise=True)
        require(overlap.area <= .1, f'{style}: kerning makes {left}/{right} overlap')
    latin_protection = validate_retained_design(font, style)
    areas, topology = latin_geometry(font, cmap, style, reference)
    apertures = lowercase_apertures(font, cmap, style)
    style_checks = lowercase_style_checks(font, cmap, style)
    source_check = validate_lowercase_source(font, cmap, style)
    web_check = {}
    for format in ('woff', 'woff2'):
        with TTFont(ROOT/f'fonts/{format}/TsingText-{style}.{format}', recalcTimestamp=False) as web:
            validate_english_repertoire(web, style + ' ' + format.upper())
            web_check[format] = validate_web_equivalent(font, web, style, format)
    return {'style': style, 'weight': weight, 'characters': len(cmap),
            'glyphsChecked': len(font.getGlyphOrder()), 'coverage': coverage_check,
            'lowercaseKerningPairsChecked': len(lowercase_pairs),
            'sha256': digest(path), 'webEquivalence': web_check,
            'retainedDesign': latin_protection,
            'latinLetterFigureInkAreas': areas, 'checkedTopology': topology,
            'lowercaseApertureUnits': apertures, 'lowercaseStyleChecks': style_checks,
            'editableLowercaseSource': source_check}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--latin-only', action='store_true',
                        help='Compatibility flag: the complete current release is English-only')
    parser.parse_args()
    declared = json.loads((ROOT/'docs/english-coverage.json').read_text(encoding='utf-8'))
    require(set(declared['codepoints']) == EXPECTED_CODEPOINTS,
            'Declared coverage does not match the independent English allowlist')
    with TTFont(ROOT/'fonts/ttf/TsingText-Regular.ttf', recalcTimestamp=False) as reference:
        validate_english_repertoire(reference, 'Regular reference')
        reference_protection = validate_retained_design(reference, 'Regular')
        reports = [inspect(ROOT/'fonts/ttf'/f'TsingText-{style}.ttf', style, weight, reference)
                   for style, weight in STYLES]
    for previous, current in zip(reports, reports[1:]):
        for char, area in current['latinLetterFigureInkAreas'].items():
            require(area > previous['latinLetterFigureInkAreas'][char],
                    f'{char}: ink does not increase from {previous["style"]} to {current["style"]}')
    output = ROOT/'docs/text-family-validation.json'
    report = {'passed': True, 'version': VERSION, 'capHeight': CAP_HEIGHT, 'xHeight': X_HEIGHT,
        'scope': 'Exactly 109 English letters, digits, punctuation and symbols; every cmap and glyph checked. All retained outlines, metrics and kerning match the selected 1.009 design. No Han, Chinese punctuation, fullwidth characters, non-English letters or unencoded glyphs remain. Geometry, lowercase style, apertures, editable sources, both WOFF and WOFF2 outlines and all normalized SFNT tables, and current 25-file ZIP contents are independently validated. The frozen final Regular is the same-skeleton reference; no old display release or build cache is required.',
        'regularReferenceRetainedDesign': reference_protection,
        'weights': reports, 'archive': validate_archive()}
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: seven real weights, {len(EXPECTED_CODEPOINTS)} English characters each, retained outlines/metrics/kerning, valid counters, matching webfonts and ZIP; {output.relative_to(ROOT)}')


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, KeyError, OSError, ValueError, zipfile.BadZipFile) as error:
        print(f'FAIL: {error}', file=sys.stderr)
        raise SystemExit(1)
