# TSING FONT

**[VIEW THE DESIGN ON BEHANCE ↗][behance]**　·　[Live type tester][tester]　·　[Download the family][zip]

[![Original Tsing poster. “SECURITY TEAM IS #COOL” sits above rows of capitals, numerals and punctuation. View the full project on Behance.](img/tsing-original-specimen.png)][behance]

Tsing began as a set of capitals drawn on a square grid. Jiangxue Academy and Rhyme.Q designed it for the security community. The long horizontal strokes and clipped corners of the original letters still shape the family today. The 2024 [Behance project][behance] shows the type in use.

## TSING TEXT 1.010

The current family has seven static weights, from ExtraLight to Black. The lowercase letters have their own outlines, and every numeral has the same advance width, so columns of figures stay aligned. Each weight covers 109 characters. [See the full character set.](docs/english-coverage.json)

| Use | Files |
| --- | --- |
| Desktop | [Install the seven-weight collection (.ttc)][ttc] or choose an [individual .ttf](fonts/ttf/). Select **Tsing Text** in your application. |
| Web | [Download the family (.zip)][zip] and keep `tsing-text.css` beside the `woff2/` and `woff/` folders. Use `font-family: "Tsing Text", sans-serif`. |

For small interface labels, try **Medium at 16 px**. Compare it with Regular using your own text in the [live tester][tester], or inspect the [small-size specimen](preview/text-small-size.png) at 100%.

<details>
<summary>See all seven weights at 32 px and 20 px</summary>

![The same Tsing letters, figures and sample line set in ExtraLight, Light, Regular, Medium, Bold, ExtraBold and Black.](preview/text-weights.png)

</details>

## LETTER CONSTRUCTION

[![Original construction sheet for the capital A, with a circle, cap-height guides and vertical guides around its diagonals.](img/tsing-capital-construction.png)][figma]

The original [Figma file][figma] contains the modules used to draw the capitals. To work on a glyph, inspect its construction there, then open one of the [seven editable masters](sources/text-latin/) in [Birdfont](https://birdfont.org/). The [family guide](docs/text-family.md#sources-and-builds) covers rebuilding and checking the fonts.

To propose a change, [open an issue](https://github.com/jiangxue-analysis/tsing-font/issues) with the character, weight and a sample at the size where you noticed it. Drawings and pull requests are welcome.

<details>
<summary>Preview, package and publish</summary>

Run this command from the repository root, then open [the local specimen](http://127.0.0.1:8765/).

```sh
python tools/preview_site.py --port 8765
```

To repackage the existing fonts, run `python tools/build_text_family.py --package-only`. Run `python tools/check_site.py` to check the site and downloads.

The specimen is a static site. Publish `index.html` with the assets in the preview server’s [public file list](tools/preview_site.py), keeping their relative paths.

</details>

## LICENSE

Tsing is released under the [SIL Open Font License 1.1](licenses/TsingText-OFL.txt). The website’s animation library has its own [license notice](licenses/GSAP-NOTICE.txt).

[behance]: https://www.behance.net/gallery/199536557/TSING-FONT
[tester]: https://font.jiangxue.org/#try
[zip]: https://font.jiangxue.org/fonts/TsingText-family.zip
[ttc]: https://font.jiangxue.org/fonts/TsingText-family.ttc
[figma]: https://www.figma.com/community/file/1369266571672278927/tsing-font
