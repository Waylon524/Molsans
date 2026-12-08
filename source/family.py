"""Build the Molsans static weight family from the base drawing."""
import argparse
from collections import defaultdict
from functools import lru_cache
import json
from math import ceil, floor, hypot
from pathlib import Path
import subprocess
import string
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.misc.bezierTools import segmentSegmentIntersections
from fontTools.pens.basePen import BasePen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from catalan import CATALAN_FEATURE, add_catalan
from diacritics import ACCENT_BASES, DOTLESS_FEATURE, add_diacritics
from latin_punctuation import FRENCH_SUPERIORS, add_publishing_forms

VERSION = '1.900'

# Extra bearing only where a preceding contour approaches the left end
# of the t/f crossbar. The values already allow for both thicker edges.
INCREASES = {
    'ut':24, 'dt':20, 'qt':20, 'ct':21, 'Ot':23, 'Dt':18, 'Qt':27,
    'rt':29, 'vt':30, 'wt':30, 'yt':28, 'xt':23, 'zt':23,
    'tt':24, 'ft':12, 'Pt':19, 'Jt':13, 'Rt':12, 'Ut':12, 'jt':12,
    'st':12, 'Mt':10, 'Nt':10,
    'vf':26, 'wf':26, 'yf':24, 'rf':22, 'xf':19, 'zf':17,
    'Qf':15, 'tf':14, 'Of':13, 'Pf':12, 'cf':12, 'uf':11,
    'df':10, 'qf':10, 'ff':10, 'Df':10, 'Jf':10,
}

class OutlinePen(BasePen):
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.data = []
    def store(self, op, *points):
        self.data.append([op, *(v for point in points for v in point)])
    def _moveTo(self, p):
        self.store(0, p)
    def _lineTo(self, p):
        self.store(1, p)
    def _qCurveToOne(self, p, q):
        self.store(2, p, q)
    def _curveToOne(self, p, q, r):
        self.store(3, p, q, r)
    def _closePath(self):
        self.store(4)
    def _endPath(self):
        self.store(4)

def shorten_stroke(contour, inset):
    # Move the ends of a four-cornered stroke along its axis.
    a, b, c, d, close = contour
    assert [v[0] for v in (a, b, c, d, close)] == [0, 1, 1, 1, 4]
    dx, dy = d[1] - a[1], d[2] - a[2]
    scale = inset / hypot(dx, dy)
    for point, direction in ((a, 1), (b, 1), (c, -1), (d, -1)):
        point[1] += direction * dx * scale
        point[2] += direction * dy * scale


def space_heavy_symbols(name, commands, growth):
    # Keep the two marks discrete as the stroke grows beyond Bold. Moving
    # the right mark into added advance preserves the outside sidebearings.
    double_quotes = {'quotedblleft', 'quotedblright', 'quotedbl'}
    guillemets = {'guillemotleft', 'guillemotright'}
    comparisons = {'lessequal', 'greaterequal'}
    if name == 'numbersign':
        # Its upper bar extends towards the crossbar in combinations such as #t.
        return round(growth * 0.30)
    if name == 'ellipsis':
        step = round(growth * 52 / 46)  # Keep 56 units of white between the Black dots.
    elif name in double_quotes:
        step = round(growth * 1.35)
    elif name in guillemets:
        step = growth
    elif name in comparisons or name == 'plusminus':
        step = 0
    else:
        return 0
    contour = -1
    for row in commands:
        if row[0] == 0:
            contour += 1
        dx, dy = contour * step, 0
        if step == 0:
            upper_contours = 2 if name == 'plusminus' else 1
            dy = growth / 2 if contour < upper_contours else -growth / 2
        for i in range(1, len(row), 2):
            row[i] += dx
            row[i + 1] += dy
    return contour * step


def weighted_glyph(commands, glyf, shift=0):
    pen = TTGlyphPen(None)
    convert = Cu2QuPen(TransformPen(pen, (1, 0, 0, 1, shift, 0)), max_err=.6, reverse_direction=True)
    for op, *coords in commands:
        getattr(convert, ['moveTo', 'lineTo', 'qCurveTo', 'curveTo', 'closePath'][op])(
            *zip(coords[::2], coords[1::2]))
    glyph = pen.glyph()
    glyph.recalcBounds(glyf)
    return glyph


def strengthen_scripts(font, helper, weight):
    """Thicken the finished annotation strokes inside their original ink boxes."""
    cmap, glyf = font.getBestCmap(), font['glyf']
    glyphs = font.getGlyphSet()
    drawings = {}
    for char in '⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉⁺⁻' + FRENCH_SUPERIORS:
        name = cmap[ord(char)]
        pen = OutlinePen(glyphs)
        glyphs[name].draw(pen)
        # The heavy zeros need extra white on either side of the floating slash.
        growth = 8 if char in '⁰₀' and weight >= 700 else 14
        drawings[name] = {'commands': pen.data, 'width': growth}

    result = json.loads(subprocess.check_output([helper], input=json.dumps(drawings).encode()))
    for name, commands in result.items():
        original = glyf[name]
        glyph = weighted_glyph(commands, glyf)
        sx = (original.xMax - original.xMin) / (glyph.xMax - glyph.xMin)
        sy = (original.yMax - original.yMin) / (glyph.yMax - glyph.yMin)
        # The minus is itself a single horizontal stroke. Let it thicken
        # equally above and below its original centreline.
        if name == cmap[ord('⁻')]:
            sy = 1
        cy = (original.yMax + original.yMin) / 2
        mid = (glyph.yMax + glyph.yMin) / 2
        for i, (x, y) in enumerate(glyph.coordinates):
            glyph.coordinates[i] = (round(original.xMin + (x - glyph.xMin) * sx),
                                    round(cy + (y - mid) * sy))
        glyph.recalcBounds(glyf)
        glyf[name] = glyph


def adjust_outlines(font, width, extra_advance, helper):
    glyphset = font.getGlyphSet()
    outlines = {}
    mark_advances = {}
    cmap = font.getBestCmap()
    height_aligned = {name for cp, name in cmap.items() if chr(cp).isalnum()} | {'M.low', 'M.science'}
    script_names = {cmap[ord(c)] for c in '⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉⁺⁻'}
    primes = {cmap[ord(c)] for c in '′″'}
    for name in font.getGlyphOrder():
        if name == '.notdef':
            continue
        pen = OutlinePen(glyphset)
        glyphset[name].draw(pen)
        delta = width
        if name in script_names:
            if width < 0:
                delta = width * 0.52
            elif width > 24:
                delta = 24 + (width - 24) * 0.22
        elif width < 0 and name == 'degree':
            delta = width * 0.60
        elif width < 0 and name in primes:
            # Keep the original inset at the tips while lightening the sides less.
            delta = width * 0.75
            for start in range(0, len(pen.data), 5):
                shorten_stroke(pen.data[start:start + 5], (delta - width) / 2)
        if width > 24:
            mark_advances[name] = space_heavy_symbols(name, pen.data, width - 24)
            if name in {'at', 'beta'}:
                # A crowded opening in each of these drawings closes under
                # the full Black stroke. Draw a gentler upper weight curve.
                delta = 24 + (width - 24) * 0.43
            elif name == 'zero':
                shorten_stroke(pen.data[-5:], (width - 24) * 0.9)
        outlines[name] = {'commands': pen.data, 'width': delta}

    adjusted = json.loads(subprocess.check_output([helper], input=json.dumps(outlines).encode()))

    glyf = font['glyf']
    for name, commands in adjusted.items():
        if not commands:
            if outlines[name]['commands']:
                raise ValueError(f'Weight adjustment erased {name}')
            continue
        original_min = glyf[name].xMin
        advance, bearing = font['hmtx'][name]
        glyph = weighted_glyph(commands, glyf, extra_advance // 2)
        if width < 0 and name in height_aligned:
            # An inset pulls flat feet off the baseline and shrinks the cap height.
            # Put both extremities back on the source drawing's alignment lines.
            original = glyf[name]
            scale = (original.yMax - original.yMin) / (glyph.yMax - glyph.yMin)
            for i, (x, y) in enumerate(glyph.coordinates):
                glyph.coordinates[i] = x, round(original.yMin + (y - glyph.yMin) * scale)
            glyph.recalcBounds(glyf)
        glyf[name] = glyph
        font['hmtx'][name] = advance + extra_advance + mark_advances.get(name, 0), bearing + glyph.xMin - original_min


def space_narrow_accents(font, pairs, weight):
    """Open pairs only where a neighbouring outline approaches the accent on I/i."""
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap()
    glyf = font['glyf']
    metrics = font['hmtx']
    accents = {}
    for char in 'îïÎÏ':
        name = cmap[ord(char)]
        component = glyf[name].components[1]
        mark = glyf[component.glyphName]
        accents[name] = component.y + mark.yMin, component.y + mark.yMax
    lowest = min(low for low, high in accents.values())
    highest = max(high for low, high in accents.values())

    scan_extent = 2 * font['head'].unitsPerEm

    @lru_cache(maxsize=None)
    def upper_edges(name):
        pen = OutlinePen(glyph_set)
        glyph_set[name].draw(pen)
        edges = {}
        for op, *coords in pen.data:
            points = list(zip(coords[::2], coords[1::2]))
            if op == 0:
                start = previous = points[0]
                continue
            segment = [previous, *(points or [start])]
            previous = segment[-1]
            ys = [p[1] for p in segment]
            # Sample off the integer grid to avoid coinciding with flat tops.
            start_y = max(lowest, min(ys))
            end_y = min(highest, max(ys))
            for y in range(ceil((start_y - .5) / 4) * 4, floor(end_y - .5) + 1, 4):
                scan = ((-scan_extent, y + .5), (scan_extent, y + .5))
                for hit in segmentSegmentIntersections(segment, scan):
                    x = hit.pt[0]
                    left, right = edges.get(y, (x, x))
                    edges[y] = min(x, left), max(x, right)
        return edges

    # Heavier ink needs a little more surrounding white.
    target = 26 + weight // 300
    for accent, (bottom, top) in accents.items():
        for other in font.getGlyphOrder():
            body = glyf[other]
            if (not body.numberOfContours or not metrics[other][0]
                    or body.yMax <= bottom or body.yMin >= top):
                continue
            for left, right in ((other, accent), (accent, other)):
                key = left, right
                old = pairs.get(key, 0)
                advance = metrics[left][0] + old
                if advance + glyf[right].xMin - glyf[left].xMax >= target:
                    continue
                first, second = upper_edges(left), upper_edges(right)
                rows = first.keys() & second.keys()
                gap = min((advance + second[y][0] - first[y][1] for y in rows
                           if bottom <= y + .5 <= top), default=target)
                if gap < target:
                    pairs[key] = old + ceil(target - gap)


def compile_layout(font, mark_features, weight):
    pairs = {}
    for lookup in font['GPOS'].table.LookupList.Lookup:
        assert lookup.LookupType == 2
        for sub in lookup.SubTable:
            assert sub.Format == 1 and sub.ValueFormat1 == 4 and sub.ValueFormat2 == 0
            for first, ps in zip(sub.Coverage.glyphs, sub.PairSet):
                for item in ps.PairValueRecord:
                    pairs[first, item.SecondGlyph] = item.Value1.XAdvance
    cmap = font.getBestCmap()
    for (a, b), extra in INCREASES.items():
        key = cmap[ord(a)], cmap[ord(b)]
        pairs[key] = pairs.get(key, 0) + extra
        if a == 'M':
            low = 'M.low', key[1]
            pairs[low] = pairs.get(low, 0) + extra
    # Both M styles have vertical outer stems and the same sidebearings.
    # Include pairs where ss01 is enabled for only part of a text run.
    for (first, second), value in list(pairs.items()):
        if first == 'M':
            pairs['M.science', second] = value
        if second == 'M':
            pairs[first, 'M.science'] = value
    pairs['M.science', 'M.science'] = pairs['M', 'M']
    # Match the visible side of the letter at each end of a pair. For example,
    # œ takes the incoming kerning of o and the outgoing kerning of e.
    incoming, outgoing = defaultdict(list), defaultdict(list)
    for variant, base in {**ACCENT_BASES, 'i.dotless': 'i', 'j.dotless': 'j'}.items():
        incoming[base].append(variant)
        outgoing[base].append(variant)
    for char, left, right in [('Æ', 'A', 'E'), ('æ', 'a', 'e'), ('Œ', 'O', 'E'),
                              ('œ', 'o', 'e'), ('ß', 'b', 's'), ('ẞ', 'B', 'S')]:
        name = cmap[ord(char)]
        incoming[left].append(name)
        outgoing[right].append(name)
    incoming['L'].append('Ldot')
    incoming['l'].append('ldot')
    for (first, second), value in list(pairs.items()):
        for left in [first, *outgoing[first]]:
            for right in [second, *incoming[second]]:
                pairs[left, right] = value
    space_narrow_accents(font, pairs, weight)

    def glyphs(chars):
        return ' '.join(cmap[ord(char)] for char in chars)

    pair_rules = ''.join(f'pos {a} {b} {v};\n' for (a, b), v in sorted(pairs.items()) if v)
    lower_accents = ' '.join(name for name, base in ACCENT_BASES.items() if base.islower())
    features = f"""
languagesystem DFLT dflt;
languagesystem latn dflt;
languagesystem grek dflt;
{DOTLESS_FEATURE}
{CATALAN_FEATURE}
@lower = [{glyphs(string.ascii_lowercase + 'æœßŀ')} {lower_accents} i.dotless j.dotless];
feature calt {{
    lookupflag IgnoreMarks;
    sub M' @lower by M.low;
}} calt;
feature ss01 {{
    featureNames {{ name "Scientific M"; }};
    sub M by M.science;
    sub M.low by M.science;
}} ss01;
feature sups {{
    sub [{glyphs('0123456789+−-')}] by [{glyphs('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻')}];
    sub [{glyphs('ders')}] by [{glyphs(FRENCH_SUPERIORS)}];
}} sups;
feature subs {{
    sub [{glyphs('0123456789')}] by [{glyphs('₀₁₂₃₄₅₆₇₈₉')}];
}} subs;
feature kern {{
    lookupflag IgnoreMarks;
    {pair_rules}
}} kern;
{mark_features}
"""
    addOpenTypeFeaturesFromString(font, features)


# Style, OpenType weight, stem-width adjustment and added advance (font units).
FACES = (
    ('Thin',       100, -52, -18),
    ('ExtraLight', 200, -34, -12),
    ('Light',      300, -16,  -6),
    ('Regular',    400,   0,   0),
    ('Medium',     500,   8,   0),
    ('SemiBold',   600,  16,   8),
    ('Bold',       700,  24,  16),
    ('ExtraBold',  800,  46,  32),
    ('Black',      900,  70,  52),
)

def identity(font, style, weight):
    legacy_family = 'Molsans' if style in ('Regular', 'Bold') else f'Molsans {style}'
    legacy_style = 'Bold' if style == 'Bold' else 'Regular'
    full_name = f'Molsans {style}'
    ps = f'Molsans-{style}'
    replacement = {1: legacy_family, 2: legacy_style, 3: f'{ps}:{VERSION}',
                   4: full_name, 5: f'Version {VERSION}', 6: ps, 16: 'Molsans', 17: style}
    for record in font['name'].names:
        if record.nameID in replacement:
            record.string = replacement[record.nameID].encode(record.getEncoding())
    os2 = font['OS/2']
    os2.usWeightClass = weight
    os2.recalcAvgCharWidth(font)
    os2.recalcUnicodeRanges(font)
    os2.fsSelection = (os2.fsSelection & ~0x60) | (0x20 if style == 'Bold' else 0x40)
    head = font['head']
    head.macStyle = (head.macStyle & ~1) | (style == 'Bold')
    head.fontRevision = float(VERSION)

def package_family(directory):
    files = [(f'{ext}/Molsans-{style}.{ext}', directory / f'Molsans-{style}.{ext}')
             for ext in ('ttf', 'woff2') for style, *_ in FACES]
    files.append(('LICENSE', Path(__file__).resolve().parents[1] / 'LICENSE'))
    with ZipFile(directory / 'Molsans-Family.zip', 'w') as archive:
        for name, path in files:
            # ZipInfo's fixed timestamp keeps the download reproducible.
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)

def build_family(source, output):
    output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix='molsans-family-', dir=output) as tmp:
        helper = str(Path(tmp) / 'embolden')
        swift = str(Path(__file__).with_name('embolden.swift'))
        subprocess.run(['swiftc', swift, '-o', helper], check=True)
        for style, weight, width, extra_advance in FACES:
            font = TTFont(source, recalcTimestamp=False)
            if width:
                adjust_outlines(font, width, extra_advance, helper)
            mark_features = add_diacritics(font)
            add_catalan(font)
            add_publishing_forms(font)
            strengthen_scripts(font, helper, weight)
            compile_layout(font, mark_features, weight)
            identity(font, style, weight)
            glyphs = (font['glyf'][name] for name in font.getGlyphOrder())
            visible = [g for g in glyphs if g.numberOfContours]
            if (min(g.yMin for g in visible) < -font['OS/2'].usWinDescent
                    or max(g.yMax for g in visible) > font['OS/2'].usWinAscent):
                raise ValueError(f'{style} extends beyond the family Windows metrics')
            font.save(Path(tmp) / f'Molsans-{style}.ttf')
            font.flavor = 'woff2'
            font.save(Path(tmp) / f'Molsans-{style}.woff2')
            print(f'Built Molsans {style} as TTF and WOFF2')
        package_family(Path(tmp))
        for path in Path(tmp).glob('Molsans-*'):
            path.replace(output / path.name)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build_family(args.source, args.output)
