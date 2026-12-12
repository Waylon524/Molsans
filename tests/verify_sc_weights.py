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


def verify_punctuation(font):
    cmap, glyf = font.getBestCmap(), font["glyf"]
    def last_lookup(tag, feature):
        table = font[tag].table
        record = next(r for r in table.FeatureList.FeatureRecord if r.FeatureTag == feature)
        return table.LookupList.Lookup[record.Feature.LookupListIndex[-1]].SubTable[0]

    ligs = last_lookup("GSUB", "ccmp").ligatures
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

    sub = last_lookup("GPOS", "kern")
    pairs = {(first, p.SecondGlyph): p.Value1.XAdvance
             for first, ps in zip(sub.Coverage.glyphs, sub.PairSet) for p in ps.PairValueRecord}
    for chars in ("），", "》《", "。（", "）。", "）（"):
        key = tuple(cmap[ord(c)] for c in chars)
        assert -680 <= pairs[key] <= -300
    for (a,b), shift in pairs.items():
        assert font["hmtx"][a][0] + shift + glyf[b].xMin - glyf[a].xMax >= 180


def verify_counters(font):
    def boxes(char):
        g = font["glyf"][font.getBestCmap()[ord(char)]]
        start = 0
        for end in g.endPtsOfContours:
            pts = list(g.coordinates[start:end+1])
            start = end + 1
            # Ignore the counter surrounding each dot in 母.
            if sum(x*v - y*u for (x,y),(u,v) in zip(pts, pts[1:] + pts[:1])) < 0:
                xs, ys = zip(*pts)
                yield min(xs), min(ys), max(xs), max(ys)

    # Both dots must be free contours, not cutouts in a fused horizontal.
    for char, left, right, ceiling in [("图", 260, 740, 325), ("酶", 560, 830, 500)]:
        dots = [(y, top) for x,y,r,top in boxes(char) if x > left and r < right
                and y > 45 and top < ceiling and r-x > 100]
        assert len(dots) == 2, (char, dots)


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
                assert font["OS/2"].usWeightClass == i * 100
                assert abs(font["head"].fontRevision - 1.003) < 1/65536
                assert all(font["hmtx"][n][0] == width for n, width in regular_advances.items())
                verify_punctuation(font)
                if i >= 6:
                    verify_counters(font)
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
