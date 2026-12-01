# Molsans

Molsans 是为 Molstage 设计的无衬线字体家族。拉丁字母以双拱形大写 M 为标志，简体中文版沿用它的平切笔端与圆滑外折。一份 Molsans SC Regular 就能混排中文、拉丁字母、数字和科学符号，例如「图 2 中的比例尺为 5 nm」。

Molsans is a sans-serif family designed for Molstage. Molsans SC v1.0 pairs Simplified Chinese with the original Latin letterforms in a single Regular font.

## 下载

| 字体 | 桌面安装 | 网页使用 |
| --- | --- | --- |
| Molsans SC Regular v1.0 · 简体中文，400 字重 | [下载 TTF](dist/sc/MolsansSC-Regular.ttf?raw=true) | [下载 WOFF2](dist/sc/MolsansSC-Regular.woff2?raw=true) |
| Molsans v1.7.2 · 拉丁字族，9 个字重 | [下载全套 ZIP（含 TTF 和 WOFF2）](dist/Molsans-Family.zip?raw=true) | [Regular WOFF2](dist/Molsans-Regular.woff2?raw=true) |

双击 TTF 安装后，在应用的字体菜单中选择 **Molsans SC**，字形选择 **Regular**。仅需西文排版时，可选用独立的拉丁字族。[Molsans 在线样张](https://molstage.com/molsans)

## 中文字形

「一」的两端保留方形切口。「子」顶部和「水」左侧的横撇以一段与两侧笔画相切的圆弧转向，内侧留有清晰折角。同一部件出现在「字、学、永」中时也沿用这套笔形。

![「子」上部和「水」左部的横撇放大对照，上排为调整前，下排为 v1.0](docs/molsans-sc-folds.png)

「子」的竖钩向左回转，钩尖轻轻上挑，再以平切收笔。同样的回挑用于「丁、寸、小、可」和相应偏旁，钩长随字内留白调整。[竖钩回挑样张](docs/molsans-sc-hooks.png) · [中西文笔端与转折对照](docs/molsans-sc-regular.png)

中文部分以思源黑体 SC Regular 为底稿，覆盖 GB 2312 的 6,763 个汉字及常用中文标点。汉字保留全角字宽，字面缩至底稿的 97%，与 Molsans Regular 的数字和西文字母搭配。另收录了独立的竖钩「亅」、康熙部首「⼅」及笔画符号「㇚」。

## 拉丁字体

Molsans v1.7.2 提供从 Thin 到 Black 的 9 个静态字重（100–900），支持英语、西班牙语、法语、葡萄牙语、意大利语、加泰罗尼亚语和德语的常用字符。科学图注可直接排入 H₂O、Ca²⁺、65 μL 等写法。[拉丁多语言样张](docs/specimen-v1.7.png)

默认的双拱形 M 在后接小写字母时会略微降低，以配合词形。排印「10 mM」这类单位时，可使用 OpenType 的 `ss01` 切换为斜笔形 M。

## 网页使用

将中文 WOFF2 与样式表放在同一目录，即可用一个字体声明排印中西文。

```css
@font-face {
  font-family: "Molsans SC";
  src: url("./MolsansSC-Regular.woff2") format("woff2");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

body {
  font-family: "Molsans SC", sans-serif;
}
```

## 从源码构建

构建中文版需要 Python 3、仓库中的 `dist/Molsans-Regular.ttf`，以及指定版本的思源黑体文件。下载底稿后，将下方最后一行的路径替换为本机路径。构建脚本会校验底稿，并将 TTF 和 WOFF2 写入 `dist/sc/`。[下载思源黑体 SC Regular 2.005R](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/OTF/SimplifiedChinese/SourceHanSansSC-Regular.otf)

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python source/sc/build.py --source-han /path/to/SourceHanSansSC-Regular.otf
```

如需重建拉丁字族，可在装有 Xcode 命令行工具的 macOS 上，于仓库根目录运行 `./build.sh`。

## 许可

Molsans SC Regular 按 SIL Open Font License 1.1 分发。随字体提供思源黑体的版权和许可文本，以及原作 Molsans 的 MIT 声明。[中文字体许可](dist/sc/OFL.txt) · [Molsans 原作声明](dist/sc/MIT-Molsans.txt)

独立的拉丁字体与项目原创代码使用 MIT 许可。[MIT License](LICENSE)
