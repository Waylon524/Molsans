"""Complete the eight missing signs with strokes from this Noto Sans instance."""
import pathops
from fontTools.pens.ttGlyphPen import TTGlyphPen

MISSING = '←→↔⇌≈≠≤≥'


def add_relations(font):
    glyphs = font.getGlyphSet()
    glyf = font['glyf']
    cmap = font.getBestCmap()
    plus = glyf[cmap[ord('+')]]
    axis = (plus.yMin + plus.yMax) / 2
    advance = font['hmtx'][cmap[ord('+')]][0]
    center = advance / 2

    def part(char, cx, cy, sx=1, sy=1):
        glyph = glyphs[cmap[ord(char)]]
        path = pathops.Path()
        glyph.draw(path.getPen())
        x0, y0, x1, y1 = path.bounds
        return path.transform(sx, 0, 0, sy, cx - sx*(x0+x1)/2, cy - sy*(y0+y1)/2)

    def clip(path, left, bottom, right, top):
        box = pathops.Path()
        box.moveTo(left, bottom)
        box.lineTo(right, bottom)
        box.lineTo(right, top)
        box.lineTo(left, top)
        box.close()
        return pathops.op(path, box, pathops.PathOp.INTERSECTION)

    def store(char, width, *pieces):
        path = pieces[0]
        for piece in pieces[1:]:
            path = pathops.op(path, piece, pathops.PathOp.UNION)
        pen = TTGlyphPen(None)
        pathops.simplify(path, clockwise=True).draw(pen)
        glyph = pen.glyph()
        name = f'uni{ord(char):04X}'
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        font['hmtx'][name] = width, glyph.xMin
        for table in font['cmap'].tables:
            if table.isUnicode():
                table.cmap[ord(char)] = name

    equal = glyf[cmap[ord('=')]]
    gap = (equal.yMax - equal.yMin) * .38
    store('≈', advance, part('~', center, axis+gap), part('~', center, axis-gap))
    store('≠', advance, part('=', center, axis), part('/', center, axis, .79, .78))
    for ch, angle in [('≤','<'), ('≥','>')]:
        store(ch, advance, part(angle, center, axis+85, 1, .82), part('−', center, axis-226))

    # Intersect the native chevron with a vertical cut to keep both barbs at
    # their natural stroke weight. Connect the shaft inside the ink at the tip.
    width, left = 800, plus.xMin
    right = width - left
    head = part('>', 0, axis, .73, 1.17)
    tip = head.bounds[2]
    head = head.transform(1, 0, 0, 1, right-tip, 0)
    head = clip(head, right-154, -1000, right+1, 1500)
    back = head.transform(-1, 0, 0, 1, width, 0)
    minus = glyf[cmap[ord('−')]]
    stroke = minus.yMax - minus.yMin

    def shaft(x0, x1):
        return part('−', (x0+x1)/2, axis, (x1-x0)/(minus.xMax-minus.xMin))

    store('→', width, shaft(left, right-stroke/2), head)
    store('←', width, shaft(left+stroke/2, right), back)
    store('↔', width, shaft(left+stroke/2, right-stroke/2), back, head)
    barb = clip(head, 0, axis-stroke/2, width, 1500)
    upper = pathops.op(shaft(left, right-stroke/2), barb, pathops.PathOp.UNION)
    store('⇌', width, upper.transform(1, 0, 0, 1, 0, 96),
          upper.transform(-1, 0, 0, -1, width, 2*axis-96))
    font.setGlyphOrder(list(glyf.glyphOrder))
