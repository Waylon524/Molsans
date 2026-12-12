# Molsans

为 Molstage 的科学图注和正文设计的无衬线字体。**写中文或中英混排，选 Molsans SC。** 只用拉丁字母、希腊字母和科学符号时，可以选体积更小的 Molsans。

[![Molsans 中英文样张，一滴水里的微观世界，含化学式、波长和比例尺](docs/molsans.png)](docs/Molsans-v2.1-Specimen.pdf)

## 下载

| 字体 | 字符覆盖 | 全套下载 | 只取 Regular |
| --- | --- | --- | --- |
| **Molsans SC 1.2** | 含 Molsans 的全部字符、GB 2312 的 6,763 个汉字、增补字「鎓」及常用中文标点 | [ZIP · 约 22 MB][sc] | [TTF](dist/sc/MolsansSC-Regular.ttf?raw=true) · [WOFF2](dist/sc/MolsansSC-Regular.woff2?raw=true) |
| **Molsans 2.1** | 295 个码位，含拉丁字母、希腊字母、数字、上下标和科学符号 | [ZIP · 约 565 KB][latin] | [TTF](dist/Molsans-Regular.ttf?raw=true) · [WOFF2](dist/Molsans-Regular.woff2?raw=true) |

[24 页字样册（PDF）][pdf] · [版本说明与校验值][release] · [拉丁版字符清单](source/repertoire.txt)

每套 ZIP 都提供 100 到 900 的 9 档静态字重，内含桌面用 TTF、网页用 WOFF2、CSS 和许可文件。

**桌面安装**　解压后安装 `ttf/` 中需要的字重。日常正文用 Regular，标题可从 Bold 开始。Molsans SC 已包含英文，混排时只需安装这一套。

**从 Molsans 1.x 升级**　原先的 Molsans Noto 现已更名为 Molsans，旧自绘版停止维护。安装前请停用旧版同名字体。旧文档若指定了 `Molsans Noto`，请改选 `Molsans`。使用旧自绘版的文档可能重新换行。

## 字形与混排

Molsans 的大写 M 有两道圆拱，后接小写字母时略微降低。小写 a 采用单层结构，g 去掉右上方的小耳，e 的横画微微上扬。中文保留平切笔端，在横撇外侧做圆滑转折，竖钩末端略向上挑。

Molsans SC 的 100 至 400 字重与 Molsans 共用同档西文字形。从 500 开始，西文和数字的笔画逐步加粗，与汉字的黑度相配。比如 SC 的 Bold 使用完整的中文粗体，搭配 Molsans SemiBold 的西文字形。

![Molsans SC 从 Thin 到 Black 的混排样张](docs/molsans-sc-weights.png)

[中文笔形](docs/molsans-sc-regular.png) · [横撇](docs/molsans-sc-folds.png) · [竖钩](docs/molsans-sc-hooks.png)

### 科学记号

- 两套字体均含 24 个希腊字母的大小写、词尾 ς 和 ϑ、ϕ、ϖ、ϰ、ϱ、ϵ 等变体。图注可直接输入 `ΔG ≤ 0`、`λ = 488 nm`、`Ca²⁺`、`H₂O`、`5′ → 3′` 和 `37 ℃`。
- 排版 `10 mm` 和 `10 mM` 时，在单位上启用 OpenType 样式集 `ss01`，大写 M 会改用斜笔，小写 m 保留双拱。
- 在支持 OpenType 的排版环境中，Molsans SC 会把「——」连成一线，把「……」排成六个居中点，并调整中文引号、括号和句末标点之间的留白。

## 网页使用

将 ZIP 中的 `woff2/` 目录完整复制到网站的 `fonts/` 下。样式表和字体文件保留在同一目录。

```html
<link rel="stylesheet" href="/fonts/woff2/molsans-sc.css">
<style>
  body { font-family: "Molsans SC", sans-serif; }
  .unit { font-feature-settings: "ss01" 1; }
</style>
<p>标尺为 10 mm，图例标注为 <span class="unit">10 mM</span>。</p>
```

使用拉丁版时，改为引入 `molsans.css`，并将字体名换成 `"Molsans"`。

## 从源码构建

使用 Python 3.11 或更高版本，在仓库根目录运行。构建脚本会核对以下底稿的 SHA-256。

| 底稿 | 版本 | 用途 |
| --- | --- | --- |
| [Noto Sans 可变字体（`wdth`、`wght`）](https://fonts.gstatic.com/s/notosans/v42/o-0IIpQlx3QUlC5A4PNb4j5Ba_2c7A.ttf) | 2.015 | 两套字体的西文字形与科学符号 |
| [Source Han Sans SC Regular](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/OTF/SimplifiedChinese/SourceHanSansSC-Regular.otf) | 2.005R | 中文常规体和笔形参照 |
| [Source Han Sans SC VF](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/Variable/OTF/SourceHanSansSC-VF.otf) | 2.005R | 中文其余字重 |

将上表第一项保存为 `NotoSans-VariableFont_wdth,wght.ttf`。本项目使用 Google Fonts 下载包中的文件，SHA-256 为 `7b8cac46a1c86d2533a616b1fcf4e1926b8e39bda69034508b0df96791f56d97`。

将 `sources` 改成存放底稿的目录。只构建拉丁版时，运行第一段即可。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt

sources="/path/to/fonts"
noto="$sources/NotoSans-VariableFont_wdth,wght.ttf"
./build.sh "$noto"
python3 tests/verify.py "$noto"
```

继续构建 Molsans SC。先生成 Regular，再生成其余字重并打包。

```sh
regular="$sources/SourceHanSansSC-Regular.otf"
variable="$sources/SourceHanSansSC-VF.otf"
python3 source/sc/build.py --source-han "$regular"
python3 source/sc/weights.py --noto "$noto" --source-han "$regular" --variable "$variable"

python3 tests/verify_sc_weights.py
python3 tests/verify_sc_folds.py
python3 tests/verify_sc_hooks.py "$regular"
```

构建产物分别位于 [dist/](dist/) 和 [dist/sc/](dist/sc/)。

## 许可

字体按 SIL Open Font License 1.1 分发。下载包附带 [Noto Sans 许可](dist/OFL.txt)，中文版另附 [思源黑体许可](dist/sc/OFL.txt)。项目原创代码采用 [MIT 许可](LICENSE)。

[sc]: https://github.com/Waylon524/Molsans/releases/download/v2.1/MolsansSC-v1.2.zip
[latin]: https://github.com/Waylon524/Molsans/releases/download/v2.1/Molsans-v2.1.zip
[pdf]: https://github.com/Waylon524/Molsans/releases/download/v2.1/Molsans-v2.1-Specimen.pdf
[release]: https://github.com/Waylon524/Molsans/releases/tag/v2.1
