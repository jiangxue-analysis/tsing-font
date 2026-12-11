# Changelog

## Tsing Text 1.010 - Final package cleanup and WOFF - 2026-12-11

* Keep one final family and one clear installation entry: `fonts/TsingText-family.ttc`.
* Add seven real WOFF files alongside TTF and WOFF2, grouped into format subdirectories. Include all three formats in the ZIP and use WOFF as the webfont fallback.
* Remove old font releases, comparisons, archived experiments and redundant screenshots. Keep the original capital master under `sources/display/` and the seven editable Text masters under `sources/text-latin/`.
* Use only Tsing Text on the website, retain two current specimen sheets, and isolate disposable build material in `.cache/`.
* Preserve the final 109-character repertoire, all glyph outlines, metrics and kerning.

## Tsing Text 1.010 / Tsing Display 2.001 - English-only release - 2026-12-11

* Remove Chinese characters, Chinese punctuation, fullwidth forms and non-English letters from the active release fonts and editable sources.
* Retain 109 characters: printable ASCII, a non-breaking space and selected existing symbols. Preserve retained English outlines, advances and pair spacing.
* Re-export the seven Text weights, webfonts, single-file TTC and ZIP. Remove Chinese font resources from the current download.
* Update the homepage, coverage data, English documentation and native-pixel specimens to the reduced character set.

## Tsing Text 1.009 — Restrained Chinese interface refinement — 2026-11-02

* Retain 1.008 Chinese proportions and the complete 1.004 Latin outlines/metrics/kerning. Balance horizontal and vertical stroke weight, refine terminal feet, and open the space in narrow standalone frame glyphs.
* Reference published HarmonyOS Sans and vivo Sans design methods for optical balance and small-size spacing. Keep Source Han-derived outlines and original Tsing geometry; no corporate font files are bundled.
* Check each Han for filled topology, counters, ink change and painted bounds; reduce adjustments for sensitive or dense structures.
* Update all seven weights, TTC, WOFF2, ZIP and font caches. Use zero default specimen tracking and add native 16/20/36/48px comparison samples.

## Tsing Text 1.008 — Wider Chinese proportions — 2026-11-01

* Start from the restored 1.004 Chinese forms. Widen all 6,772 Han outlines (including all 6,763 GB2312 Han) by approximately 16%; increase their advance from 1,280 to 1,485 units. Keep vertical bounds, baseline and existing stroke structure; audit and repair sub-unit rounding contacts and three one-unit contact points.
* Preserve all Latin outlines, metrics and kerning against the 1.004 baseline. Keep punctuation shapes and spacing; widen the ideographic space to match Han.
* Update all seven TTF/WOFF2 weights, TTC, ZIP, browser font caches and published specimens. Use the current Text face in the Chinese hero heading as well as the interface and live sample.

## Restored Tsing Text 1.004 — 2026-10-26

* Restore the seven 1.004 faces and the first seven-weight TTC installation release, including its original Chinese forms and unified geometric Latin family.
* Return the live specimen to Regular 400 and JIANGXUE 江雪分析. Keep the seven-weight selector, original display option, GSAP animations and responsive controls.
* Align current downloads, cache versions and documentation with 1.004; remove later Chinese redraw promotions from the active website. Keep the development records and historical files below.

The entries below describe development history. The active release is **1.010**.

## Tsing Text 1.007 — Square forms and directional terminals

* Redraw 49 core Chinese glyphs, including 江雪安全, with square frames, deliberate diagonal terminal cuts and proportions suited to heavier title weights. Preserve recognizable component structure and continuous sweeping strokes.
* Adjust the remaining Chinese repertoire from native Source Han weight instances, strengthening eligible horizontal strokes and cutting exposed terminals while protecting counters and frame corners. Keep unchanged source outlines where the bounded conversion is unsuitable.
* Keep the Latin family unchanged. Start the live specimen with 江雪安全 and JIANGXUE on separate lines in real Bold 700; retain Regular for the rest of the interface and preserve all existing specimen controls.
* Update the seven TTF/WOFF2 faces, TTC collection, ZIP, cache versions and same-size comparison against 1.006. The reference's blue line remains a separate graphic and is not part of any glyph.

## Tsing Text 1.006 — Continuous Chinese strokes

* Reconstruct the 47 core Chinese glyphs with continuous sweeps and conventional component anatomy, retaining square frames and flat terminals. Replace the angular knife stroke in 分, symmetric branches in 析, and three-upright 禾 radical in 科.
* Reprocess the remaining Han repertoire from the original Source Han weight masters. Preserve native sweep curves, remove excess vertical feet, balance long horizontal strokes and refine existing terminals. Do not substitute square dots or polygonal sweeps.
* Keep every Latin outline, advance and kerning pair unchanged. Refresh all seven TTF/WOFF2 faces, the single-file TTC, the ZIP and the actual-text website.

## Tsing Text 1.005 — Rectilinear Chinese

* Redraw 47 Chinese core glyphs with original stroke skeletons, rectangular counters, flat terminals and optical spacing across seven weights. Include 长亭科技 and 江雪分析; retain the wide geometry of the Latin family.
* Apply bounded polygonal simplification and horizontal stroke compensation to the remaining Han repertoire. Preserve topology; retain the source outline where a safe conversion is unavailable. Record per-glyph transformations and fallbacks.
* Preserve every 1.004 Latin outline, metric and kerning pair. Refresh TTF, WOFF2, the seven-face TTC, the complete ZIP and the website together.

## Tsing Text 1.004 — One geometric family

* Add TsingText-family.ttc, a single installable collection containing the seven existing static faces. Keep font version 1.004 and every glyph unchanged; include the collection alongside TTF, WOFF2, CSS and licenses in the complete ZIP.
* Align lowercase construction with the selected first-round capitals: rectangular O/o, flat three-stroke C/c, and the original S-style horizontal middle stroke and small terminal hooks. Keep the double-storey a with square corners.
* Give n/h/m/r structural entry diagonals and square right shoulders, square g/j/l/t tails, one-sided B/D-style chamfers on b/d/p/q, flat-ended polygonal k and equal-height u sides. Preserve these intentional diagonals and chamfers rather than applying one corner treatment to every glyph.
* Use a 780-by-560-unit body for ordinary lowercase, with Regular's 86/84-unit strokes closer to the capitals' 90/90. Retain independent lowercase glyphs, seven weights and local counter adjustments in the heavier styles.
* Compare 1.003 with 1.004 using O/o, C/c, G/g, S/s, M/m and N/n pairs and the same mixed-case sentence at native 16/20/32/48px sizes.
* Update release caches and documentation while keeping the current specimen controls, original uppercase font files and Chinese weights.

## Tsing Text 1.003 — Lowercase readability

* Redraw the lowercase across all seven weights with a 560-unit x-height, double-storey a, asymmetric n/h/m shoulders and short chamfers around rounded letterforms. Preserve the selected first-round uppercase geometry and existing Chinese weights.
* Open the descending hook of g, lower the crossbar of f, distinguish individual letter widths and open local counters in the heavier weights.
* Use “Jiangxue analysis” as the live default and add common-word and confusable-letter presets while retaining the uppercase specimen.
* Add native 16/20/32/48px comparisons against 1.002; update release caches and the reusable webfont stylesheet to 1.003.

## Tsing Text 1.002 — True lowercase

* Draw independent lowercase a–z and ä/ö/ü across all seven Text weights. Keep the selected first-round uppercase geometry and the existing Chinese weights; character coverage remains 7039 codepoints.
* Preserve lowercase input in the live specimen, display the real lowercase glyphs in the Text character grid, and explain the uppercase mappings when switching to the original display fonts.
* Add lowercase, uppercase and mixed-case specimen presets, a native-pixel lowercase sheet, updated release caches and downloadable fonts. Default to “Security team is cool”.
* Keep Tsing 2.000, Tsing SC 3.005 and their original source files unchanged.

## Tsing Text 1.001 — First-round geometry across seven weights

* Restore the selected Tsing 2.000 wide geometric Latin skeleton, 720-unit cap height, original advances and familiar letter construction. Regular retains the first-round Latin outlines.
* Derive the seven weights from that shared skeleton; give Medium a restrained stroke increase for 16px-and-larger interface text. Retain the seven native Source Han Chinese weights from 1.000.
* Return the homepage UI to Regular, keep the original hero, update font caches and downloads, and use SECURITY TEAM IS COOL as the default specimen.
* Keep the original Tsing 2.000 and Tsing SC 3.005 release files and editable masters intact.

## Tsing Text 1.000 — Small-size companion and seven weights

* Add real ExtraLight 200, Light 300, Regular 400, Medium 500, Bold 700, ExtraBold 800 and Black 900 fonts, each covering 7039 characters including 6763 GB2312 Han.
* Introduce the initial Text companion experiment with seven Latin weight masters, tabular figures and uppercase mappings for lowercase input. This Latin drawing is superseded by the first-round geometry restored in 1.001.
* Build Chinese from native Adobe Source Han Sans CN Variable 2.005 instances rather than mechanically emboldening the previous Normal outlines; retain provenance, exact character coverage and per-weight topology checks.
* Preserve all selected Tsing 2.000 and Tsing SC 3.005 display masters. Add editable Text Latin sources, reproducible build/validation scripts, TTF/WOFF2 downloads and a family package.
* Add actual family/weight selection and native 12–24px tests to the website. Keep the original display face available for comparison; 1.001 restores Regular as the default UI weight.

## Tsing SC 3.005 — Restore Chinese vertical proportions

* Reduce horizontal scaling from 1.296 to 1.20 and increase vertical scaling from 0.8736 to 1.02, giving ordinary Chinese outlines about 7.4% less width and 16.8% more height than 3.004 while preserving the selected first-refinement Latin.
* Set Chinese/fullwidth advances to 1280 units and recalibrate the optical heights of eight simple frame characters to restore vertical space in mixed-script text.
* Retain native Source Han curves, slanted dots, planar terminals and guarded light stroke support; preserve all 7039 encoded characters, 6763 GB2312 Han and 180 Latin kerning pairs.
* Archive 3.004 and update the actual-font same-size and multi-size specimens to compare the revised proportions. Keep all homepage Chinese and English in the project fonts.

## Tsing SC 3.004 — Chinese scale and site-wide Chinese typography

* Increase the ordinary Chinese outline scale by 8% horizontally and 12% vertically over 3.003, with 1360-unit Chinese/fullwidth advances, to give Chinese a stronger presence beside the unchanged first-refinement Latin.
* Calibrate eight frame characters against their cleaned silhouettes and record each exact affine transform in the coverage manifest for independent source/outline validation.
* Retain native Source Han curves, component proportions, terminal cleanup and guarded light stroke compensation; preserve all 7039 encoded characters, 6763 GB2312 Han and 180 Latin kerning pairs.
* Apply Tsing SC throughout Chinese body copy, navigation, buttons and controls, preload its WOFF2, and keep Chinese interface text at least 14 px. Use Tsing 2.000 for Latin, digits and original symbols throughout the page, including interface metadata, inputs and code examples; adapt narrow layouts for the wider letterforms.
* Archive 3.003, add same-size Chinese scale comparisons, and retain the earlier Source Han conversion comparison as a historical 3.002-to-3.003 specimen.

## Tsing SC 3.003 — Source Han Chinese rebuild

* Rebuild Chinese directly from Adobe's official Source Han Sans CN Normal 2.005 outlines, preserving native curves, slanted dots and familiar component structure while coordinating with the selected Tsing Latin 2.000 design.
* Use a single wide, low transform, planar terminals and conservative near-straight cleanup; apply light stroke compensation and optical sizing to eight simple frame characters.
* Protect source components and counters in floating and final integer outlines; fall back to lighter processing where needed. Add a dedicated Source Han outline audit rather than comparing the new source against the previous filtered design.
* Preserve all 7039 encoded characters, 6763 GB2312 Han, 1280-unit Chinese/fullwidth advances, the original Latin release files and all 180 kerning pairs.
* Archive 3.002, add actual-font before/after mixed specimens, record the new source checksum and retain the official Adobe copyright, Reserved Font Name and full OFL license.

## Tsing SC 3.002 — Mixed-script coordination

* Calibrate actual mixed-script lines including `JIANGXUE 江雪分析`: widen Chinese outlines, lower their optical height and reinforce thin horizontal strokes while preserving the chosen Latin 2.000 outlines and kerning.
* Increase Chinese/fullwidth advances to 1280 units and recenter their glyphs, preserving the original proportional Latin metrics.
* Apply optical height corrections only to eight simple frame characters, preserving their distinctions and the component proportions of other Han.
* Protect major components and counters through both floating and final integer outline checks; archive 3.001 and add exact 40 px and multi-size comparison sheets.

## Tsing SC 3.001 — Geometric Chinese refinement

* Replace flowing Han curves with controlled long polygonal edges, preserving intentional corners and stroke connections; square compact standalone dot strokes with matched area.
* Align long near-axis edges and protect dense counters and component counts, bringing Chinese closer to the selected Tsing Latin block geometry without adding decorative cuts.
* Preserve all 7039 encoded characters, 6763 GB2312 Han, Chinese advances, the original Latin designs and all 180 kerning pairs.
* Archive Chinese 3.000 in `original/sc-3.000/`, add old/new geometric comparison sheets and a dedicated fragmentation/counter regression audit, and update live font downloads to 3.001.

## Tsing SC 3.000 — 2026-10-22

* Add 7039 encoded characters in a real installable Simplified Chinese companion, including all 6763 GB2312 Han, nine additional unified Han, ideographic zero, Chinese punctuation and fullwidth forms.
* Adapt OFL Noto Sans SC DemiLight 2.004 structures into wide, open forms, with planar terminals and restrained geometric cleanup; retain upstream copyrights and the Glow Sans algorithm's MIT attribution.
* Preserve the selected 2.000 Latin release files byte for byte, and preserve its 118 Latin/symbol outlines, metrics and 180 kerning pairs in the combined family. Make the five existing Chinese punctuation characters fullwidth in Tsing SC.
* Add an editable combined Birdfont master, deterministic offline builds, exact coverage manifest, complete outline/cross-format validation and native-font Chinese specimens.
* Integrate actual Chinese Webfont typesetting, character examples, coverage feedback and downloads in the production homepage.

## Production homepage — 2026-10-22

* Replace the old image specimen and typewriter intro with live Tsing 2.000 Webfont typography, semantic page content and responsive layouts.
* Add browser-local typesetting, size/tracking/leading controls, theme switching, accurate character coverage, clipboard fallback and font-loading feedback.
* Provide real TTF/WOFF2/WOFF/Birdfont downloads, copyable CSS, font preloading, metadata, sitemap and robots configuration.
* Add a public-assets-only local preview and static site checks; retain the selected first-refinement font files unchanged.

## Selected baseline — 2026-10-22

* Restore the preferred first refinement, Version 2.000, as the editable master and TTF/WOFF/WOFF2 release files, byte for byte from `original/2.000/`.
* Keep 2.001 and 2.002 as archived explorations; use 2.000 by default in the specimen and downloads.
* Make later exploratory shape-difference floors opt-in; retain all outline, spacing, coverage, clipping and cross-format consistency checks for the selected baseline.

## [1.3.0](https://github.com/jiangxue-analysis/tsing-font/compare/v1.2.0...v1.3.0) (2026-12-11)


### Features

* add use new tsing font version 2 ([65e711e](https://github.com/jiangxue-analysis/tsing-font/commit/65e711e4abb8ffbf8823738c7fdf296ef6637ca4))

## 2.0.2 — 2026-10-22

### Precision industrial direction

* Replace D's broad shoulders with short 45-degree chamfers, keep its square left spine, and give O four matching chamfers and a slightly narrower face; recenter Ö.
* Apply consistent short chamfers and normal-offset stroke thickness to C, G, J, U and Ü; restore equal-width bowls in B and coordinate its waist and bowl corners with P and R.
* Restore S's horizontal middle stroke with compact terminal returns, keeping 5 flat; share O's centered bowl with the slashed tabular 0, simplify 1's foot and restore a right-angle 7.
* Preserve unrelated source edits and optical kerning, save 2.001 in `original/2.001/`, and add an industrial specimen with updated pair comparisons.

## 2.0.1 — 2026-10-22

### Character distinction

* Give D broad diagonal right shoulders and a constant-thickness counter, keeping O square so the pair remains distinct at smaller sizes.
* Give B a smaller upper bowl and deeper waist to distinguish it from the equal square bowls of 8.
* Replace S's small terminal hooks with a sloping middle stroke, separating it from the horizontal structure of 5.
* Preserve advances, stroke weight, height, kerning and all other glyphs; update the matching lowercase forms.
* Save the first refinement in `original/2.000/`, and add focused before/after legibility specimens and regression checks.

## 2.0.0 — 2026-10-22

### Typeface refinement

* Preserve the wide square structure while reducing the standard face width from 53 to 50 drawing units and the main stroke from 5 to 4.5 units.
* Redraw the uppercase alphabet and figures on shared baseline, cap-height and crossbar references; simplify S, R and Q and use consistent short chamfers for B, D, P and R.
* Make all ten figures tabular, unify lowercase display forms with their uppercase counterparts, and align punctuation and umlauts.
* Add visible yen and florin glyphs, a non-breaking space, an en dash and a mathematical minus.
* Add optical pair spacing, including lowercase and umlaut equivalents; correct vertical metrics and Regular/400 naming.
* Preserve original sources and binaries, add reproducible source refinement/export/validation scripts and an offline comparison specimen.


## [1.2.0](https://github.com/iepn/tsing-font/compare/v1.1.0...v1.2.0) (2024-05-25)


### Features

* add U+c4 and U+d6 ([cdbe92b](https://github.com/iepn/tsing-font/commit/cdbe92b349a190725dcd2fe0e4dc43754f13f595))
* add U+dc ([d7c3466](https://github.com/iepn/tsing-font/commit/d7c34668d174174eee8050fb1fa2aae8ea6ebdd8))
* add U+df and U+1e9e fix W with ([412e734](https://github.com/iepn/tsing-font/commit/412e7341e015807e6c30ff77e5f432b7d87d855f))


### Docs

* upgrate new version info and  add page desc ([0b16735](https://github.com/iepn/tsing-font/commit/0b1673504a4f74ac1fd2e0859942fd0bff21fcbc))
* upgrate seo bot info ([45888a1](https://github.com/iepn/tsing-font/commit/45888a14b1a3abbc19322e1ceb405cd94c20019c))

## [1.1.0](https://github.com/iepn/tsing-font/compare/v1.0.0...v1.1.0) (2024-05-10)


### Features

* add info website ([742f438](https://github.com/iepn/tsing-font/commit/742f4387c0791a79f9a3e483c0ae1c53e42fb4c8))
* add new website info "Security team is cool!" ([e0a5bde](https://github.com/iepn/tsing-font/commit/e0a5bde8e8f7e0dd321e2dd52b74e748ee3cf08b))
* new add U+221e [#6](https://github.com/iepn/tsing-font/issues/6) and fix [#7](https://github.com/iepn/tsing-font/issues/7) ([e4fc8d9](https://github.com/iepn/tsing-font/commit/e4fc8d9742689573c6d15860ce578d60bc0ff981))


### Bug Fixes

* [#5](https://github.com/iepn/tsing-font/issues/5) and [#3](https://github.com/iepn/tsing-font/issues/3) linellae layout error ([0960942](https://github.com/iepn/tsing-font/commit/0960942f644be43353c4dd4c3f3385433299901f))
* [#8](https://github.com/iepn/tsing-font/issues/8) add U+201d, U+201c,U+2019,U+2018 font group ([eefb404](https://github.com/iepn/tsing-font/commit/eefb404ead990d510754032e910e0b8908b80a16))
* firefox and safari font show error ([df112db](https://github.com/iepn/tsing-font/commit/df112db1de4b4bfe7e654874faa1e9bd0be3162f))


### Docs

* add issue template and thank info ([86de439](https://github.com/iepn/tsing-font/commit/86de4394e8e0b554dac66807c6a7ed349892b473))

## 1.0.0 (2024-05-05)


### Features

* add ^ font and new font name ([8be9767](https://github.com/iepn/Tsing/commit/8be97677119c484215db6c239f6d8255175031cf))
* add 0~9 number font ([28f32a1](https://github.com/iepn/Tsing/commit/28f32a179565c50fd260d9ef9cfde0dba8d7d9f4))
* add 26 alphabet base ([312c99e](https://github.com/iepn/Tsing/commit/312c99e52ff7579f0f565327caf55b15c8e9405f))
* add base punctuation marks and font file ([492a862](https://github.com/iepn/Tsing/commit/492a862f8e5b80fb539d4d81c6814662ac60fa4b))
* add U+2c ([5d692a6](https://github.com/iepn/Tsing/commit/5d692a6edd6e03b92e9d2d270ec7731be6111c7f))


### Bug Fixes

* add base punctuation marks ([df82dce](https://github.com/iepn/Tsing/commit/df82dce6849d660f8cd22d9305c4dc950ea8d4ca))
* font kerning ([651c0ba](https://github.com/iepn/Tsing/commit/651c0ba07e2d06d00c9f5ad4e643728505091385))
