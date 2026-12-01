"""Set the Catalan geminated L with a dot centred between its two stems."""
from math import ceil

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import ROUND_XY_TO_GRID, UNSCALED_COMPONENT_OFFSET


# Match the three-character spelling in plain text, including untagged captions.
# Reusing the encoded letter-with-dot gives both spellings the same layout.
CATALAN_FEATURE = """
feature ccmp {
    sub l' periodcentered' l by ldot;
    sub L' periodcentered' L by Ldot;
} ccmp;
"""


def add_catalan(font):
    glyf = font['glyf']
    metrics = font['hmtx']
    dot = glyf['periodcentered']
    scale = 0.75
    dot_width = (dot.xMax - dot.xMin) * scale
    dot_cx = (dot.xMax + dot.xMin) * scale / 2
    dot_cy = (dot.yMax + dot.yMin) * scale / 2
    for base, name in [('l', 'ldot'), ('L', 'Ldot')]:
        letter = glyf[base]
        cy = (letter.yMax + letter.yMin) / 2
        # The upper half has one upright stem. The curved lower-case foot
        # and the capital's horizontal arm sit entirely below this band.
        stem = [x for x, y in letter.coordinates if y >= cy]
        stem_center = (min(stem) + max(stem)) / 2
        # Keep the normal ll/LL rhythm, widening only where a heavy dot
        # would overhang the standalone letter-with-dot's right bearing.
        advance = max(metrics[base][0], ceil(2 * stem_center + dot_width + 32))
        cx = stem_center + advance / 2
        pen = TTGlyphPen(glyf)
        pen.addComponent(base, (1, 0, 0, 1, 0, 0))
        pen.addComponent('periodcentered', (scale, 0, 0, scale,
                                           round(cx - dot_cx), round(cy - dot_cy)))
        glyph = pen.glyph(componentFlags=ROUND_XY_TO_GRID | UNSCALED_COMPONENT_OFFSET)
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        metrics[name] = advance, glyph.xMin

    font.setGlyphOrder(list(glyf.glyphOrder))
    for subtable in font['cmap'].tables:
        if subtable.isUnicode():
            subtable.cmap.update({0x013F: 'Ldot', 0x0140: 'ldot'})
