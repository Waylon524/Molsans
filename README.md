# Molsans

Molsans is a Latin sans-serif typeface designed for [Molstage](https://molstage.com/en/). Its double-arch M, curved lowercase l, and rounded joins give it a quiet signature alongside scientific illustrations.

Molsans 是为 Molstage 设计的拉丁无衬线字体。v1.3 提供 Regular、Medium 和 Bold 三个独立字重，覆盖 144 个 Unicode 码位，包含英文字母、等宽数字、完整 ASCII 标点，以及生物学图注常用的希腊字母、上下标和运算符。中英混排时可搭配中文字体。

![Molsans v1.3 specimen with scientific labels, the two M styles, and three weights](docs/specimen-v1.3.png)

[Online specimen and font details / 在线样张](https://molstage.com/molsans)

## Download

| Style | Weight | Desktop | Web |
| --- | ---: | --- | --- |
| Regular | 400 | [TTF](dist/Molsans-Regular.ttf) | [WOFF2](dist/Molsans-Regular.woff2) |
| Medium | 500 | [TTF](dist/Molsans-Medium.ttf) | [WOFF2](dist/Molsans-Medium.woff2) |
| Bold | 700 | [TTF](dist/Molsans-Bold.ttf) | [WOFF2](dist/Molsans-Bold.woff2) |

[Versioned downloads and ZIP archive](https://github.com/Waylon524/Molsans/releases)

## New in v1.3

- The micro sign `µ` (U+00B5) and Greek mu `μ` (U+03BC) share one upright glyph. New characters include `α β Δ`, superscript and subscript digits 0–9, superscript `⁺ ⁻`, and `→ ⇌ ≤ ≥`. Labels such as `65 μL`, `Ca²⁺`, `H₂O`, and `ΔG ≤ 0` use Molsans throughout.
- The optional **Scientific M** has diagonal strokes to distinguish `10 mM` from `10 mm`. The double-arch M remains the default for Molstage wordmarks.
- Q shares its bowl with O, the `il` pair is 24 design units tighter, and all three weights share a Windows descent of 244 units to accommodate the tips of bold j and y.

## Contextual M

Before a lowercase ASCII letter, M uses the shorter of its two double-arch shapes. The taller M is the default in all other positions, including before capitals, digits or spaces, and on its own. Both forms share the same baseline and advance within each weight. This uses OpenType contextual alternates (`calt`); if disabled, only the taller M appears.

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
