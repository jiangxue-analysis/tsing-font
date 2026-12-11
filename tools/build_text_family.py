"""Build Tsing Text's seven real weights without changing the display masters.

Capitals derive directly from the selected 2.000 master. Regular keeps their
exact outlines and spacing; the other weights preserve their wide proportions.
Lowercase has its own readable skeleton. Version 1.010 contains only English
letters, digits and the original Western punctuation and symbols.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.cache/python'))
import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont, newTable
from fontTools.misc.roundTools import otRound
from build_font import SourceGlyph, read_source, make_glyf, add_gpos_kerning, build as build_master
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0
from lowercase_design import LOWERCASE, X_HEIGHT, draw_lowercase, lowercase_kerning
from build_collection import build_collection
from birdfont_export import CubicPen, birdfont_paths
from english_charset import ENGLISH_CODEPOINTS

# Offset the selected first-round contours; 400 is the untouched master.
WEIGHTS = [('ExtraLight',200,-22),('Light',300,-11),('Regular',400,0),
           ('Medium',500,12),('Bold',700,30),('ExtraBold',800,46),('Black',900,62)]
CAP = 720
ASCENT, DESCENT = 1050, -350
VERSION = '1.010'
MASTER_SOURCE = ROOT / 'sources/display/Tsing.bf'
MASTER_PATH = ROOT / '.cache/build/Tsing-master.ttf'
# Tiny symbol counters/parts need less expansion than the full-size alphabet.
# These conservative limits were measured against the original topology.
POSITIVE_LIMITS = {'*':14, '%':18, '"':30, '“':30, '”':30,
                   '$':45,
                   '@':48, '©':48, '…':48, '&':50, '{':38, '}':38,
                   '(':52, ')':52}
NEGATIVE_LIMITS = {'*':7, '{':18, '}':18}


def outline_offset(path, amount):
    if not amount or not len(path):
        return pathops.Path(path)
    edge = pathops.Path(path)
    edge.stroke(abs(amount)*2, pathops.LineCap.BUTT_CAP,
                pathops.LineJoin.MITER_JOIN, 2)
    return pathops.op(path, edge,
                      pathops.PathOp.UNION if amount > 0 else pathops.PathOp.DIFFERENCE,
                      fix_winding=True, clockwise=True)


def preserve_frame(path, original, char):
    # Keep the first-round letter proportions and baseline. A single upright
    # such as I must stay free to gain weight; fitting its width would undo it.
    # The unencoded missing-glyph box keeps its original frame at every weight.
    alphabet = char == '' or (char.isascii() and char.isalnum())
    if not alphabet or not len(path):
        return path
    x0,y0,x1,y1 = original.bounds
    a,b,c,d = path.bounds
    sx = (x1-x0)/(c-a) if x1-x0 > 400 else 1
    sy = (y1-y0)/(d-b) if y1-y0 > 500 else 1
    tx = x0-a*sx if sx != 1 else 0
    ty = y0-b*sy if sy != 1 else 0
    return path.transform(scaleX=sx,scaleY=sy,translateX=tx,translateY=ty)


def latin_outlines(offset):
    _, source = read_source(MASTER_SOURCE)
    master = TTFont(MASTER_PATH)
    glyphset = master.getGlyphSet()
    result = {}
    for glyph in source:
        char = chr(glyph.codepoint) if glyph.codepoint is not None else ''
        if glyph.codepoint in LOWERCASE:
            path, advance = draw_lowercase(char, offset)
            result[glyph.name] = (glyph.codepoint, path, advance)
            continue
        path = pathops.Path()
        glyphset[glyph.name].draw(path.getPen())
        amount = offset
        if amount > 0:
            amount *= POSITIVE_LIMITS.get(char,62)/62
        elif amount < 0:
            amount *= NEGATIVE_LIMITS.get(char,22)/22
        derived = preserve_frame(outline_offset(path,amount),path,char)
        result[glyph.name] = (glyph.codepoint,derived,master['hmtx'][glyph.name][0])
    return result


def names(style):
    label={'ExtraLight':'ExtraLight','ExtraBold':'ExtraBold'}.get(style,style)
    legacy_family='Tsing Text' if style in ('Regular','Bold') else f'Tsing Text {label}'
    legacy_style=style if style in ('Regular','Bold') else 'Regular'
    return {'familyName':legacy_family,'styleName':legacy_style,
            'typographicFamily':'Tsing Text','typographicSubfamily':label,
            'fullName':f'Tsing Text {label}','psName':f'TsingText-{style}',
            'uniqueFontIdentifier':f'TsingText-{style}-{VERSION}', 'version':f'Version {VERSION}',
            0:'Copyright 2024-2026 Jiangxue.org & Iepn.',
            8:'Jiangxue Academy',9:'Iepn; Tsing Text adaptations',
            10:'Wide geometric English typeface with independent lowercase and seven real weights. English letters, digits and Western punctuation. Retained outlines and kerning match the selected 1.009 Latin design.',
            13:(ROOT/'licenses/TsingText-OFL.txt').read_text(encoding='utf-8'),14:'https://openfontlicense.org/'}


def build_weight(style,weight,offset,*,latin_only=False,from_sources=False):
    if from_sources:
        _, glyphs=read_source(ROOT/'sources/text-latin'/f'TsingText-{style}.bf')
        outlines={g.name:(g.codepoint,g.path.transform(scaleX=10,scaleY=10,translateX=-g.left*10),round((g.right-g.left)*10)) for g in glyphs}
    else:outlines=latin_outlines(offset)
    master=TTFont(MASTER_PATH)
    cmap={};glyf={};metrics={}
    for name,(cp,p,advance) in outlines.items():
        if weight==400 and not from_sources and cp not in LOWERCASE:
            glyf[name]=copy.deepcopy(master['glyf'][name]);metrics[name]=master['hmtx'][name]
        else:
            glyf[name],metrics[name]=make_glyf(SourceGlyph(cp,name,0,advance,p),1)
        if cp is not None:cmap[cp]=name
    if set(cmap) != ENGLISH_CODEPOINTS:
        raise ValueError('Release source must match the 109-character English repertoire')
    builder=FontBuilder(1000,isTTF=True);builder.setupGlyphOrder(list(glyf));builder.setupCharacterMap(cmap)
    builder.setupGlyf(glyf);builder.setupHorizontalMetrics(metrics)
    builder.setupHorizontalHeader(ascent=ASCENT,descent=DESCENT,lineGap=0)
    builder.setupNameTable(names(style));bold=style=='Bold'
    builder.setupOS2(version=4,usWeightClass=weight,usWidthClass=5,fsType=0,
                     fsSelection=128|(32 if bold else 64),sTypoAscender=ASCENT,sTypoDescender=DESCENT,
                     sTypoLineGap=0,usWinAscent=ASCENT,usWinDescent=-DESCENT,
                     sxHeight=X_HEIGHT,sCapHeight=CAP,achVendID='TSNG')
    builder.setupPost(underlinePosition=-120,underlineThickness=round(max(30,(90+2*offset)*.6)));builder.setupMaxp()
    font=builder.font;font['head'].macStyle=1 if bold else 0;font['head'].fontRevision=float(VERSION)
    font['head'].created=font['head'].modified=3865881600;font.recalcTimestamp=False
    gasp=newTable('gasp');gasp.version=1;gasp.gaspRange={65535:10};font['gasp']=gasp
    lower_names = {cmap[cp] for cp in LOWERCASE}
    pairs = {pair: amount for pair, amount in master['kern'].kernTables[0].kernTable.items()
             if not (set(pair) & lower_names)}
    pairs.update(lowercase_kerning(cmap))
    add_gpos_kerning(font,pairs)
    kern = newTable('kern'); kern.version = 0
    sub = KernTable_format_0(); sub.version = 0; sub.coverage = 1; sub.kernTable = pairs
    kern.kernTables = [sub]; font['kern'] = kern
    target=ROOT/'fonts/ttf'/f'TsingText-{style}.ttf'
    target.parent.mkdir(parents=True,exist_ok=True);font.save(target)
    web_sizes = {}
    for flavor in ('woff', 'woff2'):
        web_target = ROOT/'fonts'/flavor/f'TsingText-{style}.{flavor}'
        web_target.parent.mkdir(parents=True, exist_ok=True)
        with TTFont(target, recalcTimestamp=False) as web:
            web.flavor = flavor
            web.save(web_target)
        web_sizes[flavor + 'Bytes'] = web_target.stat().st_size
    # Export a master only when generating geometry. Source builds must preserve
    # the edited input, including editor metadata, versions and hidden layers.
    if not from_sources:
        xml=ET.Element('font')
        for tag,value in [('format','4.33'),('name','Tsing Text'),('subfamily',style),('weight',str(weight)),
                          ('units_per_em','1000'),('version','Version '+VERSION),('postscript_name','TsingText-'+style)]:ET.SubElement(xml,tag).text=value
        horizontal=ET.SubElement(xml,'horizontal')
        for key,value in [('top_limit',105),('top_position',72),('x-height',X_HEIGHT/10),('base_line',0),('bottom_position',-35),('bottom_limit',-35),('line_gap',0)]:ET.SubElement(horizontal,key).text=str(value)
        for name,(cp,p,advance) in outlines.items():
            collection=ET.SubElement(xml,'collection',{'unicode':f'U+{cp:X}'} if cp is not None else {'name':name})
            ET.SubElement(collection,'selected',{'id':'0'});g=ET.SubElement(collection,'glyph',{'id':'0','left':'0','right':f'{advance/10:g}','zero_width':'false'})
            layer=ET.SubElement(g,'layer',{'name':'Layer','visible':'true'})
            recording=RecordingPen();p.draw(CubicPen(recording))
            for data in birdfont_paths(recording.value):ET.SubElement(layer,'path',{'data':data})
        source=ROOT/'sources/text-latin'/f'TsingText-{style}.bf';source.parent.mkdir(parents=True,exist_ok=True)
        ET.indent(xml,space='\t');ET.ElementTree(xml).write(source,encoding='utf-8',xml_declaration=True)
    print(f'{style}: {len(cmap)} characters; {target.name} {target.stat().st_size:,} bytes',flush=True)
    return {'style':style,'weight':weight,'masterOffset':offset,'latinDesign':'Tsing 2.000 capitals; original geometric lowercase','characters':len(cmap),
            'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'ttfBytes':target.stat().st_size, **web_sizes,
            'repertoire':'English letters, digits, Western punctuation and symbols'}


def package_family():
    """Refresh the download bundle without rebuilding the released outlines."""
    target = ROOT/'fonts/TsingText-family.zip'
    temporary = target.with_name('TsingText-family.building.zip')
    with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED) as archive:
        for style,*_ in WEIGHTS:
            for flavor in ('ttf','woff','woff2'):
                f=ROOT/'fonts'/flavor/f'TsingText-{style}.{flavor}'
                archive.write(f,f'{flavor}/{f.name}')
        archive.write(ROOT/'fonts/TsingText-family.ttc','TsingText-family.ttc')
        archive.write(ROOT/'licenses/TsingText-OFL.txt','OFL.txt')
        archive.write(ROOT/'fonts/tsing-text.css','tsing-text.css')
        archive.write(ROOT/'docs/text-family.md','README.md')
    temporary.replace(target)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--latin-only',action='store_true',help='Compatibility option; all builds are now English-only');parser.add_argument('--style',choices=[w[0] for w in WEIGHTS])
    parser.add_argument('--from-sources',action='store_true',help='Rebuild from edited sources/text-latin/*.bf rather than regenerate Latin geometry')
    parser.add_argument('--package-only',action='store_true',help='Package the existing seven TTFs as a TTC and refresh the full download ZIP without redrawing glyphs')
    parser.add_argument('--jobs',type=int,choices=range(1,8),default=1,help='Number of independent weight builds to run concurrently (1–7)')
    args=parser.parse_args();reports=[]
    if args.package_only:
        if args.latin_only or args.style or args.from_sources:
            parser.error('--package-only cannot be combined with outline build options')
        build_collection()
        package_family()
        return
    # Build the shared master once before concurrent weight generation.
    build_master(MASTER_SOURCE, MASTER_PATH, web=False)
    selected=[entry for entry in WEIGHTS if not args.style or entry[0]==args.style]
    if args.jobs>1 and len(selected)>1:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            jobs=[pool.submit(build_weight,style,weight,offset,latin_only=args.latin_only,from_sources=args.from_sources)
                  for style,weight,offset in selected]
            reports=[job.result() for job in jobs]
    else:
        reports=[build_weight(style,weight,offset,latin_only=args.latin_only,from_sources=args.from_sources)
                 for style,weight,offset in selected]
    if not args.style:
        report={'family':'Tsing Text','version':VERSION,'capHeight':CAP,'xHeight':X_HEIGHT,'ascender':ASCENT,'descender':DESCENT,
                'scope':'English-only release: 109 codepoints. Retained English outlines, metrics and kerning match 1.009. No Han, CJK punctuation, fullwidth forms or non-English letters.',
                'weights':reports}
        (ROOT/'docs/text-family-build.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        build_collection()
        package_family()


if __name__=='__main__':main()
