"""Build Molsans's above-base marks from the finished outlines of each weight."""
from math import cos, pi, sin
from string import ascii_letters

from fontTools.pens.recordingPen import RecordingPen, replayRecording
from fontTools.pens.ttGlyphPen import TTGlyphPen


# A nonspacing mark sits at a plausible height even before mark positioning.
MARK_ORIGIN_Y = 600
MARK_NAMES = ('uni0304', 'uni0308', 'uni030A')
ACCENT_BASES = {'Aring': 'A', 'aring': 'a', 'odieresis': 'o'}
DOTLESS_FEATURE = """
@AboveAccents = [uni0304 uni0308 uni030A];
feature ccmp {
    sub i' @AboveAccents by i.dotless;
    sub j' @AboveAccents by j.dotless;
} ccmp;
"""


def circle(pen, cx, cy, radius, direction):
    # Eight quadratic arcs, with the control point at the intersection of tangents.
    pen.moveTo((cx + radius, cy))
    control_radius = radius / cos(pi / 8)
    for step in range(8):
        halfway = direction * (step + 0.5) * pi / 4
        end = direction * (step + 1) * pi / 4
        pen.qCurveTo((cx + control_radius * cos(halfway), cy + control_radius * sin(halfway)),
                     (cx + radius * cos(end), cy + radius * sin(end)))
    pen.closePath()


def rounded_box(pen, left, bottom, right, top, radius):
    # Clockwise contour. The small corner radius echoes the i dot and horizontal bars.
    r = radius
    pen.moveTo((left + r, bottom))
    pen.qCurveTo((left, bottom), (left, bottom + r))
    pen.lineTo((left, top - r))
    pen.qCurveTo((left, top), (left + r, top))
    pen.lineTo((right - r, top))
    pen.qCurveTo((right, top), (right, top - r))
    pen.lineTo((right, bottom + r))
    pen.qCurveTo((right, bottom), (right - r, bottom))
    pen.closePath()


def make_marks(stem):
    bottom = MARK_ORIGIN_Y
    ring = TTGlyphPen(None)
    outer = round(63 + stem * .11)
    inner = outer - round(13 + stem * .20)
    circle(ring, 0, bottom + outer, outer, -1)
    circle(ring, 0, bottom + outer, inner, 1)

    dots = TTGlyphPen(None)
    half = round(13 + stem * .23)
    separation = round(65 + stem * .10)
    for x in (-separation, separation):
        rounded_box(dots, x - half, bottom, x + half, bottom + 2 * half, round(half * .22))

    macron = TTGlyphPen(None)
    half_width = round(117 + stem * .15)
    height = round(12 + stem * .33)
    rounded_box(macron, -half_width, bottom, half_width, bottom + height, round(height * .10))
    return {'uni0304': macron.glyph(), 'uni0308': dots.glyph(), 'uni030A': ring.glyph()}


def remove_dot(glyph):
    # i and j have a discrete dot above the x-height and a baseline-reaching stem.
    drawing = RecordingPen()
    glyph.draw(drawing)
    pen = TTGlyphPen(None)
    contour = []
    for command, points in drawing.value:
        contour.append((command, points))
        if command == 'closePath':
            if min(y for _, coords in contour for x, y in coords) <= 0:
                replayRecording(contour, pen)
            contour.clear()
    return pen.glyph()


def top_anchor(glyf, name):
    glyph = glyf[name]
    x = (glyph.xMin + glyph.xMax) / 2
    if name in ('a', 'i', 'j', 'i.dotless', 'j.dotless', 'l'):
        # The foot of a/l and the tail of j extend beyond the shoulder or stem.
        top = [x for x, y in glyph.coordinates if y == glyph.yMax]
        x = (min(top) + max(top)) / 2
    gap = 32 if glyph.yMax >= 640 else 40
    return round(x), glyph.yMax + gap


def add_diacritics(font):
    """Install marks/composites and return mark positioning to compile alongside kerning."""
    glyf = font['glyf']
    metrics = font['hmtx']
    stem = glyf['I'].xMax - glyf['I'].xMin

    def add(name, glyph, advance):
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        metrics[name] = advance, glyph.xMin

    for name, glyph in make_marks(stem).items():
        add(name, glyph, 0)
    glyph_set = font.getGlyphSet()
    for letter in 'ij':
        add(letter + '.dotless', remove_dot(glyph_set[letter]), metrics[letter][0])

    bases = [*ascii_letters, 'i.dotless', 'j.dotless', 'M.low', 'M.science']
    anchors = {name: top_anchor(glyf, name) for name in bases}
    for name, base in ACCENT_BASES.items():
        accent = 'uni0308' if name == 'odieresis' else 'uni030A'
        x, y = anchors[base]
        pen = TTGlyphPen(glyf)
        pen.addComponent(base, (1, 0, 0, 1, 0, 0))
        pen.addComponent(accent, (1, 0, 0, 1, x, y - MARK_ORIGIN_Y))
        add(name, pen.glyph(), metrics[base][0])

    font.setGlyphOrder(list(glyf.glyphOrder))
    codepoints = {0x00C5: 'Aring', 0x00E5: 'aring', 0x00F6: 'odieresis', 0x212B: 'Aring',
                  0x0304: 'uni0304', 0x0308: 'uni0308', 0x030A: 'uni030A'}
    for subtable in font['cmap'].tables:
        if subtable.isUnicode():
            subtable.cmap.update(codepoints)

    feature = [f"markClass [{' '.join(MARK_NAMES)}] <anchor 0 {MARK_ORIGIN_Y}> @TopAccent;",
               'feature mark {']
    for name, (x, y) in anchors.items():
        feature.append(f'    pos base {name} <anchor {x} {y}> mark @TopAccent;')
    feature.append('} mark;')
    return '\n'.join(feature)
