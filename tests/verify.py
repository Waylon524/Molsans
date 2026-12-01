from pathlib import Path
import string

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.ttLib import TTFont

dist = Path(__file__).resolve().parents[1] / 'dist'
sample = 'Molsans Molstage Molish'
superscripts = '⁰¹²³⁴⁵⁶⁷⁸⁹'
subscripts = '₀₁₂₃₄₅₆₇₈₉'

def pair_values(font):
    return {
        (first, v.SecondGlyph): v.Value1.XAdvance
        for lookup in font['GPOS'].table.LookupList.Lookup
        for sub in lookup.SubTable
        for first, ps in zip(sub.Coverage.glyphs, sub.PairSet)
        for v in ps.PairValueRecord
    }

def ink(font, char):
    gs = font.getGlyphSet()
    pen = AreaPen(gs)
    gs[font.getBestCmap()[ord(char)]].draw(pen)
    return abs(pen.value)

faces = []
for style, weight in [('Regular', 400), ('Medium', 500), ('Bold', 700)]:
    ttf, woff = (TTFont(dist / f'Molsans-{style}.{ext}') for ext in ('ttf', 'woff2'))
    faces.append(ttf)
    assert woff.flavor == 'woff2'
    cmap = ttf.getBestCmap()
    assert cmap == woff.getBestCmap()
    assert len(cmap) == 144
    assert all(ord(c) in cmap for c in string.ascii_letters + string.digits + string.punctuation)
    assert all(ord(c) in cmap for c in '‘’“”«»–—…•·−±×÷°′″')
    assert all(ord(c) in cmap for c in 'µμαβΔ⁺⁻→⇌≤≥' + superscripts + subscripts)
    assert cmap[ord('µ')] == cmap[ord('μ')]
    assert len({ttf['hmtx'][cmap[ord(c)]][0] for c in string.digits}) == 1
    for font in (ttf, woff):
        pairs = pair_values(font)
        for pair, value in {'DI':18, 'OR':24, 'ge':24, 'fo':-70, 'il':18, 're':-34,
                            'ut':24, 'dt':20, 'rt':27, 'tt':24}.items():
            assert pairs[tuple(pair)] == value, (pair, pairs.get(tuple(pair)))
        assert pairs['M.low', 'o'] == -12
        assert pairs['M.science', 'o'] == pairs['M', 'o']
        assert pairs['M.science', 't'] == pairs['M.low', 't']
        assert pairs['m', 'M.science'] == pairs['m', 'M']
        assert font['name'].getDebugName(16) == 'Molsans'
        assert font['name'].getDebugName(17) == style
        assert font['name'].getDebugName(6) == f'Molsans-{style}'
        assert font['name'].getDebugName(5) == 'Version 1.300'
        assert font['name'].getDebugName(13) == 'Licensed under the MIT License.'
        assert font['OS/2'].usWeightClass == weight
        assert font['OS/2'].fsType == 0
        assert font['hmtx']['M'] == font['hmtx']['M.low']
        assert font['glyf']['M'].yMax - font['glyf']['M.low'].yMax == 24
        layout = font['GSUB'].table
        features = {r.FeatureTag: r.Feature for r in layout.FeatureList.FeatureRecord}
        assert 'calt' in features
        alternate = features['ss01']
        assert font['name'].getDebugName(alternate.FeatureParams.UINameID) == 'Scientific M'
        substitutions = {key: value for index in alternate.LookupListIndex
                         for sub in layout.LookupList.Lookup[index].SubTable
                         for key, value in sub.mapping.items()}
        assert substitutions == {'M': 'M.science', 'M.low': 'M.science'}
        glyf = font['glyf']
        assert font['OS/2'].usWinDescent == 244
        assert font['head'].yMin >= -font['OS/2'].usWinDescent
        for row in (superscripts, subscripts):
            assert len({font['hmtx'][cmap[ord(c)]][0] for c in row}) == 1
        for above, below in zip(superscripts, subscripts):
            sup, sub = glyf[cmap[ord(above)]], glyf[cmap[ord(below)]]
            assert sup.yMin > sub.yMax > 0 > sub.yMin
        # At mid-height the bowls of O and Q have the same stem as the original I.
        stem = {'Regular': 86, 'Medium': 94, 'Bold': 110}[style]
        assert glyf['I'].xMax - glyf['I'].xMin == stem
        glyphs = font.getGlyphSet()
        for letter in 'OQ':
            inner_edge = glyf[letter].xMin + stem
            for offset, expected in [(-2, True), (2, False)]:
                pen = PointInsidePen(glyphs, (inner_edge + offset, 360))
                glyphs[letter].draw(pen)
                assert pen.getResult() == expected, (style, letter)
    assert ttf['hmtx'].metrics == woff['hmtx'].metrics
    assert pair_values(ttf) == pair_values(woff)
weights = [sum(ink(f, ch) for ch in sample) for f in faces]
assert weights[0] < weights[1] < weights[2], weights
assert all(v[0] == faces[1]['hmtx'][g][0] for g, v in faces[0]['hmtx'].metrics.items())
print('Molsans v1.3 verified: three weights, science symbols, spacing, M alternates and vertical bounds.')
