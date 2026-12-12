"""Check the nine installable SC fonts, their web counterparts and the download."""
from pathlib import Path
import sys
from zipfile import ZipFile

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source/sc"))
from source_han import gb2312_han
SC = ROOT / "dist/sc"
STYLES = ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black")


def top_fold(glyph, ymin, ymax, min_run):
    pen = RecordingPen()
    glyph.draw(pen)
    rails = []
    for i, (op, points) in enumerate(pen.value):
        if op != "lineTo":
            continue
        previous = pen.value[i - 1][1][-1]
        end = points[-1]
        if previous[1] == end[1] and ymin < end[1] < ymax and end[0] - previous[0] > min_run:
            rails.append((end[1], i))
    y, i = max(rails)
    op, controls = pen.value[i + 1]
    assert op == "qCurveTo" and controls[0][1] == y


with TTFont(SC / "MolsansSC-Regular.ttf") as regular:
    reference_cmap = regular.getBestCmap()
    han_names = [reference_cmap[ord(c)] for c in gb2312_han()]
    regular_advances = {n: regular["hmtx"][n][0] for n in han_names}
assert len(regular_advances) == 6763
areas = {}
with ZipFile(SC / "MolsansSC-Family.zip") as bundle:
    css = bundle.read("woff2/molsans-sc.css").decode()
    assert css == (SC / "molsans-sc.css").read_text()
    assert all(bundle.read(n) == (SC / n).read_bytes() for n in ("OFL.txt", "MIT-Molsans.txt"))
    for i, style in enumerate(STYLES, start=1):
        stem = f"MolsansSC-{style}"
        for ext in ("ttf", "woff2"):
            filename = f"{stem}.{ext}"
            assert bundle.read(f"{ext}/{filename}") == (SC / filename).read_bytes()
        assert f"font-weight: {i * 100};" in css and f"./{stem}.woff2" in css
        with (TTFont(SC / f"{stem}.ttf") as desktop, TTFont(SC / f"{stem}.woff2") as web,
              TTFont(ROOT / f"dist/Molsans-{style}.ttf") as latin):
            for font in (desktop, web):
                assert font.getBestCmap() == reference_cmap
                assert font["name"].getDebugName(16) == "Molsans SC"
                assert font["name"].getDebugName(17) == style and font["name"].getDebugName(6) == stem
                assert font["OS/2"].usWeightClass == i * 100 and font["head"].fontRevision == 1.0
                assert all(font["hmtx"][n][0] == width for n, width in regular_advances.items())
            assert desktop["hmtx"].metrics == web["hmtx"].metrics
            dg, wg, lg = desktop["glyf"], web["glyf"], latin["glyf"]
            for name in desktop.getGlyphOrder():
                assert dg[name].getCoordinates(dg) == wg[name].getCoordinates(wg), (style, name)
            for name in latin.getGlyphOrder():
                assert dg[name].getCoordinates(dg) == lg[name].getCoordinates(lg), (style, name)
            outlines = desktop.getGlyphSet()
            top_fold(outlines[reference_cmap[ord("子")]], 660, 820, 450)
            top_fold(outlines[reference_cmap[ord("水")]], 460, 650, 180)
            for char in "一子水学分生永国器繁鬓":
                pen = AreaPen(outlines)
                outlines[reference_cmap[ord(char)]].draw(pen)
                ink = abs(pen.value)
                assert ink > areas.get(char, 0), (style, char)
                areas[char] = ink
