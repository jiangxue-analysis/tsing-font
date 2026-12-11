# Tsing Text 1.010

Tsing Text is an English-only family with wide geometric capitals, independent lowercase letters and seven static weights. Version 1.010 removes Chinese characters, Chinese punctuation, fullwidth forms and non-English letters while preserving the retained English outlines, advances and pair spacing from 1.009.

Each face contains **109 encoded characters**: all 95 printable ASCII characters, a non-breaking space, and the existing selected symbols `¥ © ÷ – — ‘ ’ “ ” … − ∞ ≈`. The [coverage manifest](english-coverage.json) lists every code point. The current family contains no CJK font data.

## Weights and use

| Style | CSS font-weight | Starting point |
| --- | ---: | --- |
| ExtraLight | 200 | Large display text |
| Light | 300 | Titles and larger labels |
| Regular | 400 | Default interface and display text |
| Medium | 500 | Smaller labels, starting at 16 px |
| Bold | 700 | Emphasis and headings |
| ExtraBold | 800 | Large headlines |
| Black | 900 | Large, graphic text |

Every weight has actual outlines and matching metadata. Browsers do not synthesize the weights. Older applications may show some styles as separate family names; applications that support OpenType typographic families can group all seven under **Tsing Text**.

The retained capitals use the selected wide square design. Lowercase a-z has independent shapes, with an x-height of 560 units and a cap height of 720 units in a 1000-unit em. Figures 0-9 are tabular. Pair spacing is included in both GPOS and the legacy kerning table.

The default specimen uses Regular and zero extra letter spacing. Check small text on the intended screen: 12 px is available for boundary testing, while Medium at 16 px is a more useful starting point for labels. ExtraLight and Black suit larger sizes. The family is intended for geometric short text and display work rather than long-form reading. It retains a smoothing preference but does not add TrueType bytecode hinting.

## Install or embed

**For installation, choose [fonts/TsingText-family.ttc](../fonts/TsingText-family.ttc).** This single file contains all seven final weights. The TTC contains the same outlines as the separate TTF files. It is a collection of static fonts, not a variable font with a continuous weight axis.

The [complete ZIP](../fonts/TsingText-family.zip) contains the TTC, seven TTFs, seven WOFFs, seven WOFF2s, CSS, this guide and the font license. It has the same directory layout as `fonts/`: `ttf/` for desktop files, `woff/` and `woff2/` for webfonts. Install an individual file from `fonts/ttf/` if an application does not support collections.

For the web, copy the needed files from `fonts/woff2/` and `fonts/woff/` with [tsing-text.css](../fonts/tsing-text.css). Every weight declares WOFF2 first, then WOFF as a fallback:

```html
<link rel="stylesheet" href="./fonts/tsing-text.css">
```

```css
nav {
  font-family: "Tsing Text", sans-serif;
  font-weight: 500;
  font-synthesis: none;
  font-size: 16px;
  line-height: 1.6;
}

.title { font-weight: 700; }
```

Browsers load the weights used on the page. Keep the stylesheet and format subdirectories in their relative positions. All downloadable files belong to Tsing Text; the former separate Display release is no longer distributed.

## Actual-font specimens

- [Seven weights](../preview/text-weights.png): 32 px and 20 px.
- [Small sizes](../preview/text-small-size.png): 12, 14, 16, 20 and 24 px.

Samples use current TTF files directly at their stated pixel sizes, with native advances and kerning. View the images at 100% to assess small text.

## Sources and builds

- `sources/display/Tsing.bf`: editable original capital master used to construct the family.
- `sources/text-latin/TsingText-*.bf`: editable Text masters for all seven weights.
- `tools/build_font.py`: builds the capital master into a disposable intermediate in `.cache/build/`.
- `tools/build_text_family.py`: Text family generation, webfont export and download packaging.
- `tools/lowercase_design.py`: lowercase construction and pair spacing.
- `tools/validate_text_family.py`: coverage, outlines, metrics, naming and webfont equivalence checks.
- `tools/validate_collection.py`: seven-face TTC verification and render comparisons.

```powershell
python -m pip install -r tools/requirements.txt
python tools/build_text_family.py
python tools/validate_text_family.py
python tools/validate_collection.py --json docs/text-collection-validation.json
python tools/check_site.py
python preview/render_text_family.py
```

To rebuild edited Text masters, use `python tools/build_text_family.py --from-sources`. The normal build regenerates Text masters from the original capital geometry and weight parameters. To update only the TTC and ZIP, use `python tools/build_text_family.py --package-only`.

The working tree contains the final family, necessary editable sources, build scripts and website resources. Old fonts, experiments and historical screenshots have been removed. `.cache/` holds disposable intermediates and optional local dependencies; after removing it, install `tools/requirements.txt` and run the build again. The source and validation reports record the English-only release; see [CHANGELOG.md](../CHANGELOG.md) for earlier development history.

The release is distributed under the [SIL Open Font License 1.1](../licenses/TsingText-OFL.txt).
