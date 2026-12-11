"""Package the released seven weights in a single installable TTC.

    python tools/build_collection.py

This is a collection of static faces, not a variable font. Outlines, names,
weight classes and layout tables are copied from the existing TTF files.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.cache/python'))
from fontTools.ttLib import TTCollection, TTFont

STYLES = [('ExtraLight', 200), ('Light', 300), ('Regular', 400),
          ('Medium', 500), ('Bold', 700), ('ExtraBold', 800), ('Black', 900)]


def build_collection():
    collection = TTCollection()
    sources = []
    expected_order = None
    expected_cmap = None
    version = None
    try:
        for style, weight in STYLES:
            path = ROOT / 'fonts/ttf' / f'TsingText-{style}.ttf'
            font = TTFont(path, recalcTimestamp=False, recalcBBoxes=False)
            collection.fonts.append(font)
            current_version = font['name'].getDebugName(5)
            if version is None:
                version = current_version
                expected_order = font.getGlyphOrder()
                expected_cmap = font.getBestCmap()
            if (font['OS/2'].usWeightClass != weight or
                    font['name'].getDebugName(16) != 'Tsing Text' or
                    font['name'].getDebugName(17) != style or
                    current_version != version or
                    font.getGlyphOrder() != expected_order or
                    font.getBestCmap() != expected_cmap):
                raise ValueError(f'{path.name}: inconsistent family metadata or coverage')
            sources.append({'style': style, 'weight': weight,
                            'file': 'ttf/' + path.name,
                            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        target = ROOT / 'fonts/TsingText-family.ttc'
        # Finish the new collection before replacing the downloadable file.
        # This also avoids truncating a font while a reader is inspecting it.
        pending = target.with_name('TsingText-family.building.ttc')
        collection.save(pending, shareTables=True)
        pending.replace(target)
    finally:
        collection.close()
    report = {'format': 'OpenType Font Collection (TTC)',
              'variable': False, 'version': version,
              'faces': sources, 'bytes': target.stat().st_size,
              'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}
    (ROOT / 'docs/text-collection-build.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'TTC: {len(sources)} unchanged static faces, {target.stat().st_size:,} bytes; {target.name}')
    return report


if __name__ == '__main__':
    build_collection()
