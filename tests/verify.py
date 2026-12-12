from pathlib import Path
from itertools import groupby
import string
import unicodedata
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
combining_marks = '\u0300\u0301\u0302\u0303\u0304\u0308\u030a\u0327'
# Main non-ASCII letters used by each supported Western European language.
language_letters = {
    'es': 'áéíñóúü',
    'fr': 'àâæçéèêëîïôœùûüÿ',
    'pt': 'áàâãçéêíóòôõú',
    'it': 'àéèìòù',
    'ca': 'àçèéíïòóúü',
    'de': 'äöüß',
}
western_letters = set('ĀāÅåöẞ')
for letters in language_letters.values():
    western_letters.update(letters + letters.upper())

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

def check_contextual_m(font, feature, cmap):
    # The calt rule should recognize the same lowercase letter before and
    # after composition, including letters with independent drawings.
    layout = font['GSUB'].table
    following = set()
    for i in feature.LookupListIndex:
        lookup = layout.LookupList.Lookup[i]
        for sub in lookup.SubTable:
            if (lookup.LookupType != 6 or sub.Format != 3 or sub.BacktrackCoverage or
                    len(sub.InputCoverage) != 1 or 'M' not in sub.InputCoverage[0].glyphs or
                    len(sub.LookAheadCoverage) != 1):
                continue
            for record in sub.SubstLookupRecord:
                action = layout.LookupList.Lookup[record.LookupListIndex]
                if any(getattr(s, 'mapping', {}).get('M') == 'M.low' for s in action.SubTable):
                    following.update(sub.LookAheadCoverage[0].glyphs)
    for char in string.ascii_lowercase + ''.join(c for c in western_letters if c.islower()) + 'ŀ':
        assert cmap[ord(char)] in following, char
    assert not {cmap[ord(c)] for c in string.ascii_uppercase} & following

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

def check_accented_letters(font, cmap):
    glyf, metrics = font['glyf'], font['hmtx']
    for char in western_letters:
        decomposed = unicodedata.normalize('NFD', char)
        if len(decomposed) != 2:
            continue
        letter, mark = decomposed
        base_name = 'i.dotless' if letter == 'i' else cmap[ord(letter)]
        mark_name, composed = cmap[ord(mark)], cmap[ord(char)]
        # A normalized string and a precomposed character use exactly the
        # same contours, advance, and mark placement, including dotless i.
        dx, dy = attachment(font, base_name, mark_name)
        body, accent = glyf[base_name], glyf[mark_name]
        components = [c.getComponentInfo() for c in glyf[composed].components]
        assert components == [(base_name, (1, 0, 0, 1, 0, 0)),
                              (mark_name, (1, 0, 0, 1, dx, dy))], (char, components)
        assert metrics[composed][0] == metrics[cmap[ord(letter)]][0]
        if mark == '\u0327':
            assert dy + accent.yMin < body.yMin <= dy + accent.yMax, char
        else:
            assert body.yMax <= dy + accent.yMin < dy + accent.yMax, char

def check_upper_marks(font, cmap):
    glyf = font['glyf']
    stem = glyf['I'].xMax - glyf['I'].xMin
    macron, dots = (glyf[cmap[cp]] for cp in (0x0304, 0x0308))
    # At 1000 UPM, 62.5 units make one pixel at 16 px. Retain enough ink
    # for the lighter faces while keeping white space between the two dots.
    assert macron.yMax - macron.yMin >= max(48, .60 * stem)
    assert dots.yMax - dots.yMin >= max(70, .75 * stem)
    first_end, last_end = dots.endPtsOfContours
    left = dots.coordinates[:first_end + 1]
    right = dots.coordinates[first_end + 1:last_end + 1]
    assert min(x for x, _ in right) - max(x for x, _ in left) >= 60
    assert ink(font, '\u0301') == ink(font, '\u0300') >= 6200
    # Leave visible space above a flat cap, where the horizontal stroke and
    # the acute can otherwise blend into the same row of pixels.
    acute = cmap[0x0301]
    _, dy = attachment(font, 'E', acute)
    assert dy + glyf[acute].yMin - glyf['E'].yMax >= 42
    # The macron sits a little higher on lowercase a. The other accents
    # retain their shared top anchor, including the macron on capitals.
    for base in ('a', 'A', 'x'):
        ax, ay = attachment(font, base, cmap[0x0301])
        mx, my = attachment(font, base, cmap[0x0304])
        assert mx == ax and my - ay == (24 if base == 'a' else 0)
    # f reaches above cap height. Even a ring attached to f must fit.
    ring = cmap[0x030a]
    _, dy = attachment(font, 'f', ring)
    assert dy + glyf[ring].yMax <= font['OS/2'].usWinAscent

def catalan_dot_spacing(font, cmap):
    glyf, metrics = font['glyf'], font['hmtx']
    # The contextual ligature for each case consumes the first letter and
    # middle dot, with the following letter as lookahead. In scientific
    # units the ordinary middle dot is still selected.
    layout = font['GSUB'].table
    ccmp = next(r.Feature for r in layout.FeatureList.FeatureRecord if r.FeatureTag == 'ccmp')
    contexts = {first: rule_set.ChainSubRule for i in ccmp.LookupListIndex
                for sub in layout.LookupList.Lookup[i].SubTable if hasattr(sub, 'ChainSubRuleSet')
                for first, rule_set in zip(sub.Coverage.glyphs, sub.ChainSubRuleSet)}
    period = cmap[ord('·')]
    for base, dotted in [('l', 'ŀ'), ('L', 'Ŀ')]:
        name = cmap[ord(dotted)]
        body_name = cmap[ord(base)]
        context = next(rule for rule in contexts[body_name]
                       if not rule.Backtrack and rule.Input == [period] and rule.LookAhead == [body_name])
        action, = context.SubstLookupRecord
        assert action.SequenceIndex == 0
        ligatures = layout.LookupList.Lookup[action.LookupListIndex]
        assert any(lig.LigGlyph == name and tuple(lig.Component) == (period,)
                   for sub in ligatures.SubTable for lig in sub.ligatures[body_name])
        components = [c.getComponentInfo() for c in glyf[name].components]
        assert len(components) == 2
        assert components[0] == (body_name, (1, 0, 0, 1, 0, 0))
        dot_name, transform = components[1]
        scale, xy, yx, other_scale, dx, dy = transform
        assert 0 < scale == other_scale <= 1 and xy == yx == 0
        dot, body = glyf[dot_name], glyf[body_name]
        cx = dx + scale * (dot.xMin + dot.xMax) / 2
        cy = dy + scale * (dot.yMin + dot.yMax) / 2
        # At the dot's midline the single vertical stem has equal clearance
        # to the dot on the left and its adjacent counterpart on the right.
        outline = font.getGlyphSet()
        stem = [x for x in range(body.xMin, body.xMax + 1)
                if filled(outline, body_name, x + .5, cy)]
        assert stem and body.yMax * .35 < cy < body.yMax * .65, dotted
        next_origin = metrics[name][0] + pair_values(font).get((name, body_name), 0)
        target = (min(stem) + max(stem) + 1 + next_origin) / 2
        assert abs(target - cx) <= 2, (dotted, cx, target)

faces = {}
for index, style in enumerate(styles, start=1):
    weight = index * 100
    ttf, woff = (TTFont(dist / f'Molsans-{style}.{ext}') for ext in ('ttf', 'woff2'))
    faces[style] = ttf
    assert woff.flavor == 'woff2'
    cmap = ttf.getBestCmap()
    assert cmap == woff.getBestCmap() == faces['Thin'].getBestCmap()
    assert len(cmap) == 246
    assert all(ord(c) in cmap for c in western_letters)
    assert all(ord(c) in cmap for c in '¡¿„‚‹›‐‑§†‡€ªº‰Ŀŀᵈᵉʳˢ')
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
        for plain, accented in [('Va', 'Vå'), ('Wo', 'Wö'), ('AV', 'ÅV'),
                                 ('Va', 'Vá'), ('Va', 'Và'), ('Va', 'Vâ'), ('Va', 'Vã'),
                                 ('Va', 'Vä'), ('To', 'Tó'), ('Ve', 'Vê'), ('AV', 'ÀV')]:
            assert pairs[tuple(cmap[ord(c)] for c in plain)] == pairs[tuple(cmap[ord(c)] for c in accented)]
        names = font['name']
        assert names.getDebugName(16) == 'Molsans'
        assert names.getDebugName(17) == style
        linked_family = 'Molsans' if style in ('Regular', 'Bold') else f'Molsans {style}'
        assert names.getDebugName(1) == linked_family
        assert names.getDebugName(2) == ('Bold' if style == 'Bold' else 'Regular')
        assert names.getDebugName(4) == f'Molsans {style}'
        assert names.getDebugName(6) == f'Molsans-{style}'
        assert names.getDebugName(5) == 'Version 1.901'
        assert abs(font['head'].fontRevision - 1.901) < 1 / 65536
        assert font['name'].getDebugName(13) == 'Licensed under the MIT License.'
        assert font['OS/2'].usWeightClass == weight
        assert font['OS/2'].fsSelection & 0x61 == (0x20 if style == 'Bold' else 0x40)
        assert font['head'].macStyle & 3 == (1 if style == 'Bold' else 0)
        assert font['OS/2'].fsType == 0
        assert font['hmtx']['M'] == font['hmtx']['M.low']
        assert font['glyf']['M'].yMax - font['glyf']['M.low'].yMax == 24
        layout = font['GSUB'].table
        features = {r.FeatureTag: r.Feature for r in layout.FeatureList.FeatureRecord}
        check_contextual_m(font, features['calt'], cmap)
        alternate = features['ss01']
        assert font['name'].getDebugName(alternate.FeatureParams.UINameID) == 'Scientific M'
        assert substitutions(font, alternate) == {'M': 'M.science', 'M.low': 'M.science'}
        for tag, src, dst in [('sups', '0123456789+-−ders', superscripts + '⁺⁻⁻ᵈᵉʳˢ'),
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
        check_accented_letters(font, cmap)
        check_upper_marks(font, cmap)
        # x + macron has no precomposed Unicode character.
        body, accent = glyf['x'], glyf[cmap[0x0304]]
        dx, dy = attachment(font, 'x', cmap[0x0304])
        center = dx + (accent.xMin + accent.xMax) / 2
        assert abs(center - (body.xMin + body.xMax) / 2) <= 2
        assert body.yMax <= dy + accent.yMin < dy + accent.yMax <= font['OS/2'].usWinAscent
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
        for letter, expected in [('M', (1,0)), ('M.low', (1,0)), ('a', (1,1)), ('o', (1,1))]:
            assert topology(glyphs, letter) == expected, (style, letter)
        if style == 'Regular':
            # The exit of a meets the cut without an extra ledge or reversal.
            shaft, handle, join, tip = glyf['a'].coordinates[1:5]
            assert shaft[0] == handle[0] < join[0] < tip[0]
            assert abs((join[0]-handle[0])/(handle[1]-join[1])
                       - (tip[0]-join[0])/(join[1]-tip[1])) < .01
            for name in ('M','M.low'):
                points = glyf[name].coordinates
                assert all((x+307,y) == q for (x,y),q in zip(points[26:36],points[16:26]))
            for y in (100, 265, 425, 500):
                for x in range(40, 280, 10):
                    assert filled(glyphs,'o',x,y) == filled(glyphs,'o',560-x,y)
            # The two must carry more ink inside its existing raised/lowered box.
            for char, y_min in [('²', 345), ('₂', -167)]:
                two = glyf[cmap[ord(char)]]
                assert (two.xMin, two.xMax, two.yMin, two.yMax) == (39, 318, y_min, y_min + 416)
                assert ink(font, char) > 55_000
            # Check the charge's vertical stroke away from its crossbar.
            assert filled(glyphs, cmap[ord('⁺')], 128, 606)
            assert not filled(glyphs, cmap[ord('⁺')], 124, 606)
            # The outward sweep adds ink at the foot and turns upwards at the tip.
            lam = cmap[ord('λ')]
            assert filled(glyphs, lam, 32, 15) and not filled(glyphs, lam, 32, 55)
            assert filled(glyphs, lam, 44, 55)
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
    assert ttf.getTableData('GSUB') == woff.getTableData('GSUB')
    assert ttf.getTableData('GPOS') == woff.getTableData('GPOS')
    desktop, web = ttf['glyf'], woff['glyf']
    for name in ttf.getGlyphOrder():
        assert desktop[name].getCoordinates(desktop) == web[name].getCoordinates(web), (style, name)
    glyphs = ttf.getGlyphSet()
    catalan_dot_spacing(ttf, cmap)
    if index in (1, len(styles)):
        for letters, expected in [('γλκ←↔≠ßẞ€†‡', (1, 0)), ('δσÆŒ§', (1, 1)),
                                  ('æœ', (1, 2)), ('≈¡¿', (2, 0)), ('‰', (4, 3))]:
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
# The letter-with-dot adjusts its advance to keep both sides of the dot clear.
assert all(v[0] == faces['Medium']['hmtx'][g][0]
           for g, v in faces['Regular']['hmtx'].metrics.items() if g != 'ldot')
package = {f'{ext}/Molsans-{style}.{ext}': dist / f'Molsans-{style}.{ext}'
           for style in styles for ext in ('ttf', 'woff2')}
package['LICENSE'] = dist.parent / 'LICENSE'
with ZipFile(dist / 'Molsans-Family.zip') as archive:
    assert sorted(archive.namelist()) == sorted(package)
    for member, path in package.items():
        assert archive.read(member) == path.read_bytes(), member
print('Molsans v1.9.1 verified: nine weights in TTF and WOFF2, six Western European languages, scientific notation, OpenType features and family archive.')
