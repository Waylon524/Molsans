"""Fit the nine Molsans SC weights to the original Han stroke progression."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from hashlib import sha256

import pathops
from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.roundingPen import RoundingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from build import ROOT, SC_VERSION, add_han, name_font
from punctuation import add_punctuation
from diagonal_folds import smooth_folds
from soft_corners import round_joins
from source_han import DEFAULT_DONOR, EXTRA_HAN, HOOK_FORMS, PUNCTUATION, gb2312_han, read_donor
from weight_hooks import draw_weighted_strokes, hook_map

sys.path.insert(0, str(ROOT / "source"))
from latin import DEFAULT_NOTO, make_face, prepare_donor


# Keep the original SC weight progression independent of the Latin design.
# The Regular face uses the corresponding static Adobe master.
HAN_AXIS = {
    "Thin": 250.01, "ExtraLight": 291.33, "Light": 333.98, "Regular": 400,
    "Medium": 435.68, "SemiBold": 471.36, "Bold": 510.88,
    "ExtraBold": 662.45, "Black": 827.85,
}
STYLES = tuple(HAN_AXIS)
# Hold the text weights steady. Above Regular, interpolate the Latin and
# science glyphs more gradually to match the original Han strokes. The
# mixed Bold pairs the SemiBold Latin drawing with the full Han Bold.
LATIN_AXIS = {
    "Medium": 465, "SemiBold": 530, "Bold": 600, "ExtraBold": 740, "Black": 860,
}
VF_DIGEST = "e4fb7711890d8237bd2dfbbcf14f2fd26c2c5cedb29a44fcc60bef1447690422"
SC = ROOT / "dist/sc"


def bar_width(variable, glyph_name, weight):
    source = variable.getGlyphSet(location={"wght": weight})
    pen = BoundsPen(source)
    source[glyph_name].draw(pen)
    return pen.bounds[3] - pen.bounds[1]


def round_folds(merged, relative_stem):
    # Classify joins at Regular stroke scale so the radius follows the stems.
    normalized = RecordingPen()
    # Skia may reduce individual cubic hook segments to exact quadratics.
    # The corner matcher consumes a uniform cubic contour.
    merged.draw(Qu2CuPen(TransformPen(normalized, Transform().scale(1 / relative_stem)),
                         max_err=.001, all_cubic=True))
    folded = RecordingPen()
    smooth_folds(normalized, folded)
    return folded


# Indices of the horizontal and the returning stroke in Adobe's pinned CFF2.
# At heavy weights the upper dots touch the fold. Shape the two strokes as
# a unit before union with those dots, keeping every stroke at full weight.
FU_FOLDS = {
    "孚": (1, 3), "浮": (0, 3), "俘": (0, 3), "蜉": (0, 3),
    "莩": (2, 4), "孵": (10, 12), "桴": (0, 3), "郛": (0, 3),
    "殍": (5, 8), "稃": (0, 3), "脬": (0, 2), "乳": (1, 4),
}


def join_fold(path, indices, relative_stem):
    strokes, rest = pathops.Path(), pathops.Path()
    for index, contour in enumerate(path.contours):
        (strokes if index in indices else rest).addPath(contour)
    folded = round_folds(pathops.simplify(strokes, clockwise=False), relative_stem)
    folded.replay(TransformPen(rest.getPen(), Transform().scale(relative_stem)))
    return rest


def weighted_glyph(source, terminals, relative_stem, char, style):
    path = pathops.Path()
    strokes = path.getPen()
    # Near-coincident CFF2 coordinates can drop the crossbar in 摹 or reverse
    # the inner contour of 又 in 霞 and 裰. Snap only these unions to 1/64 UPM.
    if (style == "Bold" and char == "摹") or (style == "Thin" and char in "霞裰"):
        strokes = RoundingPen(strokes, roundFunc=lambda v: round(v * 64) / 64)
    draw_weighted_strokes(source, terminals, strokes)
    if style in ("ExtraBold", "Black") and char in FU_FOLDS:
        path = join_fold(path, FU_FOLDS[char], relative_stem)
    merged = pathops.simplify(path, clockwise=False)
    pen = TTGlyphPen(None)
    quad = Cu2QuPen(pen, max_err=.5, reverse_direction=True)
    fit = Transform(.97, 0, 0, .97, source.width * .015, -8.6)
    if char in PUNCTUATION:
        merged.draw(TransformPen(quad, fit))
        return pen.glyph()
    folded = round_folds(merged, relative_stem)
    round_joins(folded, TransformPen(quad, fit.scale(relative_stem)))
    return pen.glyph()


def build_face(style, variable, hooks, chars, output, noto):
    weight = (STYLES.index(style) + 1) * 100
    axis = LATIN_AXIS.get(style, weight)
    with make_face(noto, style, weight, optical_weight=axis) as font:
        location = HAN_AXIS[style]
        bar = variable.getBestCmap()[ord("一")]
        scale = bar_width(variable, bar, location) / bar_width(variable, bar, HAN_AXIS["Regular"])
        source = variable.getGlyphSet(location={"wght": location})
        cmap = variable.getBestCmap()
        glyphs, advances = {}, {}
        for char in chars:
            donor = source[cmap[ord(char)]]
            try:
                glyphs[char] = weighted_glyph(donor, hooks.get(char), scale, char, style)
            except (ValueError, pathops.PathOpsError) as error:
                raise ValueError(f"Cannot construct {style} {char} (U+{ord(char):04X})") from error
            advances[char] = donor.width
        add_han(font, glyphs, advances)
        add_punctuation(font)
        with TTFont(SC / "MolsansSC-Regular.ttf") as regular:
            notices = {i: regular["name"].getDebugName(i) for i in (0, 13, 14)}
        postscript = f"MolsansSC-{style}"
        name_font(font, "Molsans SC", postscript, SC_VERSION, notices, style=style)
        font.save(output / f"{postscript}.ttf")
        font.flavor = "woff2"
        font.save(output / f"{postscript}.woff2")
        print(f"{style:10s}  Source Han wght {location:6.2f}  Noto Sans wght {axis}", flush=True)


def package(output):
    stylesheet = "\n".join(
        f'@font-face {{\n  font-family: "Molsans SC";\n  font-style: normal;\n'
        f'  font-weight: {index * 100};\n  font-display: swap;\n'
        f'  src: url("./MolsansSC-{style}.woff2") format("woff2");\n}}\n'
        for index, style in enumerate(STYLES, start=1)
    )
    css = output / "molsans-sc.css"
    css.write_text(stylesheet, encoding="utf-8")
    with ZipFile(output / "MolsansSC-Family.zip", "w") as archive:
        for ext in ("ttf", "woff2"):
            for style in STYLES:
                name = f"MolsansSC-{style}.{ext}"
                path = (SC if style == "Regular" else output) / name
                item = ZipInfo(f"{ext}/{name}")
                item.external_attr = 0o100644 << 16
                archive.writestr(item, path.read_bytes(), compress_type=ZIP_DEFLATED)
        archive.writestr(ZipInfo(f"woff2/{css.name}"), stylesheet, compress_type=ZIP_DEFLATED)
        archive.writestr(ZipInfo("OFL-Latin.txt"), (SC.parent / "OFL.txt").read_bytes(),
                         compress_type=ZIP_DEFLATED)
        for name in ("OFL.txt", "MIT-Molsans.txt"):
            archive.writestr(ZipInfo(name), (SC / name).read_bytes(), compress_type=ZIP_DEFLATED)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--noto", type=Path, default=DEFAULT_NOTO, help="Noto Sans 2.015 variable TTF")
    parser.add_argument("--variable", type=Path, required=True, help="Adobe SourceHanSansSC-VF.otf (2.005R)")
    parser.add_argument("--source-han", type=Path, default=DEFAULT_DONOR, help="SourceHanSansSC-Regular.otf (2.005R)")
    args = parser.parse_args()
    if sha256(args.variable.read_bytes()).hexdigest() != VF_DIGEST:
        parser.error("expected the official 2.005R SourceHanSansSC-VF.otf")
    with TTFont(ROOT / "dist/Molsans-Regular.ttf") as latin:
        latin_cmap = latin.getBestCmap()
        chars = [c for c in gb2312_han() + PUNCTUATION + HOOK_FORMS + EXTRA_HAN if ord(c) not in latin_cmap]
    with (read_donor(args.source_han) as donor, TTFont(args.variable) as variable,
          prepare_donor(args.noto) as noto, TemporaryDirectory(dir=SC) as tmp):
        output = Path(tmp)
        hooks = hook_map(donor, variable, chars)
        for style in STYLES:
            if style != "Regular":
                build_face(style, variable, hooks, chars, output, noto)
        package(output)
        for file in sorted(output.iterdir()):
            file.replace(SC / file.name)


if __name__ == "__main__":
    main()
