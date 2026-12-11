"""Check the static production site using only the Python standard library.

    python tools/check_site.py

This checks the files browsers receive, including the real TTF character map.
It does not require a server, third-party packages, or a font installation.
Run the release validator separately for decoded cross-format equivalence.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
CANONICAL = "https://font.jiangxue.org/"
TEXT_WEIGHTS = {200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium",
                700: "Bold", 800: "ExtraBold", 900: "Black"}
TEXT_VERSION = "1.010"
TEXT_CACHE_VERSION = "1.010-final"
ENGLISH_CODEPOINTS = set(range(0x20, 0x7F)) | {
    0x00A0, 0x00A5, 0x00A9, 0x00F7, 0x2013, 0x2014, 0x2018,
    0x2019, 0x201C, 0x201D, 0x2026, 0x2212, 0x221E, 0x2248}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
CSS_URL = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.I | re.S)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


@dataclass
class Element:
    tag: str
    attrs: dict[str, str]
    children: list["Element | str"] = field(default_factory=list)

    def text(self) -> str:
        return "".join(child if isinstance(child, str) else child.text() for child in self.children)

    def descendants(self):
        yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.descendants()


class Document(HTMLParser):
    def __init__(self, source: str):
        super().__init__(convert_charrefs=True)
        self.root = Element("document", {})
        self.stack = [self.root]
        self.doctype = False
        self.feed(source)
        self.close()

    def handle_decl(self, decl: str):
        if decl.lower() == "doctype html":
            self.doctype = True

    def handle_starttag(self, tag, attrs):
        node = Element(tag, {key: value or "" for key, value in attrs})
        self.stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)

    def nodes(self, tag: str | None = None):
        return [node for node in self.root.descendants() if tag is None or node.tag == tag]


def local_reference(value: str, owner: Path) -> Path | None:
    """Resolve the URL as the browser does while prohibiting repo escapes."""
    parsed = urlsplit(value.strip())
    if parsed.scheme or parsed.netloc:
        require(parsed.scheme.lower() not in {"javascript", "vbscript"}, f"Executable URL in {owner.name}: {value}")
        return None
    path = unquote(parsed.path)
    if not path:
        return owner
    require(not path.startswith(("/", "\\")), f"Root-relative URL breaks file:// use in {owner.name}: {value}")
    require("\\" not in path, f"Use URL path separators in {owner.name}: {value}")
    target = (owner.parent / path).resolve()
    require(target.is_relative_to(ROOT), f"Reference escapes repository in {owner.name}: {value}")
    require(target.is_file(), f"Missing local file referenced by {owner.relative_to(ROOT)}: {value}")
    return target


def sfnt_tables(data: bytes, font_offset: int = 0) -> dict[str, tuple[int, int]]:
    require(0 <= font_offset <= len(data) - 12, "SFNT header exceeds font bounds")
    require(data[font_offset:font_offset + 4] in {b"\x00\x01\x00\x00", b"OTTO"}, "Invalid SFNT signature")
    count = struct.unpack_from(">H", data, font_offset + 4)[0]
    require(font_offset + 12 + count * 16 <= len(data), "SFNT table directory exceeds font bounds")
    tables = {}
    for index in range(count):
        tag, _, offset, length = struct.unpack_from(">4sIII", data, font_offset + 12 + 16 * index)
        require(offset + length <= len(data), f"Invalid {tag!r} table bounds")
        tables[tag.decode("ascii")] = (offset, length)
    return tables


def ttf_glyph_map(data: bytes, tables: dict[str, tuple[int, int]]) -> dict[int, int]:
    offset, length = tables["cmap"]
    cmap = data[offset:offset + length]
    count = struct.unpack_from(">H", cmap, 2)[0]
    mapping: dict[int, int] = {}
    for index in range(count):
        platform, encoding, suboffset = struct.unpack_from(">HHI", cmap, 4 + index * 8)
        if platform != 0 and (platform != 3 or encoding not in {1, 10}):
            continue
        subtable = cmap[suboffset:]
        form = struct.unpack_from(">H", subtable)[0]
        if form == 4:
            segments = struct.unpack_from(">H", subtable, 6)[0] // 2
            end_offset = 14
            start_offset = end_offset + 2 * segments + 2
            delta_offset = start_offset + 2 * segments
            range_offset = delta_offset + 2 * segments
            for segment in range(segments):
                end = struct.unpack_from(">H", subtable, end_offset + 2 * segment)[0]
                start = struct.unpack_from(">H", subtable, start_offset + 2 * segment)[0]
                delta = struct.unpack_from(">h", subtable, delta_offset + 2 * segment)[0]
                relative = struct.unpack_from(">H", subtable, range_offset + 2 * segment)[0]
                for codepoint in range(start, min(end, 0xFFFE) + 1):
                    if relative:
                        glyph_offset = range_offset + 2 * segment + relative + 2 * (codepoint - start)
                        glyph = struct.unpack_from(">H", subtable, glyph_offset)[0]
                        glyph = ((glyph + delta) & 0xFFFF) if glyph else 0
                    else:
                        glyph = (codepoint + delta) & 0xFFFF
                    if glyph:
                        mapping[codepoint] = glyph
        elif form == 12:
            group_count = struct.unpack_from(">I", subtable, 12)[0]
            for group in range(group_count):
                start, end, glyph = struct.unpack_from(">III", subtable, 16 + group * 12)
                require(end <= 0x10FFFF, "Invalid Unicode range in TTF cmap")
                mapping.update((point, glyph + point - start) for point in range(start + (glyph == 0), end + 1))
    require(set(range(32, 127)) <= mapping.keys(), "TTF lacks complete printable ASCII coverage")
    return mapping


def ttf_cmap(data: bytes, tables: dict[str, tuple[int, int]]) -> set[int]:
    return set(ttf_glyph_map(data, tables))


def ttf_glyph_outline(data: bytes, tables: dict[str, tuple[int, int]], glyph: int) -> bytes:
    """Read one encoded glyf record to reject duplicated capital outlines."""
    head, _ = tables["head"]
    long_loca = struct.unpack_from(">h", data, head + 50)[0]
    require(long_loca in {0, 1}, "Invalid loca format")
    loca, _ = tables["loca"]
    entry_size = 4 if long_loca else 2
    start, end = struct.unpack_from(">II" if long_loca else ">HH", data, loca + glyph * entry_size)
    if not long_loca:
        start, end = start * 2, end * 2
    glyf, length = tables["glyf"]
    require(0 <= start < end <= length, "Expected a nonempty lowercase outline")
    return data[glyf + start:glyf + end]


def ttf_names(data: bytes, tables: dict[str, tuple[int, int]], wanted_id: int) -> set[str]:
    start, length = tables["name"]
    names = data[start:start + length]
    _, count, strings = struct.unpack_from(">HHH", names)
    values = set()
    for index in range(count):
        platform, _, _, name_id, size, offset = struct.unpack_from(">HHHHHH", names, 6 + index * 12)
        if name_id == wanted_id:
            raw = names[strings + offset:strings + offset + size]
            values.add(raw.decode("utf-16-be" if platform in {0, 3} else "mac_roman"))
    return values


def ttf_version(data: bytes, tables: dict[str, tuple[int, int]]) -> set[str]:
    return ttf_names(data, tables, 5)


def check_fonts() -> set[int]:
    for name in ("Tsing.ttf", "Tsing.woff", "Tsing.woff2"):
        require(not (ROOT / name).exists(), f"Remove obsolete root font: {name}")
    manifest = json.loads((ROOT / "docs/english-coverage.json").read_text(encoding="utf-8"))
    require(set(manifest["codepoints"]) == ENGLISH_CODEPOINTS,
            "English coverage manifest differs from the final repertoire")
    expected_files = {f"{extension}/TsingText-{style}.{extension}"
                      for style in TEXT_WEIGHTS.values() for extension in ("ttf", "woff", "woff2")}
    expected_files |= {"TsingText-family.ttc", "TsingText-family.zip", "tsing-text.css"}
    actual_files = {path.relative_to(ROOT / "fonts").as_posix()
                    for path in (ROOT / "fonts").rglob("*") if path.is_file()}
    require(actual_files == expected_files,
            f"Final fonts directory differs: missing={sorted(expected_files - actual_files)}, extra={sorted(actual_files - expected_files)}")
    return ENGLISH_CODEPOINTS


def check_text_fonts(expected_cmap: set[int]) -> None:
    """Check the released family itself, not just CSS font-weight labels."""
    outlines = set()
    files = {}
    for weight, style in TEXT_WEIGHTS.items():
        stem = f"TsingText-{style}"
        path = ROOT / "fonts" / "ttf" / f"{stem}.ttf"
        require(path.is_file(), f"Missing Text weight: {path.relative_to(ROOT)}")
        data = path.read_bytes()
        tables = sfnt_tables(data)
        require(ttf_names(data, tables, 16) == {"Tsing Text"}, f"{stem}: wrong typographic family")
        require(ttf_names(data, tables, 17) == {style}, f"{stem}: wrong typographic subfamily")
        require(f"Version {TEXT_VERSION}" in ttf_version(data, tables), f"{stem}: unexpected version")
        require(ttf_cmap(data, tables) == expected_cmap, f"{stem}: Text and browser coverage differ")
        mapping = ttf_glyph_map(data, tables)
        for lowercase in "abcdefghijklmnopqrstuvwxyz":
            lower_glyph = mapping[ord(lowercase)]
            upper_glyph = mapping[ord(lowercase.upper())]
            require(lower_glyph != upper_glyph, f"{stem}: {lowercase} still maps to its capital")
            require(ttf_glyph_outline(data, tables, lower_glyph) != ttf_glyph_outline(data, tables, upper_glyph),
                    f"{stem}: {lowercase} duplicates its capital outline")
        os2_offset, _ = tables["OS/2"]
        require(struct.unpack_from(">H", data, os2_offset + 4)[0] == weight,
                f"{stem}: CSS weight does not match the actual font")
        glyf_offset, glyf_length = tables["glyf"]
        outlines.add(hashlib.sha256(data[glyf_offset:glyf_offset + glyf_length]).hexdigest())
        files[f"ttf/{path.name}"] = data
        for extension, signature in (("woff", b"wOFF"), ("woff2", b"wOF2")):
            web_path = ROOT / "fonts" / extension / f"{stem}.{extension}"
            web_data = web_path.read_bytes()
            require(web_data[:4] == signature and struct.unpack_from(">I", web_data, 8)[0] == len(web_data),
                    f"Invalid webfont: {web_path.name}")
            require(struct.unpack_from(">H", web_data, 12)[0] == len(tables),
                    f"{web_path.name}: webfont table count differs from its TTF")
            files[f"{extension}/{web_path.name}"] = web_data
    require(len(outlines) == len(TEXT_WEIGHTS), "Text weights must contain seven distinct real outlines")
    # The downloadable bundle must contain exactly the same release binaries.
    with zipfile.ZipFile(ROOT / "fonts" / "TsingText-family.zip") as archive:
        require(set(archive.namelist()) == set(files) | {"OFL.txt", "README.md", "tsing-text.css", "TsingText-family.ttc"},
                "Text family ZIP must contain only the 25 final release files")
        require(archive.read("OFL.txt") == (ROOT / "licenses/TsingText-OFL.txt").read_bytes(),
                "Text family ZIP lacks the current font license")
        require("SourceHanSans-OFL.txt" not in archive.namelist(), "English-only bundle must not include obsolete Chinese resources")
        for name, data in files.items():
            require(name in archive.namelist() and archive.read(name) == data,
                    f"Text family ZIP has stale or missing {name}")
        require(archive.read("tsing-text.css") == (ROOT / "fonts" / "tsing-text.css").read_bytes(),
                "Text family ZIP must include the current webfont stylesheet")
        require(archive.read("README.md") == (ROOT / "docs/text-family.md").read_bytes(),
                "Text family ZIP must include the current family notes")
    package_css = ROOT / "fonts/tsing-text.css"
    for match in CSS_URL.finditer(package_css.read_text(encoding="utf-8")):
        local_reference(match.group(2), package_css)


def check_text_collection(expected_cmap: set[int]) -> None:
    """Check the installable collection's seven real SFNT faces and coverage."""
    path = ROOT / "fonts" / "TsingText-family.ttc"
    data = path.read_bytes()
    require(len(data) >= 12 and data[:4] == b"ttcf", "TsingText-family.ttc must be a real font collection")
    version, count = struct.unpack_from(">II", data, 4)
    require(version in {0x00010000, 0x00020000}, "Unsupported TTC header version")
    require(count == len(TEXT_WEIGHTS), "TTC must contain all seven static weights")
    directory_end = 12 + 4 * count
    require(directory_end <= len(data), "Truncated TTC face directory")
    offsets = struct.unpack_from(f">{count}I", data, 12)
    require(len(set(offsets)) == count and all(offset >= directory_end for offset in offsets),
            "TTC must contain seven distinct face directories")
    seen_weights = set()
    for offset in offsets:
        tables = sfnt_tables(data, offset)
        os2_offset, _ = tables["OS/2"]
        weight = struct.unpack_from(">H", data, os2_offset + 4)[0]
        require(weight in TEXT_WEIGHTS and weight not in seen_weights, f"Unexpected or duplicate TTC weight {weight}")
        require(ttf_names(data, tables, 16) == {"Tsing Text"}, f"TTC weight {weight}: wrong family")
        require(ttf_names(data, tables, 17) == {TEXT_WEIGHTS[weight]}, f"TTC weight {weight}: wrong style")
        require(f"Version {TEXT_VERSION}" in ttf_version(data, tables), f"TTC weight {weight}: wrong font version")
        require(ttf_cmap(data, tables) == expected_cmap, f"TTC weight {weight}: character coverage differs")
        seen_weights.add(weight)
    with zipfile.ZipFile(ROOT / "fonts" / "TsingText-family.zip") as archive:
        require(archive.read(path.name) == data, "Complete resource ZIP must include the current TTC")


def check_metadata(document: Document):
    require(document.doctype, "Missing HTML5 doctype")
    html = document.nodes("html")
    require(len(html) == 1 and html[0].attrs.get("lang") == "en", "Set the English page language")
    require(not re.search(r"[\u2E80-\u303F\u3400-\u9FFF\uF900-\uFAFF\uFF00-\uFFEF]", document.root.text()), "Remove Chinese text and full-width punctuation from the page")
    title = document.nodes("title")
    require(len(title) == 1 and "tsing" in title[0].text().lower(), "Add a unique Tsing page title")
    meta = {node.attrs.get("name", "").lower(): node.attrs.get("content", "") for node in document.nodes("meta")}
    require(bool(meta.get("description", "").strip()), "Missing nonempty description")
    require("width=device-width" in meta.get("viewport", ""), "Missing responsive viewport")
    canonical = [node for node in document.nodes("link") if "canonical" in node.attrs.get("rel", "").split()]
    require(len(canonical) == 1 and canonical[0].attrs.get("href") == CANONICAL, "Canonical must match font.jiangxue.org")
    h1 = document.nodes("h1")
    require(len(h1) == 1 and h1[0].text().strip(), "Use one visible, nonempty H1")
    require(len(document.nodes("main")) == 1, "Use one semantic main element")
    require(document.nodes("header") and document.nodes("footer"), "Use semantic header and footer")
    ids = [node.attrs["id"] for node in document.nodes() if "id" in node.attrs]
    require(len(ids) == len(set(ids)), "Duplicate HTML id")
    for node in document.nodes():
        classes = node.attrs.get("class", "").split()
        require("bot" not in classes, "Remove the hidden SEO bot content")
        if node.tag == "h1":
            require("hidden" not in node.attrs and node.attrs.get("aria-hidden") != "true", "H1 must be visible")
            require(not re.search(r"(?:display\s*:\s*none|color\s*:\s*transparent|visibility\s*:\s*hidden)", node.attrs.get("style", ""), re.I), "H1 must be visible")
        if node.tag == "img":
            require("alt" in node.attrs, "Images require alt text")
    require(not document.nodes("base"), "A base URL would break file:// portability")


def check_references(document: Document, html_path: Path) -> tuple[list[str], dict[Path, str]]:
    ids = {node.attrs["id"] for node in document.nodes() if "id" in node.attrs}
    downloads = []
    stylesheets: dict[Path, str] = {}
    for node in document.nodes():
        for attribute in ("href", "src", "poster"):
            if attribute not in node.attrs:
                continue
            value = node.attrs[attribute]
            require("img/home.svg" not in value.replace("\\", "/"), "Replace the old screenshot specimen with actual text")
            target = local_reference(value, html_path)
            parsed = urlsplit(value)
            if target == html_path and parsed.fragment:
                require(unquote(parsed.fragment) in ids, f"Missing anchor target: {value}")
            if node.tag == "link" and "stylesheet" in node.attrs.get("rel", "").split():
                require(target is not None, "Production CSS must be local")
                stylesheets[target] = target.read_text(encoding="utf-8")
            if node.tag == "script" and attribute == "src":
                require(target is not None, "Production JavaScript must be local")
            if node.tag == "a" and "download" in node.attrs and attribute == "href":
                require(target is not None and target != html_path, f"Download must refer to a real local file: {value}")
                downloads.append(target.name)
        if "srcset" in node.attrs:
            for candidate in node.attrs["srcset"].split(","):
                local_reference(candidate.strip().split()[0], html_path)
    require({"TsingText-Regular.ttf", "TsingText-Regular.woff", "TsingText-Regular.woff2"} <= set(downloads), "Provide real final TTF, WOFF, and WOFF2 downloads")
    return downloads, stylesheets


def check_css(document: Document, stylesheets: dict[Path, str], html_path: Path):
    sources = list(stylesheets.items()) + [(html_path, node.text()) for node in document.nodes("style")]
    require(bool(sources), "Page has no CSS")
    combined_css = "\n".join(css for _, css in sources)
    # The hero, UI and live specimen all use the final seven-weight family.
    require(re.search(r"--ui\s*:\s*['\"]Tsing Text['\"]\s*,", combined_css),
            "Page UI text must prioritize the complete Text family")
    require(re.search(r"--mono\s*:\s*(?:var\(--ui\)|['\"]Tsing Text['\"]\s*,)", combined_css),
            "Page metadata must use the Text family or inherit its UI stack")
    require(re.search(r":root\s*\{[^}]*font-family\s*:\s*var\(--ui\)", combined_css, re.S),
            "Page copy must inherit the project UI font stack")
    require(re.search(r":root\s*\{[^}]*font-weight\s*:\s*400\b", combined_css, re.S),
            "Default UI copy must retain the light appearance of real Regular")
    require(re.search(r"--sample-weight\s*:\s*400\s*;", combined_css),
            "The static specimen must use the selected real Regular weight")
    require(re.search(r":root\s*\{[^}]*font-synthesis\s*:\s*none\b", combined_css, re.S),
            "Disable synthetic bold and italic for the project fonts")
    require(re.search(r"\.font-display\s*\{[^}]*font-family\s*:\s*['\"]Tsing Text['\"]\s*,", combined_css, re.S),
            "The hero must use the final Text family")
    hero = [node for node in document.nodes() if node.attrs.get("id") == "hero-title"]
    require(len(hero) == 1 and "font-display" in hero[0].attrs.get("class", "").split(),
            "The hero must retain its project font class")
    preloaded = {urlsplit(node.attrs.get("href", "")).path for node in document.nodes("link")
                 if node.attrs.get("rel") == "preload" and node.attrs.get("as") == "font"}
    require(preloaded == {"fonts/woff2/TsingText-Regular.woff2"},
            "Preload only the final Text Regular webfont")
    text_faces = {}
    for owner, css in sources:
        for match in CSS_URL.finditer(css):
            local_reference(match.group(2), owner)
        for face in re.findall(r"@font-face\s*\{(.*?)\}", css, re.S | re.I):
            family = re.search(r"font-family\s*:\s*([^;]+)", face, re.I)
            if family and family.group(1).strip(" \t\r\n'\"").lower() == "tsing text":
                weight_match = re.search(r"font-weight\s*:\s*(\d+)\s*;", face, re.I)
                require(weight_match is not None, "Each static Text face needs one exact font-weight")
                weight = int(weight_match.group(1))
                require(weight in TEXT_WEIGHTS and weight not in text_faces, f"Unexpected or duplicate Text weight {weight}")
                require(not re.search(r"unicode-range\s*:", face, re.I), "Use the complete English-only webfont without a stale Unicode range")
                require(re.search(r"font-display\s*:\s*(swap|fallback|optional)\b", face, re.I), "Text webfonts need nonblocking font-display")
                paths = []
                for match in CSS_URL.finditer(face):
                    target = local_reference(match.group(2), owner)
                    require(target is not None, "Text fonts must use local release files")
                    require(urlsplit(match.group(2)).query == f"v={TEXT_CACHE_VERSION}",
                            f"Text weight {weight} must invalidate the previous font cache")
                    paths.append(target.relative_to(ROOT).as_posix())
                stem = f"TsingText-{TEXT_WEIGHTS[weight]}"
                require(paths == [f"fonts/woff2/{stem}.woff2", f"fonts/woff/{stem}.woff"],
                        f"Text weight {weight} must use WOFF2 followed by the WOFF fallback")
                text_faces[weight] = paths
            require(family is not None and family.group(1).strip(" \t\r\n'\"").lower() == "tsing text",
                    "Do not keep obsolete font families in the production CSS")
    require("Tsing SC" not in combined_css and "TsingSC" not in combined_css,
            "Remove Chinese font faces and fallback stacks")
    require(set(text_faces) == set(TEXT_WEIGHTS), "All seven Text weights must be declared for the browser")


def check_character_ui(document: Document, cmap: set[int], html_path: Path):
    scripts = [node for node in document.nodes("script") if "src" in node.attrs]
    sources = []
    for script in scripts:
        path = local_reference(script.attrs["src"], html_path)
        if path:
            sources.append(path.read_text(encoding="utf-8"))
    javascript = "\n".join(sources)
    weight_mapping = re.search(r"const\s+WEIGHTS\s*=\s*\{([^}]+)\}", javascript)
    require(weight_mapping is not None, "Missing Text weight-to-file mapping")
    weight_tokens = re.findall(r"(\d+)\s*:\s*['\"]([A-Za-z]+)['\"]", weight_mapping.group(1))
    require(len(weight_tokens) == len(TEXT_WEIGHTS) and {int(weight): style for weight, style in weight_tokens} == TEXT_WEIGHTS,
            "Specimen weight mapping must match the real font files")
    selects = {node.attrs.get("id"): node for node in document.nodes("select")}
    require("font-weight" in selects, "Provide the final family's weight selector")
    require("font-version" not in selects and "versionControl" not in javascript,
            "Remove the obsolete Original Tsing selector and its behavior")
    weights = [node for node in selects["font-weight"].descendants() if node.tag == "option"]
    require([node.attrs.get("value") for node in weights] == [str(weight) for weight in TEXT_WEIGHTS],
            "Weight selector must expose exactly the seven real weights in order")
    require(all(TEXT_WEIGHTS[int(node.attrs["value"])].lower() in node.text().lower() for node in weights),
            "Weight labels must match the actual styles")
    default_weights = [node for node in weights if "selected" in node.attrs] or weights[:1]
    require(len(default_weights) == 1 and default_weights[0].attrs.get("value") == "400",
            "The initial specimen and download must use Text Regular")
    require(re.search(r"const\s+DEFAULT_WEIGHT\s*=\s*400\s*;", javascript),
            "Reset the live specimen to the default Regular weight")
    size_controls = [node for node in document.nodes("input") if node.attrs.get("id") == "font-size"]
    require(len(size_controls) == 1 and size_controls[0].attrs.get("min") == "12",
            "Allow native 12 px small-size testing")
    by_id = {node.attrs.get("id"): node for node in document.nodes() if "id" in node.attrs}
    for extension in ("ttf", "woff", "woff2"):
        link = by_id.get(f"sample-download-{extension}")
        require(link is not None and link.tag == "a" and "download" in link.attrs,
                f"Provide the selected Text weight's {extension.upper()} download")
        require(urlsplit(link.attrs.get("href", "")).path == f"fonts/{extension}/TsingText-Regular.{extension}",
                f"Initial {extension.upper()} download differs from the selected Regular weight")
    download_paths = {urlsplit(node.attrs.get("href", "")).path for node in document.nodes("a") if "download" in node.attrs}
    require({f"fonts/ttf/TsingText-{style}.ttf" for style in TEXT_WEIGHTS.values()} <= download_paths,
            "Provide individual TTF downloads for all Text weights")
    require("fonts/TsingText-family.zip" in download_paths, "Provide the complete Text family download")
    require("fonts/TsingText-family.ttc" in download_paths, "Provide the single-file seven-weight TTC installer")
    primary_downloads = [node for node in document.nodes("a") if "button-primary" in node.attrs.get("class", "").split()]
    require(len(primary_downloads) == 1 and urlsplit(primary_downloads[0].attrs.get("href", "")).path == "fonts/TsingText-family.ttc",
            "The primary installation download must be the TTC collection")
    require("Get all weights" in primary_downloads[0].text() and "TTC" in primary_downloads[0].text(),
            "Identify the primary download as the complete TTC installation")
    require({"case-help", "letter-case-note"} <= by_id.keys(), "Explain lowercase behavior for the selected family")
    require("a–z" in by_id["letter-case-note"].text() and "distinct" in by_id["letter-case-note"].text(),
            "The default Text specimen must describe its real lowercase")
    fallback = by_id.get("glyph-fallback")
    require(fallback is not None and "abcdefghijklmnopqrstuvwxyz" in fallback.text(),
            "The static Text character sheet must include every lowercase glyph")
    require("const LOWERCASE_CODEPOINTS" in javascript and "renderLatinGlyphs()" in javascript,
            "The live character grid must include the final family's lowercase support")
    script_names = [urlsplit(node.attrs["src"]).path for node in scripts]
    require("assets/cjk-coverage.js" not in script_names and "TSING_CJK_COVERAGE" not in javascript,
            "Remove obsolete Chinese coverage scripts")
    motion_order = ["assets/site.js", "assets/vendor/gsap.min.js", "assets/vendor/ScrollTrigger.min.js", "assets/motion.js"]
    require(all(name in script_names for name in motion_order), "Missing local GSAP animation dependency")
    positions = [script_names.index(name) for name in motion_order]
    require(positions == sorted(positions), "Load specimen controls and GSAP dependencies before motion.js")
    require(all("defer" in node.attrs for node in scripts if urlsplit(node.attrs["src"]).path in motion_order),
            "Keep GSAP initialization ordered and nonblocking with defer")
    extended = re.search(r"const\s+EXTENDED_CODEPOINTS\s*=\s*\[([^\]]*)\]", javascript, re.S)
    require(extended is not None, "Missing explicit character coverage for the live specimen")
    tokens = [token.strip() for token in extended.group(1).split(",") if token.strip()]
    require(all(re.fullmatch(r"0x[0-9a-fA-F]+|[0-9]+", token) for token in tokens), "Unexpected character data in EXTENDED_CODEPOINTS")
    extended_points = [int(token, 0) for token in tokens]
    require(len(extended_points) == len(set(extended_points)), "Duplicate extended character in the UI")
    ascii_contract = re.search(r"Array\.from\(\s*\{\s*length:\s*95\s*\}\s*,\s*\([^)]*\)\s*=>\s*0x20\s*\+\s*index\s*\)", javascript)
    require(ascii_contract is not None, "Review the UI ASCII range against TTF cmap")
    ui_cmap = set(range(32, 127)) | set(extended_points)
    require(ui_cmap == cmap,
            f"Specimen claims the wrong characters: missing={sorted(cmap - ui_cmap)}, unsupported={sorted(ui_cmap - cmap)}")
    require(any(node.attrs.get("id") == "glyph-grid" for node in document.nodes()), "Missing live glyph grid")
    input_elements = [node for node in document.nodes("textarea") if node.attrs.get("id") == "sample-input"]
    require(len(input_elements) == 1 and input_elements[0].attrs.get("maxlength") == "240", "Live specimen needs its bounded textarea")
    default = re.search(r"const\s+DEFAULT_SAMPLE\s*=\s*('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")", javascript)
    require(default is not None, "Missing default sample")
    sample_texts = [("default JS sample", ast.literal_eval(default.group(1))), ("textarea default", input_elements[0].text())]
    sample_texts.extend(("sample preset", node.attrs["data-sample"]) for node in document.nodes() if "data-sample" in node.attrs)
    presets = {node.attrs["data-sample"] for node in document.nodes() if "data-sample" in node.attrs}
    require({"minimum modern open design analysis", "ao ec rn m gq Il1", "SECURITY TEAM IS COOL", "Jiangxue / Open Studio", "0123456789"} <= presets,
            "Offer lowercase words, confusable letters, original uppercase and mixed-case presets")
    require(ast.literal_eval(default.group(1)) == input_elements[0].text() == "JIANGXUE",
            "Default and reset sample must use the English specimen")
    require(by_id["live-sample"].text() == input_elements[0].text(),
            "The static specimen must match the editor's default text")
    for label, sample in sample_texts:
        unsupported = {ord(character) for character in sample if ord(character) not in cmap and character not in "\n\r\t"}
        require(not unsupported, f"{label} contains characters absent from Tsing: {sorted(unsupported)}")
        require(len(sample) <= 240, f"{label} exceeds the specimen limit")


def check_optional_deploy_files():
    cname = ROOT / "CNAME"
    if cname.exists():
        require(cname.read_text(encoding="utf-8").strip() == "font.jiangxue.org", "CNAME and canonical differ")
    robots = ROOT / "robots.txt"
    if robots.exists():
        content = robots.read_text(encoding="utf-8")
        require(not re.search(r"^\s*Disallow:\s*/\s*$", content, re.M | re.I), "robots.txt blocks the entire production site")
        for sitemap in re.findall(r"^\s*Sitemap:\s*(\S+)", content, re.M | re.I):
            require(sitemap == CANONICAL + "sitemap.xml", "robots.txt sitemap must use the canonical domain")
    sitemap = ROOT / "sitemap.xml"
    if sitemap.exists():
        tree = ET.parse(sitemap)
        locations = [node.text for node in tree.iter() if node.tag.split("}")[-1] == "loc"]
        require(CANONICAL in locations, "Sitemap does not include the canonical homepage")
        require(all(location and location.startswith(CANONICAL) for location in locations), "Sitemap contains a different domain")


def main() -> int:
    cmap = check_fonts()
    check_text_fonts(cmap)
    check_text_collection(cmap)
    html_path = ROOT / "index.html"
    document = Document(html_path.read_text(encoding="utf-8"))
    check_metadata(document)
    downloads, stylesheets = check_references(document, html_path)
    check_css(document, stylesheets, html_path)
    check_character_ui(document, cmap, html_path)
    check_optional_deploy_files()
    print(f"PASS: semantic HTML, local assets, {len(set(downloads))} downloads, seven-face TTC, TTF/WOFF/WOFF2 headers and seven Text weights with exactly {len(cmap)} English/number/punctuation codepoints each")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, KeyError, ValueError, SyntaxError, OSError, ImportError, ET.ParseError, struct.error, zipfile.BadZipFile) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(1)
