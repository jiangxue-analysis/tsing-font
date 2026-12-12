# Tsing

**Install [fonts/TsingText-family.ttc](fonts/TsingText-family.ttc). This one file contains all seven weights of the final Tsing Text family.**

Tsing Text 1.010 is a wide geometric English typeface with independent lowercase letters. It contains **109 characters**: A-Z, a-z, 0-9, English punctuation, spaces and selected symbols.

- [Install all seven weights](fonts/TsingText-family.ttc) - one TTC file.
- [Download the complete family](fonts/TsingText-family.zip) - TTC, TTF, WOFF, WOFF2, CSS and license.
- [Try it in the browser](index.html#try).
- [Read the installation and build guide](docs/text-family.md).
- [See the exact character coverage](docs/english-coverage.json).

![Tsing Text: seven weights](preview/text-weights.png)

The family retains its selected wide capitals, square turns and native spacing. Text includes real a-z lowercase outlines and tabular figures.

| Weight | CSS value |
| --- | ---: |
| ExtraLight | 200 |
| Light | 300 |
| Regular | 400 |
| Medium | 500 |
| Bold | 700 |
| ExtraBold | 800 |
| Black | 900 |

For smaller interface labels, start with Medium at 16 px and check the actual screen and background. ExtraLight and Black work best at larger sizes. This remains a wide geometric design for short text and display use.

Current specimens: [small sizes](preview/text-small-size.png) and [seven weights](preview/text-weights.png). Both use the final release fonts at native pixel sizes.

## Where the files are

```text
fonts/
  TsingText-family.ttc      Install this file for all seven weights
  TsingText-family.zip      Complete portable package
  tsing-text.css            Web stylesheet, WOFF2 with WOFF fallback
  ttf/                     Seven individual desktop fonts
  woff/                    Seven WOFF webfonts
  woff2/                   Seven WOFF2 webfonts
sources/
  display/Tsing.bf          Original capital master used by the builder
  text-latin/              Seven editable Text masters
assets/                    Website styles, scripts and animation library
preview/                   Two current specimens and their renderer
tools/                     Font builders, validators and local web server
docs/                      Family guide, coverage and validation records
```

The format folders contain the same final designs in different file formats. Use the TTC for installation, or choose an individual TTF if an application requires it. WOFF2 and WOFF are for websites. The original capital master is a build input, not a second released family.

## Installation and web use

Install [TsingText-family.ttc](fonts/TsingText-family.ttc), then select **Tsing Text** and a weight in your design application. This collection contains seven static fonts; it is not a variable font.

For a website, copy the required files from `fonts/woff2/` and `fonts/woff/` with [tsing-text.css](fonts/tsing-text.css). The stylesheet tries WOFF2 first and WOFF as a fallback:

```html
<link rel="stylesheet" href="./fonts/tsing-text.css">
```

```css
body {
  font-family: "Tsing Text", sans-serif;
  font-weight: 400;
  font-synthesis: none;
}
```

## Local preview and builds

The homepage uses real local webfonts, live typesetting controls, seven weight choices, character copying and local GSAP animation. Entered text stays in the browser. Layouts support mobile screens and reduced-motion settings.

```powershell
python -m pip install -r tools/requirements.txt
python tools/build_text_family.py
python tools/validate_text_family.py
python tools/validate_collection.py --json docs/text-collection-validation.json
python tools/check_site.py
python preview/render_text_family.py
python tools/preview_site.py --port 8765
```

Open `http://127.0.0.1:8765/`. The site itself needs no build step. To package existing fonts again without redrawing them, run `python tools/build_text_family.py --package-only`.

Editable Text sources live in `sources/text-latin/`; the original capital master is `sources/display/Tsing.bf`. Builds use these project sources. See the [build guide](docs/text-family.md) before editing sources. `.cache/` contains disposable build intermediates and local dependencies; it is excluded from Git.

Deploy `index.html`, `assets/`, `fonts/`, `docs/english-coverage.json`, `docs/text-family.md`, `licenses/TsingText-OFL.txt`, `license`, `img/logo.svg`, `img/favicon.ico`, `robots.txt`, `sitemap.xml`, `sources/display/Tsing.bf` for the Source download, and the two current specimen PNGs with their relative paths intact. Development caches and the remaining source/build files are not required by the published page.

## Contributing and license

Report issues or propose glyph changes through the [project repository](https://github.com/iepn/tsing-font). The original construction material is available in the project's [Figma community file](https://www.figma.com/community/file/1369266571672278927/tsing-font). Source files can be edited with [Birdfont](https://birdfont.org/).

Tsing is distributed under the [SIL Open Font License 1.1](licenses/TsingText-OFL.txt). Bundled animation software has its own notices in [assets/vendor/README.md](assets/vendor/README.md).
