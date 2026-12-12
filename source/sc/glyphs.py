"""Original 1000 UPM Regular drawings for the first Molsans SC corner study."""

from math import hypot

from fontTools.pens.ttGlyphPen import TTGlyphPen


def _toward(point, neighbor, distance):
    dx, dy = neighbor[0] - point[0], neighbor[1] - point[1]
    scale = distance / hypot(dx, dy)
    return round(point[0] + scale * dx), round(point[1] + scale * dy)


def _contour(pen, points, trims):
    # Trim each side of a corner along its own tangent, including the sloped
    # walls of 口. The original corner becomes the quadratic control point.
    for i, (point, trim) in enumerate(zip(points, trims)):
        start = _toward(point, points[i - 1], trim)
        end = _toward(point, points[(i + 1) % len(points)], trim)
        if i == 0:
            pen.moveTo(start)
        else:
            pen.lineTo(start)
        if trim:
            pen.qCurveTo(point, end)
    pen.closePath()


# Outer contours run clockwise from the top left. Both uprights extend
# below the bottom stroke, with a slightly longer foot on the left.
# Each counter runs counterclockwise from the top left.
DRAWINGS = {
    '口': (
        [(112, 688), (888, 688), (867, 32), (787, 32),
         (788, 54), (211, 54), (212, 22), (132, 22)],
        [
            [(194, 618), (209, 125), (790, 125), (806, 618)],
        ],
    ),
    '日': (
        [(165, 770), (834, 770), (829, -39), (748, -39),
         (748, -15), (250, -15), (250, -48), (170, -48)],
        [
            [(246, 698), (248, 409), (751, 409), (753, 698)],
            [(248, 343), (249, 57), (748, 57), (750, 343)],
        ],
    ),
    '田': (
        [(88, 735), (913, 735), (903, -6), (825, -6),
         (825, 16), (176, 16), (177, -16), (99, -16)],
        [
            [(168, 666), (172, 409), (461, 409), (461, 666)],
            [(537, 666), (537, 409), (830, 409), (834, 666)],
            [(173, 344), (175, 85), (461, 85), (461, 344)],
            [(537, 344), (537, 85), (826, 85), (829, 344)],
        ],
    ),
}


def make_glyphs(variant):
    """Return TT glyphs for 'square' or 'soft', on identical skeletons."""
    if variant == 'square':
        shoulder, foot, counter = 4, 0, 2
    elif variant == 'soft':
        shoulder, foot, counter = 56, 5, 20
    else:
        raise ValueError(f'Unknown corner study: {variant!r}')

    glyphs = {}
    for char, (outside, counters) in DRAWINGS.items():
        pen = TTGlyphPen(None)
        _contour(pen, outside, (shoulder, shoulder, foot, foot, foot, foot, foot, foot))
        for inside in counters:
            _contour(pen, inside, (counter,) * 4)
        glyphs[char] = pen.glyph()
    return glyphs
