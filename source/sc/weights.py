"""Build the nine static Molsans SC faces against the corresponding Latin weights."""
from argparse import ArgumentParser
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from hashlib import sha256

import pathops
from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from build import ROOT, SC_VERSION, add_han, name_font
from punctuation import add_punctuation
from diagonal_folds import smooth_folds
from soft_corners import round_joins
from source_han import DEFAULT_DONOR, HOOK_FORMS, PUNCTUATION, gb2312_han, read_donor
from weight_hooks import draw_weighted_strokes, hook_map


STYLES = ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black")
VF_DIGEST = "e4fb7711890d8237bd2dfbbcf14f2fd26c2c5cedb29a44fcc60bef1447690422"
SC = ROOT / "dist/sc"


def bar_width(variable, glyph_name, weight):
    source = variable.getGlyphSet(location={"wght": weight})
    pen = BoundsPen(source)
    source[glyph_name].draw(pen)
    return pen.bounds[3] - pen.bounds[1]


def matching_axis(variable, relative_stem):
    # Match the change in 一 to that of Latin I, anchored to the released Regular.
    width = partial(bar_width, variable, variable.getBestCmap()[ord("一")])
    regular = width(400)
    wanted = regular * relative_stem
    axis = variable["fvar"].axes[0]
    lo, hi = axis.minValue, axis.maxValue
    for _ in range(15):
        middle = (lo + hi) / 2
        if width(middle) < wanted:
            lo = middle
        else:
            hi = middle
    weight = round((lo + hi) / 2, 2)
    return weight, width(weight) / regular


def weighted_glyph(source, terminals, relative_stem, char, weight):
    # Restore the Regular stroke scale while classifying joins, then fit back
    # to the 1000-unit em. This also scales each corner radius with the stems.
    path = pathops.Path()
    draw_weighted_strokes(source, terminals, path.getPen(), char, weight)
    merged = pathops.simplify(path, clockwise=False)
    pen = TTGlyphPen(None)
    quad = Cu2QuPen(pen, max_err=.5, reverse_direction=True)
    fit = Transform(.97, 0, 0, .97, source.width * .015, -8.6)
    if char in PUNCTUATION:
        merged.draw(TransformPen(quad, fit))
        return pen.glyph()
    normalized = RecordingPen()
    # Skia may reduce individual cubic hook segments to exact quadratics.
    # The corner matcher consumes a uniform cubic contour.
    merged.draw(Qu2CuPen(TransformPen(normalized, Transform().scale(1 / relative_stem)),
                         max_err=.001, all_cubic=True))
    folded = RecordingPen()
    smooth_folds(normalized, folded)
    round_joins(folded, TransformPen(quad, fit.scale(relative_stem)))
    return pen.glyph()


def build_face(style, variable, regular_stem, hooks, chars, output):
    with TTFont(ROOT / f"dist/Molsans-{style}.ttf", recalcTimestamp=False) as font:
        stem = font["glyf"]["I"]
        location, scale = matching_axis(variable, (stem.xMax - stem.xMin) / regular_stem)
        source = variable.getGlyphSet(location={"wght": location})
        cmap = variable.getBestCmap()
        glyphs, advances = {}, {}
        for char in chars:
            donor = source[cmap[ord(char)]]
            try:
                glyphs[char] = weighted_glyph(donor, hooks.get(char), scale, char, font["OS/2"].usWeightClass)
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
        print(f"{style:10s}  Source Han wght {location:6.2f}", flush=True)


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
        for name in ("OFL.txt", "MIT-Molsans.txt"):
            archive.writestr(ZipInfo(name), (SC / name).read_bytes(), compress_type=ZIP_DEFLATED)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--variable", type=Path, required=True, help="Adobe SourceHanSansSC-VF.otf (2.005R)")
    parser.add_argument("--source-han", type=Path, default=DEFAULT_DONOR, help="SourceHanSansSC-Regular.otf (2.005R)")
    args = parser.parse_args()
    if sha256(args.variable.read_bytes()).hexdigest() != VF_DIGEST:
        parser.error("expected the official 2.005R SourceHanSansSC-VF.otf")
    with TTFont(ROOT / "dist/Molsans-Regular.ttf") as latin:
        latin_cmap = latin.getBestCmap()
        base = latin["glyf"]["I"]
        regular_stem = base.xMax - base.xMin
        chars = [c for c in gb2312_han() + PUNCTUATION + HOOK_FORMS if ord(c) not in latin_cmap]
    with read_donor(args.source_han) as donor, TTFont(args.variable) as variable, TemporaryDirectory(dir=SC) as tmp:
        output = Path(tmp)
        hooks = hook_map(donor, variable, chars)
        for style in STYLES:
            if style != "Regular":
                build_face(style, variable, regular_stem, hooks, chars, output)
        package(output)
        for file in sorted(output.iterdir()):
            file.replace(SC / file.name)


if __name__ == "__main__":
    main()
