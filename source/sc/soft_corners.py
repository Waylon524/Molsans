"""Round convex stroke bends in Source Han Sans SC while retaining flat caps."""

from math import atan2, hypot, tan

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import replayRecording


def _long_rail(length, direction, start, end):
    # At Regular weight the cross-cut faces of strokes are typically 60–95
    # units wide. A shorter straight side can still be a rail if a neighbouring
    # Bézier handle continues it (e.g. the descending stroke of 永).
    if length >= 120:
        return True
    vx, vy = end[0] - start[0], end[1] - start[1]
    extension = direction[0] * vx + direction[1] * vy
    return length >= 55 and extension >= 120 - length and extension >= 0.94 * hypot(vx, vy)


def _round_join(segments, i):
    previous = segments[i - 1][1]
    vertex = previous[-1]
    before = segments[i - 2][1][-1]
    after = segments[i][1][-1]
    dx, dy = vertex[0] - before[0], vertex[1] - before[1]
    ex, ey = after[0] - vertex[0], after[1] - vertex[1]
    incoming, outgoing = hypot(dx, dy), hypot(ex, ey)
    if min(incoming, outgoing) < 55:
        return None
    ux, uy = dx / incoming, dy / incoming
    vx, vy = ex / outgoing, ey / outgoing
    cross, dot = ux * vy - uy * vx, ux * vx + uy * vy
    # In the donor's CFF winding, a left turn is convex. Treat moderate
    # oblique bends as well as right angles; keep sharp diagonal tips intact.
    if cross <= 0 or abs(dot) > 0.55:
        return None
    preceding = segments[i - 2][1]
    preceding_control = preceding[-2] if len(preceding) > 1 else segments[i - 3][1][-1]
    following_control = segments[(i + 1) % len(segments)][1][0]
    if not (_long_rail(incoming, (ux, uy), preceding_control, before)
            and _long_rail(outgoing, (vx, vy), after, following_control)):
        return None

    # Fillet the two rail edges with a circular arc tangent to both. On short
    # edges separate neighbouring fillets even when both corners qualify.
    angle = atan2(cross, dot)
    tangent = tan(angle / 2)
    trim = min(40 * tangent, min(incoming, outgoing) * 0.4)
    handle = (4 / 3) * (trim / tangent) * tan(angle / 4)
    x, y = vertex
    entry = x - ux * trim, y - uy * trim
    exit_point = x + vx * trim, y + vy * trim
    first = entry[0] + ux * handle, entry[1] + uy * handle
    second = exit_point[0] - vx * handle, exit_point[1] - vy * handle
    return entry, (first, second, exit_point)


def _draw_contour(contour, pen):
    # CFF sometimes closes the final line implicitly and sometimes finishes
    # an explicit curve at the move point. Treat both as cyclic outlines.
    start = contour[0][1][0]
    segments = list(contour[1:-1])
    if not segments or any(op not in ('lineTo', 'curveTo') for op, _ in segments):
        replayRecording(contour, pen)
        return
    if segments[-1][1][-1] != start:
        segments.append(('lineTo', (start,)))
    if len(segments) < 3:
        replayRecording(contour, pen)
        return
    corners = {}
    for i, (op, _) in enumerate(segments):
        if op == segments[i - 1][0] == 'lineTo':
            arc = _round_join(segments, i)
            if arc:
                corners[i] = arc
    if corners:
        area = AreaPen()
        replayRecording(contour, area)
        if area.value <= 0:  # Keep the counter contours untouched.
            corners.clear()
    if not corners:
        replayRecording(contour, pen)
        return

    if 0 in corners:
        _, controls = corners[0]
        start = controls[-1]
    pen.moveTo(start)
    for i, (op, points) in enumerate(segments):
        corner = corners.get((i + 1) % len(segments))
        if corner:
            entry, controls = corner
            pen.lineTo(entry)
            pen.curveTo(*controls)
        else:
            getattr(pen, op)(*points)
    pen.closePath()


def round_joins(recording, outpen):
    """Round exposed line-to-line bends, with a nominal radius of 40 at 1000 UPM."""
    contour = []
    for op, points in recording.value:
        if op == 'moveTo':
            replayRecording(contour, outpen)
            contour = [(op, points)]
        elif contour:
            contour.append((op, points))
            if op == 'closePath':
                _draw_contour(contour, outpen)
                contour = []
            elif op == 'endPath':
                replayRecording(contour, outpen)
                contour = []
        else:
            getattr(outpen, op)(*points)
    replayRecording(contour, outpen)
