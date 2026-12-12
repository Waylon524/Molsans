# Molsans

Molsans 为 Molstage 的科学图注与正文设计。两套拉丁字体支持日常多语言排版和 H₂O、Ca²⁺ 等科学记号。

Molsans and Molsans Noto are two independently installable Latin font families for Molstage, each with nine weights. Molsans uses original outlines. Molsans Noto adapts Noto Sans 2.015.

## 拉丁字体下载 · Latin editions

两套字体都提供从 Thin（100）到 Black（900）的九个字重，可同时安装。在应用的字体菜单中按下表的家族名称选择。

| | Molsans v1.9.1 | Molsans Noto v1.9.1 |
| --- | --- | --- |
| 设计 | 自绘拉丁字母、数字和科学符号，包含手绘科学上下标与双拱 M | 以 Noto Sans 为底稿，重绘 M、S、G、a、e、g、λ 等字形，科学上下标沿用同字重的 Noto Sans |
| 安装后名称 | **Molsans** | **Molsans Noto** |
| 下载 | [九字重 ZIP（TTF、WOFF2）](dist/Molsans-Family.zip?raw=true) | [九字重 ZIP（TTF、WOFF2、CSS）](dist/noto/Molsans-Noto.zip?raw=true) |
| 样张 | [多语言排版](docs/specimen-v1.7.png) · [科学角标](docs/review-v1.7.3-scientific.png) | [九档字重与字符表（v1.9 PDF）](docs/Molsans-Noto-v1.9-Repertoire.pdf) |
| 字体许可 | [MIT](LICENSE) | [SIL OFL 1.1](dist/noto/OFL-Noto.txt) |

v1.9.1 修整自绘版 a 的右下收笔、o 的圆弧和双拱 M，保留原字宽。Molsans Noto 调整了粗字重小写 l 的回弯，并为 fT、fV、KA、RA、AA 和相邻的斜笔留出间隙。

v1.9 为 Molsans Noto 的 `ls` 增加了 0.018 em 字距，并将小写 e 的横画略微加粗、右下收笔向右上提。自绘版同步更新版本号。

v1.8 调整了 Molsans Noto 的单层 a 和无耳 g，重新平衡字顶两侧的笔厚。带重音的 à、á、ä、ā 等沿用新的 a。[与 v1.7.4 对照](docs/review-noto-v1.8-ag.png)

![相同字号下的两套 Molsans，左为自绘版，右为 Noto Sans 改绘版](docs/molsans-latin-editions.png)

## Molsans SC v1.0.3 · 简体中文

简体中文版使用独立的字体家族 **Molsans SC**，提供 9 档字重。[全套 ZIP（TTF、WOFF2、CSS）](dist/sc/MolsansSC-Family.zip?raw=true) · [Regular TTF](dist/sc/MolsansSC-Regular.ttf?raw=true) · [Molsans 在线样张](https://molstage.com/molsans)

v1.0.3 同步自绘版 v1.9.1。连续输入两个破折号「——」或省略号「……」时，OpenType `ccmp` 将它们排为两字宽的连续横线或六个等距居中点。单个符号保留西文排法。`kern` 收紧相邻的全角括号、书名号和点号。SemiBold 至 Black 还为「图」「酶」内部的点画留出空间。

[中英文字形与间距修订前后对照](docs/review-v1.9.1-sc-v1.0.3.png) · [初版九档字重对照](docs/molsans-sc-weights.png)

### 中文字形

「一」的两端保留方形切口。「子」顶部和「水」左侧的横撇以一段与两侧笔画相切的圆弧转向，内侧留有清晰折角。同一部件出现在「字、学、永」中时也沿用这套笔形。

![「子」上部和「水」左部的横撇放大对照，上排为调整前，下排为 v1.0](docs/molsans-sc-folds.png)

「子」的竖钩向左回转，钩尖轻轻上挑，再以平切收笔。同样的回挑用于「丁、寸、小、可」和相应偏旁，钩长随字内留白调整。[竖钩回挑样张](docs/molsans-sc-hooks.png) · [中西文笔端与转折对照](docs/molsans-sc-regular.png)

各字重均覆盖 GB 2312 的 6,763 个汉字、常用中文标点，以及独立竖钩「亅」、康熙部首「⼅」和笔画符号「㇚」。Regular 以思源黑体 SC Regular 为底稿，汉字保留全角字宽，字面缩至底稿的 97%。其余 8 档取自同版思源黑体的字重轴，以「一」的粗细与拉丁 I 的竖画配重。外折圆角和「子」的回挑随各档实际笔画宽度调整。

## Molsans Noto v1.9.1

S 和 s 的两端向内弯曲，G 的右下弧随字重向外舒展。æ 的横画沿同一条斜线贯通两侧，粗字重的左下字腔留出额外空间。新版保留双拱 M、直杆 I、无小耳 g 和左脚上挑的 λ。网页使用字体包内的 `woff2/molsans-noto.css`，通过 `font-weight` 选择 100–900。

## Molsans v1.9.1 · 自绘版

自绘版加厚科学上下标，并将 λ 左脚的末端收成上挑的弧线。[λ 修改对照](docs/review-v1.7.4-lambda.png)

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

To build and validate Molsans Noto, install the same Python dependencies and supply the original Noto Sans 2.015 variable font.

```sh
python source/latin_noto.py /path/to/NotoSans-VariableFont_wdth,wght.ttf
python tests/verify_latin_noto.py /path/to/NotoSans-VariableFont_wdth,wght.ttf
```

### 构建简体中文版

构建中文版需要 Python 3、仓库中 9 档拉丁字体和 Adobe 2.005R 的两个底稿。将底稿放在同一目录，替换下面的目录路径即可。第一个命令生成 Regular，第二个生成其余 8 档、网页样式表及全套 ZIP，输出均在 `dist/sc/`。[Regular 底稿](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/OTF/SimplifiedChinese/SourceHanSansSC-Regular.otf) · [可变底稿](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/Variable/OTF/SourceHanSansSC-VF.otf)

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
donors=/path/to/source-han-sans
python source/sc/build.py --source-han "$donors/SourceHanSansSC-Regular.otf"
python source/sc/weights.py --source-han "$donors/SourceHanSansSC-Regular.otf" --variable "$donors/SourceHanSansSC-VF.otf"
```

## License

Molsans SC 各字重按 SIL Open Font License 1.1 分发。随字体提供思源黑体的版权和许可文本，以及原作 Molsans 的 MIT 声明。[中文字体许可](dist/sc/OFL.txt) · [Molsans 原作声明](dist/sc/MIT-Molsans.txt)

Molsans Noto fonts are distributed under the [SIL Open Font License 1.1](dist/noto/OFL-Noto.txt). The original Molsans fonts and project code use the [MIT License](LICENSE). Each ZIP archive includes its respective notices.
