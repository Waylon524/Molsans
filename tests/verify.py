from pathlib import Path
from itertools import groupby
import string
from zipfile import ZipFile

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.O_S_2f_2 import intersectUnicodeRanges

dist = Path(__file__).resolve().parents[1] / 'dist'
sample = 'Molsans Molstage Molish'
superscripts = '⁰¹²³⁴⁵⁶⁷⁸⁹'
subscripts = '₀₁₂₃₄₅₆₇₈₉'
styles = ['Thin', 'ExtraLight', 'Light', 'Regular', 'Medium', 'SemiBold', 'Bold', 'ExtraBold', 'Black']
original_stems = {'Regular': 86, 'Medium': 94, 'Bold': 110}
spaces = ' \u00a0\u2009\u202f'
combining_marks = '\u030a\u0308\u0304'

def pair_values(font):
    return {
        (first, v.SecondGlyph): v.Value1.XAdvance
        for lookup in font['GPOS'].table.LookupList.Lookup if lookup.LookupType == 2
        for sub in lookup.SubTable
        for first, ps in zip(sub.Coverage.glyphs, sub.PairSet)
        for v in ps.PairValueRecord
    }

def ink(font, char):
    gs = font.getGlyphSet()
    pen = AreaPen(gs)
    gs[font.getBestCmap()[ord(char)]].draw(pen)
    return abs(pen.value)

def filled(glyphs, name, x, y):
    pen = PointInsidePen(glyphs, (x, y))
    glyphs[name].draw(pen)
    return pen.getResult()

class ContourAreas(AreaPen):
    """Signed area of each contour in a normalized TrueType outline."""
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.areas = []

    def _closePath(self):
        super()._closePath()
        self.areas.append(self.value)
        self.value = 0

def topology(glyphs, name):
    pen = ContourAreas(glyphs)
    glyphs[name].draw(pen)
    # Rounding coincident points can leave sub-unit contours on diagonal joins.
    return sum(a < -2 for a in pen.areas), sum(a > 2 for a in pen.areas)

def substitutions(font, feature):
    layout = font['GSUB'].table
    return {original: alternate for i in feature.LookupListIndex
            for sub in layout.LookupList.Lookup[i].SubTable
            for original, alternate in sub.mapping.items()}

def attachment(font, base, mark):
    layout = font['GPOS'].table
    feature = next(r.Feature for r in layout.FeatureList.FeatureRecord if r.FeatureTag == 'mark')
    for i in feature.LookupListIndex:
        lookup = layout.LookupList.Lookup[i]
        if lookup.LookupType != 4:
            continue
        for sub in lookup.SubTable:
            if base in sub.BaseCoverage.glyphs and mark in sub.MarkCoverage.glyphs:
                mark_record = sub.MarkArray.MarkRecord[sub.MarkCoverage.glyphs.index(mark)]
                base_record = sub.BaseArray.BaseRecord[sub.BaseCoverage.glyphs.index(base)]
                anchor = base_record.BaseAnchor[mark_record.Class]
                if anchor is not None:
                    return (anchor.XCoordinate - mark_record.MarkAnchor.XCoordinate,
                            anchor.YCoordinate - mark_record.MarkAnchor.YCoordinate)
    raise AssertionError(f'Missing mark attachment for {base} and {mark}')

faces = {}
for index, style in enumerate(styles, start=1):
    weight = index * 100
    ttf, woff = (TTFont(dist / f'Molsans-{style}.{ext}') for ext in ('ttf', 'woff2'))
    faces[style] = ttf
    assert woff.flavor == 'woff2'
    cmap = ttf.getBestCmap()
    assert cmap == woff.getBestCmap() == faces['Thin'].getBestCmap()
    assert len(cmap) == 163
    assert all(ord(c) in cmap for c in string.ascii_letters + string.digits + string.punctuation)
    assert all(ord(c) in cmap for c in '‘’“”«»–—…•·−±×÷°′″')
    assert all(ord(c) in cmap for c in 'µμαβΔ⁺⁻→⇌≤≥' + superscripts + subscripts)
    assert all(ord(c) in cmap for c in 'γδκλσ≈≠←↔ÅåöÅ' + combining_marks + spaces)
    assert cmap[ord('µ')] == cmap[ord('μ')]
    assert cmap[ord('Å')] == cmap[ord('Å')]
    assert len({ttf['hmtx'][cmap[ord(c)]][0] for c in string.digits}) == 1
    for font in (ttf, woff):
        pairs = pair_values(font)
        for pair, value in {'DI':18, 'OR':24, 'ge':24, 'fo':-70, 'il':18, 're':-34,
                            'ut':24, 'dt':20, 'rt':27, 'tt':24, 'lo':-28, 'le':-22,
                            'la':-20, 'Va':-36, 'Vo':-36, 'We':-26, 'Fa':-24, 'Fe':-24,
                            'T,':-48, 'V,':-46, 'W,':-34, 'Tu':-30, 'Tw':-35,
                            '5′':-55, '5″':-55}.items():
            key = tuple(cmap[ord(c)] for c in pair)
            assert pairs.get(key) == value, (style, pair, pairs.get(key))
        assert pairs['M.low', 'o'] == -12
        assert pairs['M.science', 'o'] == pairs['M', 'o']
        assert pairs['M.science', 't'] == pairs['M.low', 't']
        assert pairs['m', 'M.science'] == pairs['m', 'M']
        for plain, accented in [('Va', 'Vå'), ('Wo', 'Wö'), ('AV', 'ÅV')]:
            assert pairs[tuple(cmap[ord(c)] for c in plain)] == pairs[tuple(cmap[ord(c)] for c in accented)]
        names = font['name']
        assert names.getDebugName(16) == 'Molsans'
        assert names.getDebugName(17) == style
        linked_family = 'Molsans' if style in ('Regular', 'Bold') else f'Molsans {style}'
        assert names.getDebugName(1) == linked_family
        assert names.getDebugName(2) == ('Bold' if style == 'Bold' else 'Regular')
        assert names.getDebugName(4) == f'Molsans {style}'
        assert names.getDebugName(6) == f'Molsans-{style}'
        assert names.getDebugName(5) == 'Version 1.600'
        assert abs(font['head'].fontRevision - 1.6) < 1 / 65536
        assert font['name'].getDebugName(13) == 'Licensed under the MIT License.'
        assert font['OS/2'].usWeightClass == weight
        assert font['OS/2'].fsSelection & 0x61 == (0x20 if style == 'Bold' else 0x40)
        assert font['head'].macStyle & 3 == (1 if style == 'Bold' else 0)
        assert font['OS/2'].fsType == 0
        assert font['hmtx']['M'] == font['hmtx']['M.low']
        assert font['glyf']['M'].yMax - font['glyf']['M.low'].yMax == 24
        layout = font['GSUB'].table
        features = {r.FeatureTag: r.Feature for r in layout.FeatureList.FeatureRecord}
        assert 'calt' in features
        alternate = features['ss01']
        assert font['name'].getDebugName(alternate.FeatureParams.UINameID) == 'Scientific M'
        assert substitutions(font, alternate) == {'M': 'M.science', 'M.low': 'M.science'}
        for tag, src, dst in [('sups', '0123456789+-−', superscripts + '⁺⁻⁻'),
                              ('subs', '0123456789', subscripts)]:
            mapping = substitutions(font, features[tag])
            for original, replacement in zip(src, dst):
                assert mapping.get(cmap[ord(original)]) == cmap[ord(replacement)], (style, tag, original)
        glyf = font['glyf']
        metrics = font['hmtx']
        for codepoint, name in cmap.items():
            assert (glyf[name].numberOfContours == 0) == (chr(codepoint) in spaces), (style, name)
        space, nbsp, thin_space, narrow_nbsp = [metrics[cmap[ord(c)]][0] for c in spaces]
        assert space == nbsp > thin_space == narrow_nbsp
        assert 160 <= thin_space <= 180
        classes = font['GDEF'].table.GlyphClassDef.classDefs
        for mark in combining_marks:
            assert metrics[cmap[ord(mark)]][0] == 0
            assert classes[cmap[ord(mark)]] == 3
        for group in ('←→↔⇌', '≈≠='):
            assert len({metrics[cmap[ord(c)]][0] for c in group}) == 1, (style, group)
        # Reconstruct the GPOS placement for decomposed text, including x + macron
        # which has no precomposed Unicode character.
        for base, mark, composed in [('A', '\u030a', 'Å'), ('a', '\u030a', 'å'),
                                     ('o', '\u0308', 'ö'), ('x', '\u0304', None)]:
            base_name, mark_name = cmap[ord(base)], cmap[ord(mark)]
            body, accent = glyf[base_name], glyf[mark_name]
            dx, dy = attachment(font, base_name, mark_name)
            center = dx + (accent.xMin + accent.xMax) / 2
            assert abs(center - (body.xMin + body.xMax) / 2) < (body.xMax - body.xMin) / 5
            assert body.yMax <= dy + accent.yMin < dy + accent.yMax <= font['OS/2'].usWinAscent
            if composed:
                composite = cmap[ord(composed)]
                assert metrics[composite][0] == metrics[base_name][0]
                assert abs(glyf[composite].yMax - (dy + accent.yMax)) <= 1
        assert font['head'].yMin >= -font['OS/2'].usWinDescent
        assert font['head'].yMax <= font['OS/2'].usWinAscent
        assert (font['hhea'].ascent, font['hhea'].descent, font['hhea'].lineGap) == (900, -235, 0)
        os2 = font['OS/2']
        assert os2.getUnicodeRanges() == intersectUnicodeRanges(cmap.keys())
        assert (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap) == (900, -235, 0)
        for row in (superscripts, subscripts):
            assert len({font['hmtx'][cmap[ord(c)]][0] for c in row}) == 1
        for above, below in zip(superscripts, subscripts):
            sup, sub = glyf[cmap[ord(above)]], glyf[cmap[ord(below)]]
            assert sup.yMin > sub.yMax > 0 > sub.yMin
        # At mid-height the bowls of O and Q have the same stem as the original I.
        stem = glyf['I'].xMax - glyf['I'].xMin
        if style in original_stems:
            assert stem == original_stems[style]
        glyphs = font.getGlyphSet()
        # Keep the lowercase counters open through the full range of weights.
        for letter, y in [('a', 260), ('e', 365)]:
            middle = (glyf[letter].xMin + glyf[letter].xMax) / 2
            assert not filled(glyphs, letter, middle, y), (style, letter)
        # The small zero keeps a floating slash with white space at both ends.
        for char in '⁰₀':
            name = cmap[ord(char)]
            zero = glyf[name]
            cx = (zero.xMin + zero.xMax) / 2
            cy = (zero.yMin + zero.yMax) / 2
            # Follow the slash through the ring, two white gaps and the floating stroke.
            scan = (filled(glyphs, name, cx + dy * 97 / 133, cy + dy)
                    for dy in range(-240, 241, 3))
            assert [value for value, run in groupby(scan)] == [
                False, True, False, True, False, True, False
            ], (style, char)
            if style in original_stems:
                for dx, dy, expected in [(0, 0, True), (-40, -55, False), (40, 55, False)]:
                    assert filled(glyphs, name, cx + dx, cy + dy) == expected, (style, char, dx, dy)
        for letter in 'OQ':
            inner_edge = glyf[letter].xMin + stem
            for offset, expected in [(-2, True), (2, False)]:
                assert filled(glyphs, letter, inner_edge + offset, 360) == expected, (style, letter)
    assert ttf['hmtx'].metrics == woff['hmtx'].metrics
    assert pair_values(ttf) == pair_values(woff)
    desktop, web = ttf['glyf'], woff['glyf']
    for name in ttf.getGlyphOrder():
        assert desktop[name].getCoordinates(desktop) == web[name].getCoordinates(web), (style, name)
    glyphs = ttf.getGlyphSet()
    if index in (1, len(styles)):
        for letters, expected in [('γλκ←↔≠', (1, 0)), ('δσ', (1, 1)), ('≈', (2, 0))]:
            for char in letters:
                assert topology(glyphs, cmap[ord(char)]) == expected, (style, char)
    if style == 'Thin':
        # Each prime should have about 24 units of ink across its slanted stroke.
        for char, count in [('′', 1), ('″', 2)]:
            name = cmap[ord(char)]
            span = (filled(glyphs, name, x + 0.5, 600)
                    for x in range(desktop[name].xMin - 1, desktop[name].xMax + 2))
            widths = [sum(run) for inked, run in groupby(span) if inked]
            assert len(widths) == count and all(21 <= w <= 29 for w in widths), (style, char, widths)
    if weight > 700:
        ellipsis = desktop[cmap[ord('…')]]
        start, boxes = 0, []
        for end in ellipsis.endPtsOfContours:
            xs = [x for x, _ in ellipsis.coordinates[start:end + 1]]
            boxes.append((min(xs), max(xs)))
            start = end + 1
        boxes.sort()
        gaps = [right[0] - left[1] for left, right in zip(boxes, boxes[1:])]
        assert len(gaps) == 2 and gaps[0] == gaps[1], (style, gaps)
        assert 50 <= gaps[0] <= 65, (style, gaps)
        if style == 'Black':
            assert gaps[0] == 56
    if weight < 400:
        # Thin diagonal joins stay connected, bowls retain their counters and
        # the slash remains a separate ink shape in all three sizes of zero.
        for letters, expected in [('Vvwμ', (1, 0)), ('Δ°αβ', (1, 1)), ('0⁰₀', (2, 1))]:
            for char in letters:
                assert topology(glyphs, cmap[ord(char)]) == expected, (style, char)
        assert topology(glyphs, 'M.science') == (1, 0), (style, 'M.science')
        degree_name = cmap[ord('°')]
        degree = desktop[degree_name]
        middle = (degree.yMin + degree.yMax) / 2
        for edge in (degree.xMin + 7, degree.xMax - 7):
            assert filled(glyphs, degree_name, edge, middle), (style, '°')
    if weight > 700:
        for char in '"“”«»±≤≥':
            assert topology(glyphs, cmap[ord(char)]) == (2, 0), (style, char)
        for char in '@β':
            assert topology(glyphs, cmap[ord(char)]) == (1, 1), (style, char)
        for char in '±≤≥':
            # The lower bar needs actual white space beneath the upper sign.
            glyph = desktop[cmap[ord(char)]]
            ends = glyph.endPtsOfContours
            ranges = []
            for start, end in zip([-1] + list(ends), ends):
                ys = [y for x, y in glyph.coordinates[start + 1:end + 1]]
                ranges.append((min(ys), max(ys)))
            bottom, top = sorted(ranges)
            assert top[0] - bottom[1] >= 16, (style, char)
ink_areas = [sum(ink(f, ch) for ch in sample) for f in faces.values()]
assert all(light < heavy for light, heavy in zip(ink_areas, ink_areas[1:])), ink_areas
stems = [f['glyf']['I'].xMax - f['glyf']['I'].xMin for f in faces.values()]
assert all(light < heavy for light, heavy in zip(stems, stems[1:])), stems
assert len({f['OS/2'].usWinDescent for f in faces.values()}) == 1
assert all(v[0] == faces['Medium']['hmtx'][g][0] for g, v in faces['Regular']['hmtx'].metrics.items())
package = {f'{ext}/Molsans-{style}.{ext}': dist / f'Molsans-{style}.{ext}'
           for style in styles for ext in ('ttf', 'woff2')}
package['LICENSE'] = dist.parent / 'LICENSE'
with ZipFile(dist / 'Molsans-Family.zip') as archive:
    assert sorted(archive.namelist()) == sorted(package)
    for member, path in package.items():
        assert archive.read(member) == path.read_bytes(), member
print('Molsans v1.6 verified: nine weights in TTF and WOFF2, scientific symbols and spacing, diacritics, OpenType features and family archive.')
