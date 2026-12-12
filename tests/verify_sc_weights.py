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
LATIN_STEMS = (26, 39, 58, 90, 102, 115, 130, 161, 185)


def verify_punctuation(font):
    cmap, glyf = font.getBestCmap(), font["glyf"]
    def lookup(tag, feature, offset=-1):
        table = font[tag].table
        record = next(r for r in table.FeatureList.FeatureRecord if r.FeatureTag == feature)
        return table.LookupList.Lookup[record.Feature.LookupListIndex[offset]].SubTable[0]

    ligs = lookup("GSUB", "ccmp").ligatures
    for char, name in [("—", "emdash.double"), ("…", "ellipsis.double")]:
        base = cmap[ord(char)]
        lig, = ligs[base]
        assert lig.Component == [base] and lig.LigGlyph == name
        assert font["hmtx"][name][0] == 2000
        assert abs(glyf[name].yMin + glyf[name].yMax - 720) <= 1
    assert glyf["emdash.double"].numberOfContours == 1
    assert glyf["emdash.double"].xMax - glyf["emdash.double"].xMin == 1950
    dots = glyf["ellipsis.double"].components
    assert len(dots) == 6 and len({dot.y for dot in dots}) == 1
    assert all(b.x-a.x in (333, 334) for a,b in zip(dots, dots[1:]))

    quotes = lookup("GPOS", "kern", -2)
    def quote_spacing(chars):
        a,b = (cmap[ord(c)] for c in chars)
        if a not in quotes.Coverage.glyphs:
            return 0
        row = quotes.Class1Record[quotes.ClassDef1.classDefs.get(a, 0)]
        return row.Class2Record[quotes.ClassDef2.classDefs.get(b, 0)].Value1.XAdvance
    for chars in ("与“", "”他", "子‘", "’后", "鎓“"):
        assert 140 <= quote_spacing(chars) <= 210, chars
    for chars in ("’s", "s’", "“中", "文”", "A“", "”A"):
        assert quote_spacing(chars) == 0, chars

    sub = lookup("GPOS", "kern")
    pairs = {(first, p.SecondGlyph): p.Value1.XAdvance
             for first, ps in zip(sub.Coverage.glyphs, sub.PairSet) for p in ps.PairValueRecord}
    for chars in ("），", "》《", "。（", "）。", "）（"):
        key = tuple(cmap[ord(c)] for c in chars)
        assert -680 <= pairs[key] <= -300
    for chars in ("。”", "？”", "！’", "，’"):
        key = tuple(cmap[ord(c)] for c in chars)
        assert -450 <= pairs[key] <= -140, chars
    for (a,b), shift in pairs.items():
        assert font["hmtx"][a][0] + shift + glyf[b].xMin - glyf[a].xMax >= 180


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
    assert set(map(ord, "鎓εζηπτχɪᴇ")) <= set(reference_cmap)
    han_names = [reference_cmap[ord(c)] for c in gb2312_han()]
    regular_advances = {n: regular["hmtx"][n][0] for n in han_names}
assert len(regular_advances) == 6763
areas = {}
with ZipFile(SC / "MolsansSC-Family.zip") as bundle:
    assert bundle.read("OFL-Latin.txt") == (SC.parent / "OFL.txt").read_bytes()
    css = bundle.read("woff2/molsans-sc.css").decode()
    assert css == (SC / "molsans-sc.css").read_text()
    assert all(bundle.read(n) == (SC / n).read_bytes() for n in ("OFL.txt", "MIT-Molsans.txt"))
    for i, style in enumerate(STYLES, start=1):
        stem = f"MolsansSC-{style}"
        for ext in ("ttf", "woff2"):
            filename = f"{stem}.{ext}"
            assert bundle.read(f"{ext}/{filename}") == (SC / filename).read_bytes()
        assert f"font-weight: {i * 100};" in css and f"./{stem}.woff2" in css
        # Mixed Bold uses the standalone SemiBold outlines. Medium, SemiBold,
        # ExtraBold and Black use intermediate instances of the Latin source.
        reference = "SemiBold" if style == "Bold" else style
        with (TTFont(SC / f"{stem}.ttf") as desktop, TTFont(SC / f"{stem}.woff2") as web,
              TTFont(ROOT / f"dist/Molsans-{reference}.ttf") as latin):
            for font in (desktop, web):
                assert font.getBestCmap() == reference_cmap
                assert font["name"].getDebugName(16) == "Molsans SC"
                assert font["name"].getDebugName(17) == style and font["name"].getDebugName(6) == stem
                assert font["OS/2"].usWeightClass == i * 100
                assert abs(font["head"].fontRevision - 1.200) < 1/65536
                assert font["name"].getDebugName(5) == "Version 1.200; base Version 2.100"
                assert bool(font["OS/2"].fsSelection & 32) == bool(font["head"].macStyle & 1) == (i == 7)
                assert all(font["hmtx"][n][0] == width for n, width in regular_advances.items())
                assert "The Noto Project Authors" in font["name"].getDebugName(0)
                assert "Adobe" in font["name"].getDebugName(0)
                verify_punctuation(font)
            assert desktop["hmtx"].metrics == web["hmtx"].metrics
            for table in ("GSUB", "GDEF", "GPOS"):
                assert desktop.getTableData(table) == web.getTableData(table), (style, table)
            dg, wg, lg = desktop["glyf"], web["glyf"], latin["glyf"]
            for name in desktop.getGlyphOrder():
                assert dg[name].getCoordinates(dg) == wg[name].getCoordinates(wg), (style, name)
            assert all(reference_cmap[cp] == name for cp, name in latin.getBestCmap().items())
            assert dg["I"].xMax - dg["I"].xMin == LATIN_STEMS[i-1], style
            if i <= 4 or i == 7:
                for name in latin.getGlyphOrder():
                    assert desktop["hmtx"][name] == latin["hmtx"][name], (style, name)
                    assert dg[name].getCoordinates(dg) == lg[name].getCoordinates(lg), (style, name)
            else:
                assert dg["I"].xMax - dg["I"].xMin < lg["I"].xMax - lg["I"].xMin
            outlines = desktop.getGlyphSet()
            top_fold(outlines[reference_cmap[ord("子")]], 660, 820, 450)
            top_fold(outlines[reference_cmap[ord("水")]], 460, 650, 180)
            for char in "一子水学分生永国器繁鬓鎓":
                pen = AreaPen(outlines)
                outlines[reference_cmap[ord(char)]].draw(pen)
                ink = abs(pen.value)
                assert ink > areas.get(char, 0), (style, char)
                areas[char] = ink
