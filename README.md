# Molsans

Molsans is a Latin sans-serif typeface designed for [Molstage](https://molstage.com/en/). Its double-arch M, curved lowercase l, and rounded joins give it a quiet signature alongside scientific illustrations.

Molsans 是为 Molstage 设计的拉丁无衬线字体。v1.7.2 提供从 Thin 到 Black 的九个独立字重（100–900）。每档覆盖 246 个 Unicode 码位，支持英语、西班牙语、法语、葡萄牙语、意大利语、加泰罗尼亚语和德语的常用正文与科学图注。中英混排时可搭配中文字体。

![Accent and capital sharp S comparison in Molsans v1.7 and v1.7.1](docs/review-v1.7.1-accents.png)

[Online specimen and font details / 在线样张](https://molstage.com/molsans)

## Download

[Download all nine weights / 下载全套字体（ZIP）](dist/Molsans-Family.zip)

Install the TTF files for desktop use, or use the WOFF2 files on the web.

| Style | Weight | Desktop | Web |
| --- | ---: | --- | --- |
| Thin | 100 | [TTF](dist/Molsans-Thin.ttf) | [WOFF2](dist/Molsans-Thin.woff2) |
| ExtraLight | 200 | [TTF](dist/Molsans-ExtraLight.ttf) | [WOFF2](dist/Molsans-ExtraLight.woff2) |
| Light | 300 | [TTF](dist/Molsans-Light.ttf) | [WOFF2](dist/Molsans-Light.woff2) |
| Regular | 400 | [TTF](dist/Molsans-Regular.ttf) | [WOFF2](dist/Molsans-Regular.woff2) |
| Medium | 500 | [TTF](dist/Molsans-Medium.ttf) | [WOFF2](dist/Molsans-Medium.woff2) |
| SemiBold | 600 | [TTF](dist/Molsans-SemiBold.ttf) | [WOFF2](dist/Molsans-SemiBold.woff2) |
| Bold | 700 | [TTF](dist/Molsans-Bold.ttf) | [WOFF2](dist/Molsans-Bold.woff2) |
| ExtraBold | 800 | [TTF](dist/Molsans-ExtraBold.ttf) | [WOFF2](dist/Molsans-ExtraBold.woff2) |
| Black | 900 | [TTF](dist/Molsans-Black.ttf) | [WOFF2](dist/Molsans-Black.woff2) |

[GitHub releases](https://github.com/Waylon524/Molsans/releases)

## Changes in v1.7.2

- The macron on lowercase `ā` sits 24 units (0.024 em) higher for small text. Both `Ā` and `ā` support precomposed and decomposed input.
- [Small-size comparison / 小字号对照](docs/review-v1.7.2-amacron.png)

## Changes in v1.7.1

- Redrawn upper accents give the diaeresis dots, macron, acute, grave, circumflex, tilde and ring more ink at text sizes across all nine weights. Regular has 92-unit dots with an 80-unit gap, and a 68-unit macron. Thin, ExtraLight and Light also have larger dots on `i` and `j`.
- The upper-right shoulder of the capital sharp S (`ẞ`) now turns smoothly into its diagonal.

## Changes in v1.7

[Six-language specimen / 六语排版样张](docs/specimen-v1.7.png)

- All nine weights cover the core letters of Spanish, French, Portuguese, Italian, Catalan and German. Composed and decomposed spellings have matching placement, advances and contextual M selection in words such as `Müller`. Narrow letters have optical kerning for overhanging accents.
- Dedicated drawings of `Æ æ Œ œ ß ẞ` support forms such as `cœur`, `Straße` and `GRÖẞE`. Grave, acute, circumflex, tilde and cedilla marks join the existing macron, diaeresis and ring.
- In `cèl·lula` and `CÈL·LULA`, the middle dot is smaller and centred between the stems. Legacy spellings with `ŀ` or `Ŀ` have the same layout. Scientific units such as `kJ·mol⁻¹` use the original middle dot.
- Publishing additions include `¿ ¡ „ ‚ ‹ › € ‰ § † ‡`, typographic and nonbreaking hyphens, and the ordinal indicators `ª º`. French ordinal endings such as `1ᵉʳ` and `2ᵈ` can use encoded superior letters or the OpenType `sups` feature.

## Changes in v1.6

- The new Greek letters `γ δ κ λ σ`, relations `≈ ≠` and arrows `← ↔` cover labels such as `IFN-γ`, `NF-κB`, `λ = 488 nm` and `3′←5′`.
- Thin space (U+2009) and narrow no-break space (U+202F) each measure 167 units in the 1000-unit em. No-break space (U+00A0) has the ordinary space width. Use the narrow no-break space in labels such as `37 °C`.
- `Å å ö` have matching decomposed forms. The Angstrom sign `Å` shares the drawing of `Å`. Combining macron, diaeresis and ring above attach to Latin letters, including the macron in `x̄`.
- OpenType `sups` and `subs` select the drawn superior and inferior digits from ordinary digits. The superior feature also covers the plus and minus signs.
- The two heaviest weights have wider gaps between the dots of `…`. Fine weights give `′` and `″` more ink. The pairs `5′`, `5″`, `Tu` and `Tw` have tighter spacing.

## Changes in v1.5

- Six new static weights extend the family to the full 100–900 range. Regular, Medium and Bold retain their v1.4 outlines, advances and kerning.
- The slashes of `0`, `⁰` and `₀` have weight-specific adjustments so that they stay clear of the bowl. The heavy weights allow extra space between paired quotation marks and between the strokes of `≤`, `≥` and `±`.

## Changes in v1.4

- Eleven kerning adjustments tighten the spacing in words such as `biology`, `Volume`, and `West`, and bring commas closer after T, V, and W.
- The lowercase a flows into its angled foot with a smooth curve, the two strokes of y meet cleanly, and h uses the inner shoulder of n.
- The superscript and subscript zeros (`⁰`, `₀`) have a shorter, lighter slash to leave more white space inside the bowl, especially in Bold.

## Changes in v1.3

- The micro sign `µ` (U+00B5) and Greek mu `μ` (U+03BC) share one upright glyph. New characters include `α β Δ`, superscript and subscript digits 0–9, superscript `⁺ ⁻`, and `→ ⇌ ≤ ≥`. Labels such as `65 μL`, `Ca²⁺`, `H₂O`, and `ΔG ≤ 0` use Molsans throughout.
- The optional **Scientific M** has diagonal strokes to distinguish `10 mM` from `10 mm`. The double-arch M remains the default for Molstage wordmarks.
- Q shares its bowl with O, the `il` pair is 24 design units tighter, and all three weights share a Windows descent of 244 units to accommodate the tips of bold j and y.

## Contextual M

Before a supported lowercase Latin letter, M uses the shorter of its two double-arch shapes. The taller M is the default in all other positions, including before capitals, digits or spaces, and on its own. Both forms share the same baseline and advance within each weight. OpenType contextual alternates (`calt`) select the shorter shape.

## Web use

Host the WOFF2 files and declare each static weight separately. For example:

```css
@font-face {
  font-family: "Molsans";
  src: url("./Molsans-Regular.woff2") format("woff2");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}
body {
  font-family: "Molsans", "Noto Sans SC", system-ui, sans-serif;
  font-variant-ligatures: contextual;
}

/* Opt in for captions or individual unit labels. */
.scientific-label {
  font-feature-settings: "ss01" 1;
}
```

## Build from source

Use macOS, the Xcode command-line tools, and Python 3. The vector design lives in [source/build.py](source/build.py); [source/family.py](source/family.py) applies the final spacing, weights and font metadata. The Swift helpers use Core Graphics.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
./build.sh
python tests/verify.py
```

## License

The fonts and repository material are released under the [MIT License](LICENSE).
