"""Publishing punctuation and ordinal forms used in western European text."""
from fontTools.agl import UV2AGL
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib.tables._g_l_y_f import ROUND_XY_TO_GRID, UNSCALED_COMPONENT_OFFSET


FRENCH_SUPERIORS = 'ᵈᵉʳˢ'


def add_publishing_strokes(g, data):
    g('‹', 303, (65, 'M229 438 L70 271 L229 104'))
    g('›', 303, (65, 'M74 438 L233 271 L74 104'))
    g('€', 610, 'M526 595 C480 650 424 685 349 685 C204 685 136 539 136 359 '
                'C136 174 208 33 352 33 C429 33 489 74 536 126',
      (62, 'M53 421 H422 M53 256 H382'))
    g('†', 498, (68, 'M249 -119 V723 M61 470 H437'))
    g('‡', 498, (68, 'M249 -119 V723 M61 470 H437 M61 134 H437'))
    g('§', 503, (66, 'M403 614 C378 657 329 679 266 679 C182 679 129 630 129 563 '
                     'C129 526 146 499 177 475 C202 456 229 443 265 426 L309 405 '
                     'C370 375 398 345 398 301 C398 261 372 230 331 209'),
      (66, 'M177 475 C132 453 104 421 104 378 C104 332 137 299 198 270 L263 240 '
           'C293 227 313 219 331 209 C365 188 383 159 383 121 C383 62 332 22 254 22 '
           'C185 22 128 50 100 105'))
    # Append a third bowl to the same diagonal and pair of bowls as percent.
    g('‰', 1241, (61, 'M1145 168 C1145 90 1097 33 1030 33 C964 33 916 91 916 168 '
                      'C916 247 962 304 1030 304 C1096 304 1145 247 1145 168 Z'))
    data['‰'][:0] = data['%']


def add_publishing_forms(font):
    glyf, metrics = font['glyf'], font['hmtx']
    cmap = font.getBestCmap()
    additions = {0x2010: cmap[ord('-')], 0x2011: cmap[ord('-')]}
    stem = glyf['I'].xMax - glyf['I'].xMin
    glyph_set = font.getGlyphSet()

    def register(char, glyph, advance):
        cp = ord(char)
        name = UV2AGL.get(cp, f'uni{cp:04X}')
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        metrics[name] = advance, glyph.xMin
        additions[cp] = name

    # Spanish opening marks align with the x-height. German opening quotes
    # use the shape and optical separation of each weight's closing quotes.
    for char, original in {'¿': '?', '¡': '!', '‚': '’', '„': '”'}.items():
        base = cmap[ord(original)]
        advance = metrics[base][0]
        transform = (-1, 0, 0, -1, advance, 525) if char in '¿¡' else (1, 0, 0, 1, 0, -600)
        pen = TTGlyphPen(glyf)
        pen.addComponent(base, transform)
        register(char, pen.glyph(componentFlags=ROUND_XY_TO_GRID | UNSCALED_COMPONENT_OFFSET), advance)

    # Ordinal indicators carry an underline to distinguish º from the degree
    # sign. French ordinal endings share the baseline of the superior figures.
    for char, base in zip('ªº' + FRENCH_SUPERIORS, 'aoders'):
        scale = 0.56
        pen = TTGlyphPen(None)
        glyph_set[base].draw(TransformPen(pen, (scale, 0, 0, scale, 7, 350)))
        if char in 'ªº':
            left = round(glyf[base].xMin * scale + 7)
            right = round(glyf[base].xMax * scale + 7)
            top = 307
            bottom = top - round(10 + stem * .22)
            pen.moveTo((left, bottom))
            pen.lineTo((left, top))
            pen.lineTo((right, top))
            pen.lineTo((right, bottom))
            pen.closePath()
        register(char, pen.glyph(), round(metrics[base][0] * scale) + 14)

    font.setGlyphOrder(list(glyf.glyphOrder))
    for subtable in font['cmap'].tables:
        if subtable.isUnicode():
            subtable.cmap.update(additions)
