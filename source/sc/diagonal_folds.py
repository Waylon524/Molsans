"""Blend the exposed turn between the upper rail and the return stroke of a Han fold."""
from math import acos, ceil, cos, hypot, pi, sin, tan

from fontTools.misc.bezierTools import splitCubicAtT
from fontTools.pens.recordingPen import replayRecording


def _unit(a, b):
    x, y = b[0] - a[0], b[1] - a[1]
    length = hypot(x, y)
    return (x / length, y / length) if length else (0, 0)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def _project(a, b, direction):
    return (b[0] - a[0]) * direction[0] + (b[1] - a[1]) * direction[1]


def _end_direction(segment):
    # A repeated end handle is common where the source divides a long rail.
    end = segment[-1]
    return next((_unit(p, end) for p in reversed(segment[:-1]) if p != end), (0, 0))


def _start_direction(segment):
    return next((_unit(segment[0], p) for p in segment[1:] if p != segment[0]), (0, 0))


def _point_tangent(s, t):
    if len(s) == 2:
        a, b = s
        return ((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), _unit(a, b))
    # de Casteljau gives both the point and its tangent at the splice.
    prefix = splitCubicAtT(*s, t)[0]
    return prefix[-1], _unit(prefix[-2], prefix[-1])


def _ring(contour):
    start = contour[0][1][0]
    segments = []
    p = start
    for op, points in contour[1:-1]:
        if op not in ("lineTo", "curveTo"):
            return []
        segments.append((p, *points))
        p = points[-1]
    if p != start:
        segments.append((p, start))
    return segments


def _bevel(segments, k, normal):
    """Find the oblique face followed by the donor's small raised lip."""
    n = len(segments)
    rail_start = segments[k][0]
    ridge = 0
    for back in range(1, min(8, n)):
        j = (k - back) % n
        cut = segments[j]
        if len(cut) != 2:
            break
        r, s = cut
        ridge = max(ridge, _project(rail_start, s, normal))
        face = r[0] - s[0], s[1] - r[1]
        lip_dx = s[0] - rail_start[0]
        if (17 <= face[0] <= 106 and 0 <= face[1] <= 80
                and 1 <= ridge <= 22 and 3 <= lip_dx <= 62):
            return j, hypot(*face)
        # Any preceding part of the lip must be short and close to the top.
        if hypot(r[0] - s[0], r[1] - s[1]) > 38 or abs(_project(rail_start, r, normal)) > 24:
            break
    return None


def _inner_width(vertex, rail, x_axis, normal, direction, inner_rails):
    """An unmarked sharp corner needs a parallel return on the inside of the stroke."""
    for a, b, return_direction in inner_rails:
        thickness = _project(b, rail[0], normal)
        setback = _project(b, vertex, x_axis)
        if not (35 <= thickness <= 104 and .45 * thickness < setback < 3.9 * thickness):
            continue
        if _dot(_unit(a, b), x_axis) < .985 or _dot(return_direction, direction) > -.91:
            continue
        return thickness
    return None


def _bounds(s):
    xs, ys = zip(*s)
    return min(xs), min(ys), max(xs), max(ys)


def _near_bounds(a, b, gap):
    return (a[0] <= b[2] + gap and b[0] <= a[2] + gap
            and a[1] <= b[3] + gap and b[1] <= a[3] + gap)


def _point_line_distance(p, a, b):
    unit = _unit(a, b)
    along = min(_project(a, b, unit), max(0, _project(a, p, unit)))
    return hypot(p[0] - a[0] - unit[0] * along, p[1] - a[1] - unit[1] * along)


def _chords(s):
    if len(s) == 2 or all(_point_line_distance(p, s[0], s[-1]) < .2 for p in s[1:-1]):
        yield s[0], s[-1]
    else:
        for half in splitCubicAtT(*s, .5):
            yield from _chords(half)


def _cross(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _near_stroke(s, other):
    # Three donor units include quadratic conversion and integer-grid rounding.
    for a, b in _chords(s):
        ab = _bounds((a, b))
        for c, d in _chords(other):
            if not _near_bounds(ab, _bounds((c, d)), 3):
                continue
            if (_cross(a, b, c) * _cross(a, b, d) < 0
                    and _cross(c, d, a) * _cross(c, d, b) < 0):
                return True
            if min(_point_line_distance(a, c, d), _point_line_distance(b, c, d),
                   _point_line_distance(c, a, b), _point_line_distance(d, a, b)) <= 3:
                return True
    return False


def _touches_neighbour(original, proposed, neighbours):
    for segment in (*original, *proposed):
        box = _bounds(segment)
        for other, other_box in neighbours:
            if _near_bounds(box, other_box, 3) and _near_stroke(segment, other):
                return True
    return False


def _splice(segments, incoming, k, x_axis, normal, radius, outlines):
    # Choose the point on the actual incoming Bézier whose normal reaches
    # a circle tangent to the top rail. Both joins are tangent by construction.
    def radius_at(p, u):
        return _project(p, rail[0], normal) / max(1e-9, 1 + _dot(u, x_axis))

    rail = segments[k]
    for step in range(min(4, len(segments))):
        j = (incoming - step) % len(segments)
        s = segments[j]
        u0, u1 = _start_direction(s), _end_direction(s)
        if _dot(u1, normal) < .14:
            return None
        r0, r1 = radius_at(s[0], u0), radius_at(s[-1], u1)
        if r1 >= radius:
            radius = r1 + 1
        if r0 < radius:
            prior = segments[(j - 1) % len(segments)]
            if _dot(_end_direction(prior), u0) >= .84 and step < 3:
                continue
            radius = .93 * r0
        if radius < 7 or radius <= r1:
            return None
        lo, hi = 0., 1.
        for _ in range(16):
            t = (lo + hi) / 2
            p, u = _point_tangent(s, t)
            if radius_at(p, u) > radius:
                lo = t
            else:
                hi = t
        p, u = _point_tangent(s, t)
        if _dot(u, normal) < .14:
            return None
        radius = radius_at(p, u)
        centre = p[0] - radius * u[1], p[1] + radius * u[0]
        q = centre[0] + radius * normal[0], centre[1] + radius * normal[1]
        if _project(rail[1], q, x_axis) < 4:
            return None
        if len(s) == 2:
            result = [("lineTo", (p,))]
        else:
            result = [("curveTo", splitCubicAtT(*s, t)[0][1:])]
        angle = acos(max(-1., min(1., -_dot(u, x_axis))))
        pieces = ceil(angle / (pi / 2))
        theta = angle / pieces
        handle = 4 * radius * tan(theta / 4) / 3
        for part in range(pieces):
            v = (u[0] * cos(theta) - u[1] * sin(theta),
                 u[0] * sin(theta) + u[1] * cos(theta))
            end = ((centre[0] + radius * v[1], centre[1] - radius * v[0])
                   if part + 1 < pieces else q)
            result.append(("curveTo", ((p[0] + handle * u[0], p[1] + handle * u[1]),
                                       (end[0] - handle * v[0], end[1] - handle * v[1]), end)))
            p, u = end, v
        if outlines:
            # Check only the part being altered, against other components and
            # remote edges of this same contour (a self-contact in 瀚).
            tail = (result[0][1][-1], s[-1]) if len(s) == 2 else splitCubicAtT(*s, t)[1]
            span = (k - j) % len(segments)
            original = [tail, *(segments[(j + i) % len(segments)] for i in range(1, span)),
                        (rail[0], q)]
            pa = result[0][1][-1]
            proposed = []
            for _, controls in result[1:]:
                proposed.append((pa, *controls))
                pa = controls[-1]
            neighbours = [(other, box) for ring, i, other, box in outlines
                          if ring is not segments or (i - j + 1) % len(segments) > span + 2]
            if _touches_neighbour(original, proposed, neighbours):
                return None
        result.append(("lineTo", (rail[1],)))
        return j, result
    return None


def _approach_length(segments, index, direction):
    """Available incoming rail measured toward the corner, past harmless splits."""
    corner = segments[index][-1]
    reach = 0
    for step in range(min(5, len(segments))):
        seg = segments[(index - step) % len(segments)]
        if _dot(_end_direction(seg), direction) < .87:
            break
        reach = _project(seg[0], corner, direction)
        if reach >= 110:
            break
    return reach


def _interrupted_rail(segments, incoming, direction, width, reach):
    # In 敬 the opposite side of 攵 cuts into 勹 less than one stem below
    # the turn. The source retains two aligned pieces of the upright at the
    # junction. A single short edge across an isolated stem is its flat end.
    stem = segments[incoming]
    lead = segments[(incoming - 1) % len(segments)]
    branch = segments[(incoming - 2) % len(segments)]
    return (len(stem) == 4 and len(lead) == 2 and len(branch) == 4
            and reach >= .85 * width
            and _dot(_end_direction(lead), direction) >= .98
            and _dot(_end_direction(branch), direction) <= -.62)


def _fold(segments, k, inner_rails, outlines=None):
    rail = segments[k]
    if len(rail) != 2:
        return None
    dx, dy = rail[0][0] - rail[1][0], rail[0][1] - rail[1][1]
    if dx < 33 or abs(dy) > .52 * dx:
        return None
    x_axis = _unit(rail[1], rail[0])
    normal = -x_axis[1], x_axis[0]
    face = _bevel(segments, k, normal)
    if face:
        bevel_index, face_length = face
        incoming = (bevel_index - 1) % len(segments)
        s = segments[incoming]
        u = _end_direction(s)
        if _dot(u, normal) < .23 or _dot(u, x_axis) < -.45:
            # A neighbouring stroke joins the tip in 教 and similar crowded
            # forms. Leave the junction and blend just the exposed bevel.
            incoming = bevel_index
        radius = min(41, max(23, .66 * face_length))
    else:
        incoming = (k - 1) % len(segments)
        s = segments[incoming]
        u = _end_direction(s)
        if _dot(u, normal) < .34 or _dot(u, x_axis) < -.32:
            return None
        # A plain sharp return can be a Bézier or an oblique rail (乃, 习).
        # Long rectangular line/line joins already use the normal corner pass.
        if (len(s) == 2 and abs(_dot(u, x_axis)) < .48 and dx > 120
                and _project(s[0], s[1], u) > 120):
            return None
        width = _inner_width(s[-1], rail, x_axis, normal, u, inner_rails)
        if width is None:
            return None
        reach = _approach_length(segments, incoming, u)
        if reach < 110 and not _interrupted_rail(segments, incoming, u, width, reach):
            return None
        following = segments[(k + 1) % len(segments)]
        if dx < 110:
            more_rail = (_dot(_start_direction(following), x_axis) < -.995 and
                         _project(following[-1], rail[0], x_axis) >= 110)
            enters_branch = _dot(_start_direction(following), normal) > .35
            if not more_rail and not (enters_branch and dx >= width):
                return None
        radius = min(41, width / 2)
    for factor in (1., .7, .45, .28):
        blend = _splice(segments, incoming, k, x_axis, normal, radius * factor, outlines)
        if blend:
            return blend
    if face and incoming != bevel_index:
        # The tip itself touches a neighbour in 陬 and 檫. Keep its exact
        # contact and round the exposed shoulder on its upper side.
        return _splice(segments, bevel_index, k, x_axis, normal, radius, outlines)
    return None


def _inner_rails(rings):
    rails = []
    for ring in rings:
        for k, s in enumerate(ring):
            if len(s) != 2:
                continue
            a, b = s
            dx, dy = b[0] - a[0], b[1] - a[1]
            if dx >= 27 and abs(dy) <= .52 * dx:
                rails.append((a, b, _start_direction(ring[(k + 1) % len(ring)])))
    return rails


def smooth_folds(recording, pen):
    """Replay the outline, returning the number of rounded exposed folds."""
    contours, contour = [], []
    for op, points in recording.value:
        contour.append((op, points))
        if op in ("closePath", "endPath"):
            contours.append(contour)
            contour = []
    if contour:
        contours.append(contour)
    rings = [_ring(c) if c[0][0] == "moveTo" and c[-1][0] == "closePath" else []
             for c in contours]
    inner_rails = _inner_rails(rings)
    outlines = [(ring, i, s, _bounds(s)) for ring in rings for i, s in enumerate(ring)]
    total = 0
    for original, ring in zip(contours, rings):
        replacements, used = {}, set()
        seam = 0
        for k in range(len(ring)):
            replacement = _fold(ring, k, inner_rails, outlines)
            if replacement is None:
                continue
            start, drawing = replacement
            span = {(start + i) % len(ring) for i in range((k - start) % len(ring) + 1)}
            if span & used:
                continue
            used.update(span)
            replacements[start] = k, drawing
            if k < start:
                seam = start
        if not replacements:
            replayRecording(original, pen)
            continue
        total += len(replacements)
        pen.moveTo(ring[seam][0])
        k = seam
        while True:
            if k in replacements:
                end, drawing = replacements[k]
                replayRecording(drawing, pen)
                k = end
            else:
                s = ring[k]
                (pen.lineTo if len(s) == 2 else pen.curveTo)(*s[1:])
            k = (k + 1) % len(ring)
            if k == seam:
                break
        pen.closePath()
    return total
