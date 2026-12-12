# Molsans

Molsans 为 Molstage 的科学图注和正文设计。**Molsans** 提供拉丁字母、数字与科学记号，**Molsans SC** 在同一套字形上加入简体中文。两套字体均提供从 Thin（100）到 Black（900）的 9 个静态字重。

![Molsans 与 Molsans SC 的正文、图注和九档字重](docs/molsans.png)

## 下载与安装

| 家族 | 全套下载 | Regular | 网页样式 |
| --- | --- | --- | --- |
| Molsans v2.0 | [ZIP](dist/Molsans-Family.zip?raw=true) | [TTF](dist/Molsans-Regular.ttf?raw=true) · [WOFF2](dist/Molsans-Regular.woff2?raw=true) | [molsans.css](dist/molsans.css) |
| Molsans SC v1.1 | [ZIP](dist/sc/MolsansSC-Family.zip?raw=true) | [TTF](dist/sc/MolsansSC-Regular.ttf?raw=true) · [WOFF2](dist/sc/MolsansSC-Regular.woff2?raw=true) | [molsans-sc.css](dist/sc/molsans-sc.css) |

桌面端安装 ZIP 中的 TTF。需要中英混排时，直接选择 **Molsans SC** 即可。网页端将包内的 `woff2/` 目录完整复制到站点，再载入对应的 CSS。

从 v1.x 升级时，原自绘版已停用。Molsans v2.0 沿用原改绘版 v1.9.1 的轮廓、字宽和字距，统一使用 `Molsans` 家族名与 `Molsans-*.ttf`、`Molsans-*.woff2` 文件名。使用旧自绘版排版的文档可能重新换行。

## 字形与排版

Molsans 以 Noto Sans 2.015 为底稿，保留双拱 M、单层 a、无耳 g、倾斜横画 e 和左脚上挑的 λ。[字符清单](source/repertoire.txt) 包含 246 个 Unicode 码位，覆盖常用西欧语言字母、重音、科学上下标和符号，例如 H₂O、Ca²⁺ 与 ΔG ≤ 0。大写 M 后接小写字母时会略微降低。需要区分 10 mM 与 10 mm 时，可在单位上开启 `ss01`，切换到斜笔形 M。

Molsans SC 覆盖 GB 2312 的 6,763 个汉字和常用中文标点。汉字基于思源黑体 SC 2.005R，保留原有的九档粗细、全角字宽、平切笔端、圆滑外折与竖钩回挑。[九档字重](docs/molsans-sc-weights.png) · [中文笔形](docs/molsans-sc-regular.png) · [横撇](docs/molsans-sc-folds.png) · [竖钩](docs/molsans-sc-hooks.png)

在支持 OpenType 的排版环境中，连续两个破折号「——」连成一线，两个省略号「……」排成六个等距居中点。相邻的全角括号、书名号和点号会按组合收紧。单个破折号和省略号保留西文排法。

```css
body {
  font-family: "Molsans SC", sans-serif;
  font-weight: 400;
}
.scientific-unit {
  font-feature-settings: "ss01" 1;
}
```

## 从源码构建

安装 Python 3 和 [构建依赖](requirements.txt)。拉丁版使用 Noto Sans 2.015 可变字体。将以下路径改为本机底稿路径。构建脚本会校验文件的 SHA-256。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
noto="/path/to/NotoSans-VariableFont_wdth,wght.ttf"
./build.sh "$noto"
python tests/verify.py "$noto"
```

中文版使用已构建的 9 档 Molsans 以及 Adobe 2.005R 的 [Regular 底稿](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/OTF/SimplifiedChinese/SourceHanSansSC-Regular.otf) 和 [可变底稿](https://github.com/adobe-fonts/source-han-sans/raw/2.005R/Variable/OTF/SourceHanSansSC-VF.otf)。

```sh
donors=/path/to/source-han-sans
python source/sc/build.py --source-han "$donors/SourceHanSansSC-Regular.otf"
python source/sc/weights.py --source-han "$donors/SourceHanSansSC-Regular.otf" --variable "$donors/SourceHanSansSC-VF.otf"
python tests/verify_sc_weights.py
python tests/verify_sc_folds.py
python tests/verify_sc_hooks.py "$donors/SourceHanSansSC-Regular.otf"
```

## 许可

两套字体均按 SIL Open Font License 1.1 分发。字体包附有 [Noto Sans 许可](dist/OFL.txt)，中文版另附 [思源黑体许可](dist/sc/OFL.txt)。项目原创代码采用 [MIT 许可](LICENSE)。
