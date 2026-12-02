# Molsans

Molsans 是为 Molstage 设计的无衬线字体家族。拉丁字母以双拱形大写 M 为标志，简体中文版沿用它的平切笔端与圆滑外折。Molsans SC 的 9 个字重都能混排中文、拉丁字母、数字和科学符号，例如「图 2 中的比例尺为 5 nm」。

Molsans is a sans-serif family designed for Molstage. Molsans SC v1.0 pairs Simplified Chinese with the original Latin letters and scientific symbols in nine static weights, from Thin to Black.

## 下载

| 字体 | 桌面安装 | 网页使用 |
| --- | --- | --- |
| Molsans SC v1.0 · 简体中文，9 个字重 | [下载全套 ZIP（含 TTF 和 WOFF2）](dist/sc/MolsansSC-Family.zip?raw=true) · [单独下载 Regular TTF](dist/sc/MolsansSC-Regular.ttf?raw=true) | [九档 WOFF2 和 CSS](dist/sc) · [Regular WOFF2](dist/sc/MolsansSC-Regular.woff2?raw=true) |
| Molsans v1.7.2 · 拉丁字族，9 个字重 | [下载全套 ZIP（含 TTF 和 WOFF2）](dist/Molsans-Family.zip?raw=true) | [Regular WOFF2](dist/Molsans-Regular.woff2?raw=true) |

解压后安装 `ttf/` 中需要的字重，在应用的字体菜单中选择 **Molsans SC**。每档汉字与同档原版拉丁字形配对，字重从 Thin（100）到 Black（900），间隔为 100。[Molsans 在线样张](https://molstage.com/molsans)

![Molsans SC 九档字重的中西文对照](docs/molsans-sc-weights.png)

## 中文字形

「一」的两端保留方形切口。「子」顶部和「水」左侧的横撇以一段与两侧笔画相切的圆弧转向，内侧留有清晰折角。同一部件出现在「字、学、永」中时也沿用这套笔形。

![「子」上部和「水」左部的横撇放大对照，上排为调整前，下排为 v1.0](docs/molsans-sc-folds.png)

「子」的竖钩向左回转，钩尖轻轻上挑，再以平切收笔。同样的回挑用于「丁、寸、小、可」和相应偏旁，钩长随字内留白调整。[竖钩回挑样张](docs/molsans-sc-hooks.png) · [中西文笔端与转折对照](docs/molsans-sc-regular.png)

各字重均覆盖 GB 2312 的 6,763 个汉字、常用中文标点，以及独立竖钩「亅」、康熙部首「⼅」和笔画符号「㇚」。Regular 以思源黑体 SC Regular 为底稿，汉字保留全角字宽，字面缩至底稿的 97%。其余 8 档取自同版思源黑体的字重轴，以「一」的粗细与拉丁 I 的竖画配重。外折圆角和「子」的回挑随各档实际笔画宽度调整。

## 拉丁字体

Molsans v1.7.2 提供从 Thin 到 Black 的 9 个静态字重（100–900），支持英语、西班牙语、法语、葡萄牙语、意大利语、加泰罗尼亚语和德语的常用字符。科学图注可直接排入 H₂O、Ca²⁺、65 μL 等写法。[拉丁多语言样张](docs/specimen-v1.7.png)

默认的双拱形 M 在后接小写字母时会略微降低，以配合词形。排印「10 mM」这类单位时，可使用 OpenType 的 `ss01` 切换为斜笔形 M。

## 网页使用

将全套下载包中的 `woff2/` 目录复制到网站，载入随附的样式表，然后用 `font-weight` 选择字重。

```html
<link rel="stylesheet" href="./woff2/molsans-sc.css">
```

```css
body {
  font-family: "Molsans SC", sans-serif;
  font-weight: 400;
}

h1 {
  font-weight: 700;
}
```

## 从源码构建

构建中文版需要 Python 3、仓库中 9 档拉丁字体和 Adobe 2.005R 的两个底稿。将底稿放在同一目录，替换下面的目录路径即可。第一个命令生成 Regular，第二个生成其余 8 档、网页样式表及全套 ZIP，输出均在 `dist/sc/`。[Regular 底稿](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/OTF/SimplifiedChinese/SourceHanSansSC-Regular.otf) · [可变底稿](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/Variable/OTF/SourceHanSansSC-VF.otf)

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
donors=/path/to/source-han-sans
python source/sc/build.py --source-han "$donors/SourceHanSansSC-Regular.otf"
python source/sc/weights.py --source-han "$donors/SourceHanSansSC-Regular.otf" --variable "$donors/SourceHanSansSC-VF.otf"
```

如需重建拉丁字族，可在装有 Xcode 命令行工具的 macOS 上，于仓库根目录运行 `./build.sh`。

## 许可

Molsans SC 各字重按 SIL Open Font License 1.1 分发。随字体提供思源黑体的版权和许可文本，以及原作 Molsans 的 MIT 声明。[中文字体许可](dist/sc/OFL.txt) · [Molsans 原作声明](dist/sc/MIT-Molsans.txt)

独立的拉丁字体与项目原创代码使用 MIT 许可。[MIT License](LICENSE)
