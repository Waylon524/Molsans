"""Build combining marks and accented Latin letters from each weight's final outlines."""
from math import cos, pi, sin
from string import ascii_letters
from unicodedata import normalize

from fontTools.agl import UV2AGL
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPen, replayRecording
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._g_l_y_f import OVERLAP_COMPOUND


# A nonspacing mark sits at a plausible height even before mark positioning.
MARK_ORIGIN_Y = 600
MACRON = 'uni0304'
TOP_MARKS = ('uni0300', 'uni0301', 'uni0302', 'uni0303', 'uni0304', 'uni0308', 'uni030A')
CEDILLA = 'uni0327'
MARK_NAMES = (*TOP_MARKS, CEDILLA)

# Each row shares one drawing across all of its precomposed letters.
ACCENTS = {}
for codepoint, letters in (
    (0x0300, 'aeiou'), (0x0301, 'aeiou'), (0x0302, 'aeiou'),
    (0x0303, 'ano'), (0x0304, 'a'), (0x0308, 'aeiouy'), (0x030A, 'a'), (0x0327, 'c'),
):
    for base in letters.upper() + letters:
        char = normalize('NFC', base + chr(codepoint))
        ACCENTS[char] = (UV2AGL[ord(char)], base, f'uni{codepoint:04X}')
ACCENT_BASES = {name: base for name, base, _ in ACCENTS.values()}
DOTLESS_FEATURE = f"""
@AboveAccents = [{' '.join(TOP_MARKS)}];
feature ccmp {{
    sub i' @AboveAccents by i.dotless;
    sub j' @AboveAccents by j.dotless;
}} ccmp;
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


def make_marks(stem, reverse_cedilla):
    bottom = MARK_ORIGIN_Y
    ring = TTGlyphPen(None)
    # The ring needs both a visible stroke and an open counter at text sizes.
    outer = round(75 + stem * .045)
    inner = outer - round(24 + stem * .18)
    circle(ring, 0, bottom + outer, outer, -1)
    circle(ring, 0, bottom + outer, inner, 1)

    dots = TTGlyphPen(None)
    half = round(30 + stem * .19)
    # Keep the two dots distinct on a 1× screen, including the heavy weights.
    separation = round(73 + stem * .15)
    for x in (-separation, separation):
        rounded_box(dots, x - half, bottom, x + half, bottom + 2 * half, round(half * .22))

    macron = TTGlyphPen(None)
    half_width = round(117 + stem * .15)
    height = round(34 + stem * .40)
    rounded_box(macron, -half_width, bottom, half_width, bottom + height, round(height * .10))

    # Flat-cut tips match the primes. This width is measured horizontally:
    # the ink perpendicular to the diagonal is narrower than the flat tip.
    thickness = round(44 + stem * .40)
    rise = round(108 + stem * .15)
    run = 88
    left = -round((run + thickness) / 2)
    acute = [(left, bottom), (left + run, bottom + rise),
             (left + run + thickness, bottom + rise), (left + thickness, bottom)]
    grave = [(-x, y) for x, y in reversed(acute)]

    span = round(105 + stem * .14)
    summit = round(10 + stem * .09)
    leg = round(36 + stem * .35)
    notch = round(rise * (span - leg) / (span - summit))
    circumflex = [(-span, bottom), (-summit, bottom + rise), (summit, bottom + rise),
                  (span, bottom), (span - leg, bottom),
                  (0, bottom + notch), (-span + leg, bottom)]
    marks = {'uni0304': macron.glyph(), 'uni0308': dots.glyph(), 'uni030A': ring.glyph()}
    for name, points in [('uni0300', grave), ('uni0301', acute), ('uni0302', circumflex)]:
        pen = TTGlyphPen(None)
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()
        marks[name] = pen.glyph()

    wave = TTGlyphPen(None)
    half = round(109 + stem * .11)
    amplitude = round(66 + stem * .07)
    thickness = round(31 + stem * .36)
    # Both sides have horizontal tangents at the crest and trough.
    def wave_edge(direction, offset):
        for x1, y1, x2, y2 in [(-.76, 1, -.5, 1), (-.25, 1, 0, .5),
                               (.25, 0, .5, 0), (.76, 0, 1, .5)]:
            wave.qCurveTo((direction * x1 * half, bottom + offset + direction * (y1 - .5) * amplitude),
                          (direction * x2 * half, bottom + offset + direction * (y2 - .5) * amplitude))
    middle = amplitude / 2
    wave.moveTo((-half, bottom + middle + thickness))
    wave_edge(1, middle + thickness)
    wave.lineTo((half, bottom + middle))
    wave_edge(-1, middle)
    wave.closePath()
    marks['uni0303'] = wave.glyph()

    # The short neck joins the bowl. The hook turns right and opens on the left.
    hook_outline = TTGlyphPen(None)
    hook = ReverseContourPen(hook_outline) if reverse_cedilla else hook_outline
    width = round(13 + stem * .24)
    neck = round(width * .55)
    hook.moveTo((-neck, 8))
    hook.lineTo((neck, 8))
    hook.lineTo((neck - 8, -28))
    hook.qCurveTo((68, -29), (68, -76))
    hook.qCurveTo((68, -138), (-21, -138))
    hook.qCurveTo((-53, -138), (-76, -124))
    hook.lineTo((-65, -124 + width * .72))
    hook.qCurveTo((-47, -138 + width), (-21, -138 + width))
    hook.qCurveTo((68 - width, -138 + width), (68 - width, -76))
    hook.qCurveTo((68 - width, -35 - width), (-26, -35 - width))
    hook.lineTo((-neck - 11, -43))
    hook.closePath()
    marks[CEDILLA] = hook_outline.glyph()
    return marks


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


def strengthen_light_tittle(glyph, stem, body_top):
    # In Thin the inset used to generate the family leaves a 37-unit dot.
    # Keep its horizontal centre and original top alignment across light weights.
    indices = [i for i, (_, y) in enumerate(glyph.coordinates) if y > body_top]
    points = [glyph.coordinates[i] for i in indices]
    left, right = min(x for x, y in points), max(x for x, y in points)
    bottom, top = min(y for x, y in points), max(y for x, y in points)
    cx = (left + right) / 2
    sx = max(1, (69 + stem * .36) / (right - left))
    sy = max(1, (53 + stem * .38) / (top - bottom))
    for i, (x, y) in zip(indices, points):
        glyph.coordinates[i] = round(cx + (x - cx) * sx), round(top + (y - top) * sy)


def top_anchor(glyf, name, extra_gap, ceiling):
    glyph = glyf[name]
    x = (glyph.xMin + glyph.xMax) / 2
    if name in ('a', 'i', 'j', 'i.dotless', 'j.dotless', 'l'):
        # The foot of a/l and the tail of j extend beyond the shoulder or stem.
        top = [x for x, y in glyph.coordinates if y == glyph.yMax]
        x = (min(top) + max(top)) / 2
    gap = 32 if glyph.yMax >= 640 else 40
    return round(x), min(glyph.yMax + gap + extra_gap, ceiling)


def add_diacritics(font):
    """Install marks/composites and return mark positioning to compile alongside kerning."""
    glyf = font['glyf']
    metrics = font['hmtx']
    stem = glyf['I'].xMax - glyf['I'].xMin

    def add(name, glyph, advance):
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        metrics[name] = advance, glyph.xMin

    glyph_set = font.getGlyphSet()
    # At the join, the cedilla must wind in the same direction as the body.
    body_area = AreaPen(glyph_set)
    glyph_set['c'].draw(body_area)
    for name, glyph in make_marks(stem, reverse_cedilla=body_area.value > 0).items():
        add(name, glyph, 0)
    for letter in 'ij':
        advance = metrics[letter][0]
        body = remove_dot(glyph_set[letter])
        add(letter + '.dotless', body, advance)
        if stem < 86:
            strengthen_light_tittle(glyf[letter], stem, body.yMax)
            add(letter, glyf[letter], advance)

    bases = [*ascii_letters, 'i.dotless', 'j.dotless', 'M.low', 'M.science']
    # Separate the heavier accents from their base at small text sizes. On high
    # ascenders leave room for the entire ring or tilde in default line metrics.
    extra_gap = round(6 + stem * .115)
    tallest_mark = max(glyf[name].yMax for name in TOP_MARKS) - MARK_ORIGIN_Y
    ceiling = font['OS/2'].usWinAscent - tallest_mark
    anchors = {name: top_anchor(glyf, name, extra_gap, ceiling) for name in bases}
    # Give the horizontal bar a little more air over the shoulder of lowercase a.
    macron_y = {name: y + (24 if name == 'a' else 0) for name, (_, y) in anchors.items()}
    below = {}
    for name in ('C', 'c'):
        body = glyf[name]
        lowest = [x for (x, y), flag in zip(body.coordinates, body.flags)
                  if flag & 1 and y == body.yMin]
        below[name] = (round((min(lowest) + max(lowest)) / 2), body.yMin)

    for name, base, accent in ACCENTS.values():
        body = 'i.dotless' if base == 'i' else base
        if accent == CEDILLA:
            x, dy = below[base]
        else:
            x, y = anchors[body]
            if accent == MACRON:
                y = macron_y[body]
            dy = y - MARK_ORIGIN_Y
        pen = TTGlyphPen(glyf)
        pen.addComponent(body, (1, 0, 0, 1, 0, 0))
        pen.addComponent(accent, (1, 0, 0, 1, x, dy))
        composite = pen.glyph()
        if accent == CEDILLA:
            composite.components[0].flags |= OVERLAP_COMPOUND
        add(name, composite, metrics[base][0])

    font.setGlyphOrder(list(glyf.glyphOrder))
    codepoints = {ord(char): name for char, (name, _, _) in ACCENTS.items()}
    codepoints.update({int(name[3:], 16): name for name in MARK_NAMES})
    codepoints[0x212B] = 'Aring'
    for subtable in font['cmap'].tables:
        if subtable.isUnicode():
            subtable.cmap.update(codepoints)

    other_top = ' '.join(mark for mark in TOP_MARKS if mark != MACRON)
    feature = [f"markClass [{other_top}] <anchor 0 {MARK_ORIGIN_Y}> @TopAccent;",
               f"markClass {MACRON} <anchor 0 {MARK_ORIGIN_Y}> @Macron;",
               f"markClass {CEDILLA} <anchor 0 0> @Cedilla;",
               'feature mark {']
    for name, (x, y) in anchors.items():
        rule = (f'    pos base {name} <anchor {x} {y}> mark @TopAccent'
                f' <anchor {x} {macron_y[name]}> mark @Macron')
        if name in below:
            bx, by = below[name]
            rule += f' <anchor {bx} {by}> mark @Cedilla'
        feature.append(rule + ';')
    feature.append('} mark;')
    return '\n'.join(feature)
