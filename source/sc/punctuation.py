"""Horizontal punctuation for Molsans SC, in the same 1000-unit grid as Han."""
from fontTools.otlLib.builder import (buildLigatureSubstSubtable, buildLookup,
                                     buildPairPosClassesSubtable, buildPairPosGlyphsSubtable,
                                     buildValue)
from fontTools.pens.ttGlyphPen import TTGlyphPen


def add_lookup(font, table_tag, feature, subtable):
    table = font[table_tag].table
    index = len(table.LookupList.Lookup)
    table.LookupList.Lookup.append(buildLookup([subtable]))
    table.LookupList.LookupCount = index + 1
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == feature:
            record.Feature.LookupListIndex.append(index)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


def add_punctuation(font):
    """Compose repeated marks only. A single Latin dash or ellipsis stays intact."""
    cmap = font.getBestCmap()
    glyf, metrics = font['glyf'], font['hmtx']
    order = list(font.getGlyphOrder())
    ligatures = {}

    def register(char, name, pen):
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        metrics[name] = 2000, glyph.xMin
        order.append(name)
        ligatures[(cmap[ord(char)],) * 2] = name

    # Match the Han optical centre and 一's square terminals.
    dash = glyf[cmap[ord('—')]]
    bottom = 360 - (dash.yMax - dash.yMin) // 2
    top = bottom + dash.yMax - dash.yMin
    pen = TTGlyphPen(None)
    pen.moveTo((25, bottom))
    pen.lineTo((25, top))
    pen.lineTo((1975, top))
    pen.lineTo((1975, bottom))
    pen.closePath()
    register('—', 'emdash.double', pen)

    # Preserve the weight-specific outline of the dot, including its corners.
    period = cmap[ord('.')]
    dot = glyf[period]
    pen = TTGlyphPen(glyf)
    for i in range(6):
        dx = round((i + .5) * 2000 / 6 - (dot.xMax + dot.xMin) / 2)
        dy = 360 - (dot.yMax + dot.yMin) // 2
        pen.addComponent(period, (1, 0, 0, 1, dx, dy))
    register('…', 'ellipsis.double', pen)
    font.setGlyphOrder(order)
    add_lookup(font, 'GSUB', 'ccmp', buildLigatureSubstSubtable(ligatures))

    # Keep Western quotes and apostrophes at their native width in Latin
    # text. Add space only on the outside of a quotation next to a Han glyph.
    han = tuple(name for cp, name in cmap.items() if 0x4E00 <= cp <= 0x9FFF or cp == 0x3007)
    left_quotes = tuple(cmap[ord(c)] for c in '“‘')
    right_quotes = tuple(cmap[ord(c)] for c in '”’')
    quotes = {(han, left_quotes): (buildValue({'XAdvance': 150}), None),
              (right_quotes, han): (buildValue({'XAdvance': 180}), None)}
    add_lookup(font, 'GPOS', 'kern', buildPairPosClassesSubtable(quotes, font.getReverseGlyphMap()))

    # Trim only the facing blank sides. Limit the shift by the ink bounds
    # so a heavy bracket can never run into a following mark.
    pairs = {}
    opening = '（〔【《〈「『［｛'
    closing = '）〕】》〉」』］｝'
    stops = '，。、：；！？'
    for first in closing + stops:
        for second in opening + closing + stops + '”’':
            if first in stops and second in stops:
                continue
            left, right = cmap[ord(first)], cmap[ord(second)]
            gap = metrics[left][0] - glyf[left].xMax + glyf[right].xMin
            if second in opening:
                trim = min(680, round(gap * .55))
            else:
                trim = min(450, round(gap) - 240)
            if trim > 0:
                pairs[left, right] = buildValue({'XAdvance': -trim}), None
    add_lookup(font, 'GPOS', 'kern', buildPairPosGlyphsSubtable(pairs, font.getReverseGlyphMap()))
