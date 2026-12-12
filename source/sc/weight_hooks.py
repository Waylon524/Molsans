"""Carry the approved Regular hook terminals across compatible Source Han masters."""
from dataclasses import dataclass
from math import dist

from fontTools.pens.recordingPen import RecordingPen

from diagonal_folds import _ring
from hook_detection import Hook, find_hooks
from hook_style import _crowded_tip, _hook_points, _lift_free_tip
from source_han import adapted_glyphs


@dataclass(frozen=True)
class Terminal:
    contour: int
    face: int
    tip_only: bool
    crowded: bool
    stem_room: float


def stroke_rings(source):
    rec = RecordingPen()
    source.draw(rec)
    rings = []
    start = 0
    for i, (op, _) in enumerate(rec.value):
        if op == "closePath":
            ring = _ring(rec.value[start:i + 1])
            # CFF2 blend rounding can leave a sub-unit implicit closing line.
            if len(ring) > 1 and len(ring[-1]) == 2 and dist(*ring[-1]) < .001:
                ring.pop()
                ring[-1] = (*ring[-1][:-1], ring[0][0])
            rings.append(ring)
            start = i + 1
    return rings


def hook_map(regular, variable, chars):
    """Identify the same cut face in the overlapping variable source by both endpoints."""
    base, _ = adapted_glyphs(regular, {}, characters=chars, smooth_outer_folds=False)
    master = variable.getGlyphSet(location={"wght": 400})
    cmap = variable.getBestCmap()
    mapped = {}
    for char, glyph in base.items():
        hooks = find_hooks(glyph)
        if not hooks:
            continue
        rings = stroke_rings(master[cmap[ord(char)]])
        faces = [(i, j, s) for i, ring in enumerate(rings) for j, s in enumerate(ring)
                 if len(s) == 4 and s[-1][1] < s[0][1]]
        terminals = []
        for h in hooks:
            offset = glyph.endPtsOfContours[h.contour - 1] + 1 if h.contour else 0
            upper, lower = (glyph.coordinates[offset + k] for k in (h.face_end, h.face_start))
            # Remove the 97% fit and baseline shift of the approved Regular.
            ends = [((x - 15) / .97, (y + 8.6) / .97) for x, y in (upper, lower)]
            error, ci, j = min((dist(s[0], ends[0]) + dist(s[-1], ends[1]), ci, j)
                               for ci, j, s in faces)
            if error > 5:
                raise ValueError(f"Cannot transfer the Regular hook in {char}")
            left = glyph.coordinates[offset + h.end][0]
            crowded = _crowded_tip(glyph, h, left) is not None
            terminals.append(Terminal(ci, j, h.tip_only, crowded, (h.cap_y - h.bottom) / .97))
        mapped[char] = terminals
    return mapped


def _draw_segments(pen, segments):
    pen.moveTo(segments[0][0])
    for s in segments:
        (pen.curveTo if len(s) == 4 else pen.lineTo)(*s[1:])
    pen.closePath()


def _quad_as_cubic(a, b, c):
    return (a, tuple((x + 2 * y) / 3 for x, y in zip(a, b)),
            tuple((x + 2 * y) / 3 for x, y in zip(c, b)), c)


def _reshape(ring, terminal):
    # Start two curves before the cut, on the inside of the descending shaft.
    j = (terminal.face - 2) % len(ring)
    chain = ring[j:] + ring[:j]
    if len(chain) < 7 or any(len(segment) != 4 for segment in chain[:5]):
        raise ValueError("The variable source lost the five compatible hook curves")
    inside, outside = chain[0][0], chain[4][-1]
    upper, lower = chain[2][0], chain[2][-1]
    tip_x, bottom = upper[0], lower[1]
    room = upper[1] - bottom if terminal.crowded else None
    width = outside[0] - inside[0]
    cap = min(chain[-1][0][1], chain[5][-1][1], bottom + terminal.stem_room)
    if (terminal.tip_only or min(width, inside[0] - tip_x) < 2
            or cap <= max(inside[1], outside[1])):
        # In a fused elbow only the free terminal can move. Preserve its actual
        # cubic rails; the two new tip endpoints are joined by a straight cut.
        rim = [*reversed(chain[3]), *reversed(chain[2][:-1]), *reversed(chain[1][:-1])]
        h = Hook(0, 0, 9, bottom, tip_x, cap, 3, 6, upper[1] - bottom, True)
        pts = _lift_free_tip(rim, [1] * len(rim), h, room)
        p = [(x, y) for x, y, _ in reversed(pts)]
        inner = (chain[1][0], p[1], p[2], p[3])
        outer = (p[4], p[5], p[6], chain[3][-1])
        return [chain[0], inner, (inner[-1], outer[0]), outer, *chain[4:]]
    points = [chain[5][-1], outside, inside, chain[-1][0]]
    h = Hook(0, 1, 2, bottom, tip_x, cap, 0, 0, width)
    shape = list(reversed(_hook_points(points, h, room)))
    blend = []
    p = shape[0][:2]
    control = None
    for x, y, on_curve in shape[1:]:
        if not on_curve:
            control = (x, y)
            continue
        q = (x, y)
        blend.append(_quad_as_cubic(p, control, q) if control else (p, q))
        p, control = q, None
    # The new shoulders slide along the original upright rails.
    outer_rail = (blend[-1][-1], *chain[5][1:])
    inner_rail = (*chain[-1][:-1], blend[0][0])
    return [*blend, outer_rail, *chain[6:-1], inner_rail]


def open_counters(rings, char, strength):
    """Adjust individual strokes of the pinned 2.005R masters before union."""
    def fit(index, *, xscale=1, centre=500, bottom=None, top=None, dx=0):
        ring = rings[index]
        ys = [s[0][1] for s in ring]
        lo, hi = min(ys), max(ys)
        start = lo if bottom is None else bottom
        end = hi if top is None else top
        def move(x, y):
            return (centre + (x-centre)*xscale + dx, start + (y-lo)*(end-start)/(hi-lo))
        rings[index] = [tuple(move(*point) for point in s) for s in ring]

    if char == "图":
        # Keep the enclosure fixed. Bring 冬 inside its four sides and
        # leave space above and below each of the two diagonal dots.
        assert len(rings) == 8
        def inset(y):
            return 380 + (y-380)*(1-.11*strength)
        for i in range(2, 8):
            ys = [s[0][1] for s in rings[i]]
            dx = 0
            lo, hi = inset(min(ys)), inset(max(ys))
            if i == 2:
                lo -= strength
                hi -= 32*strength
                dx = 14*strength
            if i == 7:
                hi -= 9*strength
            fit(i, xscale=1-.14*strength, bottom=lo, top=hi, dx=dx)
    elif char == "酶":
        # The 母 dots are separate strokes in the variable source. Free
        # space on the inside of the three rails before fitting each dot.
        assert len(rings) == 17
        def low(i):
            return min(s[0][1] for s in rings[i])
        def high(i):
            return max(s[0][1] for s in rings[i])
        # Shorten the left end of the top slant where it meets 酉.
        fit(5, xscale=1-.145*strength, centre=660)
        fit(0, bottom=low(0)+14*strength)
        fit(1, top=high(1)-12*strength)
        fit(3, bottom=low(3)+9*strength, top=high(3)-9*strength)
        for i, upper, lower in [(6,0,3), (7,3,1)]:
            fit(i, xscale=1-.12*strength, centre=700,
                bottom=high(lower)+17, top=low(upper)-17)


def draw_weighted_strokes(source, terminals, pen, char, weight):
    dense = char in ("图", "酶") and weight >= 600
    if not terminals and not dense:
        source.draw(pen)
        return
    rings = stroke_rings(source)
    if dense:
        open_counters(rings, char, (weight-500)/400)
    for terminal in terminals or ():
        rings[terminal.contour] = _reshape(rings[terminal.contour], terminal)
    for ring in rings:
        _draw_segments(pen, ring)
