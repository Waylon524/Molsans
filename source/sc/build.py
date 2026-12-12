"""Build Molsans SC Regular, its rounded companion, or the early corner studies."""
import argparse
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

from glyphs import make_glyphs
from punctuation import add_punctuation
from hook_detection import find_hooks
from hook_style import lift_hooks
from source_han import DEFAULT_DONOR, HOOK_FORMS, adapted_glyphs, read_donor


ROOT = Path(__file__).resolve().parents[2]
SC_VERSION = "1.003"


def add_han(font, glyphs, advances=None):
    if font["head"].unitsPerEm != 1000:
        raise ValueError("The SC drawings require a 1000-unit em.")

    glyf = font["glyf"]
    order = list(font.getGlyphOrder())
    mappings = [t.cmap for t in font["cmap"].tables if t.isUnicode() and t.format in (4, 12)]
    for char, glyph in glyphs.items():
        codepoint = ord(char)
        name = f"uni{codepoint:04X}"
        if name in glyf or any(codepoint in cmap for cmap in mappings):
            raise ValueError(f"The base font already contains {char}.")
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        font["hmtx"][name] = (advances[char] if advances else 1000, getattr(glyph, "xMin", 0))
        order.append(name)
        for cmap in mappings:
            cmap[codepoint] = name
    font.setGlyphOrder(order)
    font["OS/2"].recalcUnicodeRanges(font)


def name_font(font, family, postscript, version, notices=None, *, style="Regular"):
    full_name = f"{family} {style}"
    base_version = font["name"].getDebugName(5)
    values = {
        1: family if style in ("Regular", "Bold") else full_name,
        2: "Bold" if style == "Bold" else "Regular", 3: f"{postscript}:{version}", 4: full_name,
        5: f"Version {version}; base {base_version}",
        6: postscript, 16: family, 17: style,
    }
    if notices:
        values.update(notices)
    for record in font["name"].names:
        if record.nameID in values:
            record.string = values[record.nameID].encode(record.getEncoding())
    font["head"].fontRevision = float(version)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    style = parser.add_mutually_exclusive_group()
    style.add_argument("--corners", action="store_true", help="build the two three-character TTF studies")
    style.add_argument("--source-han", type=Path, default=DEFAULT_DONOR,
                        help="path to SourceHanSansSC-Regular.otf from Adobe release 2.005R")
    style.add_argument("--rounded", type=Path, metavar="TTF",
                       help="build Molsans SC Rounded from ResourceHanRoundedCN-Regular.ttf v0.990")
    args = parser.parse_args()
    base = (ROOT / "dist/Molsans-Regular.ttf").read_bytes()
    output = ROOT / "dist/sc"
    output.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        folder = Path(tmp)
        if args.corners:
            for variant in ("square", "soft"):
                with TTFont(BytesIO(base), recalcTimestamp=False) as font:
                    add_han(font, make_glyphs(variant))
                    label = variant.title()
                    postscript = f"MolsansSC-{label}-Regular"
                    name_font(font, f"Molsans SC {label}", postscript, "0.100")
                    font.save(folder / f"{postscript}.ttf")
        else:
            rounded = args.rounded is not None
            family = "Molsans SC Rounded" if rounded else "Molsans SC"
            postscript = "MolsansSC-Rounded-Regular" if rounded else "MolsansSC-Regular"
            donor_path = args.rounded if rounded else args.source_han
            license_file = "OFL-Rounded.txt" if rounded else "OFL.txt"
            with TTFont(BytesIO(base), recalcTimestamp=False) as font, read_donor(donor_path, rounded=rounded) as donor:
                folds = {}
                glyphs, advances = adapted_glyphs(donor, font.getBestCmap(), rounded=rounded, fold_counts=folds)
                if not rounded:
                    print(f"Smoothed {sum(folds.values())} outer folds in {len(folds)} characters.")
                    hooks_by_char = {}
                    for char, glyph in glyphs.items():
                        if not 0x4E00 <= ord(char) <= 0x9FFF and char not in HOOK_FORMS:
                            continue
                        hooks = find_hooks(glyph)
                        if hooks:
                            hooks_by_char[char] = hooks
                    references, _ = adapted_glyphs(donor, {}, characters=folds.keys() & hooks_by_char.keys(),
                                                   smooth_outer_folds=False)
                    for char, hooks in hooks_by_char.items():
                        glyphs[char] = lift_hooks(glyphs[char], hooks, spacing_reference=references.get(char))
                    print(f"Lifted {sum(map(len, hooks_by_char.values()))} vertical hooks "
                          f"across {len(hooks_by_char)} codepoints.")
                add_han(font, glyphs, advances)
                if not rounded:
                    add_punctuation(font)
                ofl = (output / license_file).read_text(encoding="utf-8")
                mit = (output / "MIT-Molsans.txt").read_text(encoding="utf-8")
                notices = {
                    0: font["name"].getDebugName(0) + ". " + donor["name"].getDebugName(0),
                    13: ofl + "\nOriginal Molsans components:\n\n" + mit,
                    14: "https://openfontlicense.org/open-font-license-official-text/",
                }
                name_font(font, family, postscript, "0.400" if rounded else SC_VERSION, notices)
                font.save(folder / f"{postscript}.ttf")
                font.flavor = "woff2"
                font.save(folder / f"{postscript}.woff2")
        for path in sorted(folder.iterdir()):
            path.replace(output / path.name)
            print(output / path.name)


if __name__ == "__main__":
    main()
