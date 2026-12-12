"""Render the Molsans SC Regular, Rounded, or early corner specimens."""

import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
REGULAR = ROOT / "dist/sc/MolsansSC-Regular.ttf"
ROUNDED = ROOT / "dist/sc/MolsansSC-Rounded-Regular.ttf"
SQUARE = ROOT / "dist/sc/MolsansSC-Square-Regular.ttf"
SOFT = ROOT / "dist/sc/MolsansSC-Soft-Regular.ttf"
DOCS = ROOT / "docs"
HEITI = Path("/System/Library/Fonts/STHeiti Medium.ttc")

PAPER = "#faf9f6"
INK = "#202623"
ACCENT = "#315c50"
RULE = "#cbd1c9"


def render_weights():
    sheet = Image.new("RGB", (1056, 780), PAPER)
    draw = ImageDraw.Draw(sheet)
    face = ImageFont.truetype(str(REGULAR), 37)
    label = face.font_variant(size=18)
    draw.text((40, 61), "Molsans SC", font=face, fill=INK, anchor="ls")
    draw.text((1016, 60), "简体中文 · 九档字重", font=label, fill=ACCENT, anchor="rs")
    draw.line((40, 87, 1016, 87), fill=INK, width=2)
    for i, style in enumerate(("Thin", "ExtraLight", "Light", "Regular", "Medium",
                               "SemiBold", "Bold", "ExtraBold", "Black"), start=1):
        baseline = 70 + i * 75
        font = ImageFont.truetype(str(REGULAR.with_name(f"MolsansSC-{style}.ttf")), 47)
        draw.text((40, baseline), str(i * 100), font=label, fill=ACCENT, anchor="ls")
        draw.text((112, baseline), style, font=label, fill=INK, anchor="ls")
        draw.text((262, baseline), "分子生物学  H₂O", font=font, fill=INK, anchor="ls")
        draw.text((732, baseline), "水通道蛋白 · 5 μm", font=font.font_variant(size=24),
                  fill=INK, anchor="ls")
        if i < 9:
            draw.line((40, baseline + 21, 1016, baseline + 21), fill=RULE)
    DOCS.mkdir(parents=True, exist_ok=True)
    sheet.save(DOCS / "molsans-sc-weights.png")


def render_regular():
    sheet = Image.new("RGB", (1000, 606), PAPER)
    draw = ImageDraw.Draw(sheet)
    face = ImageFont.truetype(str(REGULAR), 40)
    label = face.font_variant(size=17)
    draw.text((40, 64), "Molsans SC Regular", font=face, fill=INK, anchor="ls")
    draw.text((960, 62), "平切笔端　圆形外折", font=label, fill=ACCENT, anchor="rs")
    draw.line((40, 88, 960, 88), fill=INK, width=2)

    # At this size the turn on the lower left of L and 山 is visible,
    # including the difference between the outside curve and inside corner.
    headline = face.font_variant(size=190)
    for x, pair in ((271, "L 山"), (726, "E 己")):
        draw.text((x, 284), pair, font=headline, fill=INK, anchor="ms")
    draw.line((40, 329, 960, 329), fill=RULE)

    sample_face = face.font_variant(size=57)
    for title, sample, baseline in (
        ("平切笔端", "H   一 十 山 己 口 国", 406),
        ("回挑竖钩", "子 丁 寸 小 水 永 了", 491),
    ):
        draw.text((40, baseline - 12), title, font=label, fill=ACCENT, anchor="ls")
        draw.text((176, baseline), sample, font=sample_face, fill=INK, anchor="ls")
    draw.line((40, 527, 960, 527), fill=RULE)

    draw.text((40, 575), "24 px", font=label, fill=ACCENT, anchor="ls")
    draw.text((176, 575), "荧光显微镜下的细胞核，比例尺为 5 μm。",
              font=face.font_variant(size=24), fill=INK, anchor="ls")
    DOCS.mkdir(parents=True, exist_ok=True)
    sheet.save(DOCS / "molsans-sc-regular.png")


def render_hooks():
    from fontTools.ttLib import TTFont
    from build import add_han
    from source_han import DEFAULT_DONOR, adapted_glyphs, read_donor

    sample = "子丁寸小可水"
    reference = BytesIO()
    with TTFont(ROOT / "dist/Molsans-Regular.ttf") as latin, read_donor(DEFAULT_DONOR) as donor:
        glyphs, advances = adapted_glyphs(donor, latin.getBestCmap(), characters=sample)
        add_han(latin, glyphs, advances)
        latin.save(reference)
    reference.seek(0)

    sheet = Image.new("RGB", (1000, 572), PAPER)
    draw = ImageDraw.Draw(sheet)
    face = ImageFont.truetype(str(REGULAR), 39)
    label = face.font_variant(size=18)
    draw.text((40, 60), "Molsans SC Regular", font=face, fill=INK, anchor="ls")
    draw.text((960, 57), "回挑竖钩", font=label, fill=ACCENT, anchor="rs")
    draw.line((40, 84, 960, 84), fill=INK, width=2)
    for title, font, baseline in (
        ("原笔形", ImageFont.truetype(reference, 117), 215),
        ("回挑", face.font_variant(size=117), 360),
    ):
        draw.text((40, baseline - 24), title, font=label, fill=ACCENT, anchor="ls")
        draw.text((171, baseline), sample, font=font, fill=INK, anchor="ls")
    draw.line((40, 409, 960, 409), fill=RULE)
    draw.text((40, 472), "部件", font=label, fill=ACCENT, anchor="ls")
    draw.text((171, 472), "孩　河　时　打　孙　删", font=face.font_variant(size=38), fill=INK, anchor="ls")
    draw.text((40, 537), "正文", font=label, fill=ACCENT, anchor="ls")
    draw.text((171, 537), "水通道蛋白可加快水分子跨膜运输。", font=face.font_variant(size=24), fill=INK, anchor="ls")
    DOCS.mkdir(parents=True, exist_ok=True)
    sheet.save(DOCS / "molsans-sc-hooks.png")


def render_folds(reference):
    sheet = Image.new("RGB", (1000, 664), PAPER)
    draw = ImageDraw.Draw(sheet)
    face = ImageFont.truetype(str(REGULAR), 40)
    label = face.font_variant(size=18)
    draw.text((40, 60), "Molsans SC Regular", font=face, fill=INK, anchor="ls")
    draw.text((960, 57), "横撇转折", font=label, fill=ACCENT, anchor="rs")
    draw.line((40, 84, 960, 84), fill=INK, width=2)

    # Each window is anchored to the same point in the 1000-unit em in both
    # versions. Clipping the actual glyph includes the adjoining stroke edges.
    zoom = 600
    columns = (("子", "子 · 上部", 136, 292, 788),
               ("水", "水 · 左部", 568, 39, 608))
    for _, title, x, _, _ in columns:
        draw.text((x, 121), title, font=label, fill=ACCENT, anchor="ls")
    for title, path, y in (("原笔形", reference, 139), ("新版", REGULAR, 336)):
        detail = ImageFont.truetype(str(path), zoom)
        draw.text((40, y + 90), title, font=label, fill=ACCENT, anchor="ls")
        for char, _, x, left, top in columns:
            window = Image.new("RGB", (392, 171), "#eff0eb")
            origin = (-round(left * zoom / 1000), round(top * zoom / 1000))
            ImageDraw.Draw(window).text(origin, char, font=detail, fill=INK, anchor="ls")
            sheet.paste(window, (x, y))
    draw.line((40, 539, 960, 539), fill=RULE)
    draw.text((40, 588), "词组", font=label, fill=ACCENT, anchor="ls")
    draw.text((136, 588), "孩子　学习　水分　永久", font=face.font_variant(size=36),
              fill=INK, anchor="ls")
    draw.text((40, 637), "正文", font=label, fill=ACCENT, anchor="ls")
    draw.text((136, 637), "水通道蛋白可加快水分子跨膜运输。", font=face.font_variant(size=22),
              fill=INK, anchor="ls")
    DOCS.mkdir(parents=True, exist_ok=True)
    sheet.save(DOCS / "molsans-sc-folds.png")


def render_corners():
    sheet = Image.new("RGB", (1000, 548), PAPER)
    draw = ImageDraw.Draw(sheet)
    latin = ImageFont.truetype(str(SQUARE), 42)
    chinese_labels = HEITI.is_file()
    if chinese_labels:
        label = ImageFont.truetype(str(HEITI), 23, index=1)
    else:
        label = latin.font_variant(size=23)

    draw.text((38, 65), "Molsans SC", font=latin, fill=INK, anchor="ls")
    draw.text((962, 62), "中文转角试样" if chinese_labels else "Corner study",
              font=label, fill=ACCENT, anchor="rs")
    draw.line((38, 90, 962, 90), fill=INK, width=2)

    # Each row uses the same baseline and shaping conditions for both faces.
    # The small-size rows are drawn directly on the final pixel grid.
    rows = [(14, 364), (18, 423), (32, 509)]
    row_label = latin.font_variant(size=16)
    for size, baseline in rows:
        draw.text((38, baseline), f"{size} px", font=row_label, fill=ACCENT, anchor="ls")
    for y in (322, 388, 451):
        draw.line((38, y, 962, y), fill=RULE)

    columns = [(SQUARE, 109, "方折", "Square"), (SOFT, 563, "微圆折", "Soft")]
    for path, x, title, english in columns:
        display = ImageFont.truetype(str(path), 123)
        draw.text((x, 138), title if chinese_labels else english, font=label,
                  fill=ACCENT, anchor="ls")
        draw.text((x, 274), "口日田", font=display, fill=INK, anchor="ls")
        for size, baseline in rows:
            face = display.font_variant(size=size)
            draw.text((x, baseline), "口日田   H₂O   5 μm", font=face,
                      fill=INK, anchor="ls")

    DOCS.mkdir(parents=True, exist_ok=True)
    sheet.save(DOCS / "molsans-sc-corners.png")


def render_rounded():
    sheet = Image.new("RGB", (1000, 536), PAPER)
    draw = ImageDraw.Draw(sheet)
    rounded = ImageFont.truetype(str(ROUNDED), 40)
    label = rounded.font_variant(size=17)
    draw.text((40, 63), "Molsans SC Rounded", font=rounded, fill=INK, anchor="ls")
    draw.text((960, 62), "Regular", font=rounded.font_variant(size=25), fill=ACCENT, anchor="rs")
    draw.line((40, 88, 960, 88), fill=INK, width=2)

    for title, face, baseline in (
        ("平切笔端", ImageFont.truetype(str(REGULAR), 98), 201),
        ("圆体", rounded.font_variant(size=98), 326),
    ):
        draw.text((40, baseline - 27), title, font=label, fill=ACCENT, anchor="ls")
        draw.text((172, baseline), "一十口日田永林国", font=face, fill=INK, anchor="ls")
    draw.line((40, 364, 960, 364), fill=RULE)

    for size, baseline, caption in (
        (32, 429, "水分子通过水通道蛋白穿过细胞膜。"),
        (18, 490, "荧光显微图中的比例尺为 5 μm。"),
    ):
        draw.text((40, baseline), f"{size} px", font=label, fill=ACCENT, anchor="ls")
        draw.text((172, baseline), caption, font=rounded.font_variant(size=size),
                  fill=INK, anchor="ls")
    DOCS.mkdir(parents=True, exist_ok=True)
    sheet.save(DOCS / "molsans-sc-rounded.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--corners", action="store_true", help="render the original two-face corner study")
    group.add_argument("--rounded", action="store_true", help="compare the Rounded and Regular faces")
    group.add_argument("--hooks", action="store_true", help="compare original and lifted vertical hooks")
    group.add_argument("--folds", action="store_true", help="compare the diagonal folds of 子 and 水")
    group.add_argument("--weights", action="store_true", help="compare the nine static SC faces")
    parser.add_argument("--reference", type=Path, help="previous Molsans SC Regular TTF for the fold comparison")
    args = parser.parse_args()
    if args.folds != (args.reference is not None):
        parser.error("use --folds and --reference PATH together")
    if args.weights:
        render_weights()
    elif args.folds:
        render_folds(args.reference)
    elif args.corners:
        render_corners()
    elif args.rounded:
        render_rounded()
    elif args.hooks:
        render_hooks()
    else:
        render_regular()
