"""Draw the lifted 子 hook on the lower end of a confirmed vertical stroke."""

from array import array
from collections import defaultdict
from copy import deepcopy
from math import hypot

from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from hook_detection import find_hooks


def _crowded_tip(glyph, hook, left):
    """Look for another stroke just over the original return, e.g. the dot in 属."""
    bottom, start = hook.bottom, 0
    tip_y = glyph.coordinates[(glyph.endPtsOfContours[hook.contour - 1] + 1 if hook.contour else 0)
                              + hook.face_end][1]
    xmin, xmax = hook.tip, left - .15 * hook.width
    ymin, ymax = tip_y - .20 * hook.width, tip_y + .45 * hook.width
    for k, end in enumerate(glyph.endPtsOfContours):
        ring = glyph.coordinates[start:end + 1]
        start = end + 1
        prev = ring[-1]
        for i, point in enumerate(ring):
            own_span = (k == hook.contour and
                        (i - hook.start - 1) % len(ring) < (hook.end - hook.start) % len(ring))
            if (not own_span and max(prev[0], point[0]) >= xmin and min(prev[0], point[0]) <= xmax
                    and max(prev[1], point[1]) >= ymin and min(prev[1], point[1]) <= ymax):
                return tip_y - bottom
            prev = point
    return None


def _lift_free_tip(contour, original_flags, hook, headroom):
    """Keep a fused shoulder fixed and lift only its projecting short return."""
    count = len(contour)
    first = (hook.face_start - hook.start) % count
    last = (hook.face_end - hook.start) % count
    indices = [(hook.start + i) % count for i in range((hook.end - hook.start) % count + 1)]
    outer_x, outer_y = contour[hook.face_start]
    inner_x, inner_y = contour[hook.face_end]
    outer_root = contour[hook.start][0]
    inner_root = contour[hook.end][0]
    reach = min(outer_root - outer_x, inner_root - inner_x)
    if reach <= 0:
        raise ValueError("Fused hook needs a projecting terminal.")
    rise = min(.29 * hook.width, .22 * reach)
    target_x = outer_x + min(.08 * hook.width, .10 * reach)
    # In 禽 and 阗 the cap is wider than the exposed inside shelf. Keep the
    # lower tip at the original left limit so its flat cut clears that junction.
    if target_x >= inner_root - .20 * (inner_root - inner_x):
        target_x = inner_x
    # Keep the local thickness of this terminal, even in compressed components.
    thickness = min(.91 * hook.width, inner_y - outer_y)
    slope = 2 * rise / (outer_root - target_x)
    room = inner_root - .20 * (inner_root - inner_x) - target_x
    slope = min(slope, max(0, room / thickness))
    target_y = outer_y + slope * (outer_root - target_x) / 2
    height = thickness / hypot(1, slope)
    if headroom is not None:
        height = min(height, hook.bottom + headroom - target_y)
    inside_x, inside_y = target_x + height * slope, target_y + height

    drawing = []
    for i, index in enumerate(indices):
        if first < i < last:
            continue  # The two new endpoints form one flat cut.
        x, y = contour[index]
        if i <= first:
            t = (outer_root - x) / (outer_root - outer_x)
            dx, dy = target_x - outer_x, target_y - outer_y
        else:
            t = (inner_root - x) / (inner_root - inner_x)
            dx, dy = inside_x - inner_x, inside_y - inner_y
        t = min(1, max(0, t))
        # Compress the horizontal reach monotonically so a control point in
        # a short inside lip cannot fold back across its newly raised face.
        reach_x = outer_root - outer_x if i <= first else inner_root - inner_x
        power = min(2, .90 * reach_x / dx) if dx > 0 else 2
        drawing.append((round(x + t ** power * dx), round(y + t*t * dy), original_flags[index]))
    return drawing


def _hook_points(contour, hook, headroom):
    count = len(contour)
    right, start_y = contour[hook.start]
    left, end_y = contour[hook.end]
    entry = contour[(hook.start - 1) % count]
    exit_point = contour[(hook.end + 1) % count]
    outer_slope = (entry[0] - right) / (entry[1] - start_y)
    inner_slope = (exit_point[0] - left) / (exit_point[1] - end_y)
    shear = (outer_slope + inner_slope) / 2

    bottom = hook.bottom
    width = right - left
    # Keep the descending stroke below the first junction on either side.
    ry = min(1.53 * width, hook.cap_y - bottom - 1)
    cy = bottom + ry
    right += outer_slope * (cy - start_y)
    left += inner_slope * (cy - end_y)
    width = right - left
    # Work in a vertical frame, then restore the original lean of the stem.
    tip_limit = hook.tip + shear * ry
    reach = right - tip_limit
    tuck = min(.15 * reach, .30 * (reach - width))
    tip = tip_limit + tuck
    # In very narrow components share the available reach between the turn
    # and the lifted terminal. Both must run left of the upright's inner edge.
    rx = min(1.53 * width, width + .52 * (left - tip))
    cx = right - rx
    run = cx - tip
    if min(width, ry, run, rx - width) <= 0:
        raise ValueError("A vertical hook needs a clear stem and space to return.")

    thickness = min(.91 * width, .83 * ry)
    handle = .48 * run
    last_dx = run - handle
    rise = min(.33 * width, .33 * run, .65 * run * last_dx / thickness)
    norm = hypot(last_dx, rise)
    if headroom is not None:
        thickness = min(thickness, headroom, (headroom - rise) * norm / last_dx)
    # The terminal has two on-curve points forming one flat cut.
    end_x = tip + thickness * rise / norm
    end_y = bottom + rise + thickness * last_dx / norm
    inside_bottom = bottom + thickness
    inner_rx = rx - width
    inner_ry = cy - inside_bottom
    # Two tangent quadratic arcs per quarter turn, using tan(pi/8) and cos(pi/4).
    tangent = .4142135624
    diagonal = .7071067812
    drawing = [
        (right, cy, 1),
        (right, cy - tangent * ry, 0),
        (cx + diagonal * rx, cy - diagonal * ry, 1),
        (cx + tangent * rx, bottom, 0),
        (cx, bottom, 1),
        (cx - handle, bottom, 0),
        (tip, bottom + rise, 1),
        (end_x, end_y, 1),
        (end_x + (end_y - inside_bottom) * last_dx / rise, inside_bottom, 0),
        (cx, inside_bottom, 1),
        (cx + tangent * inner_rx, inside_bottom, 0),
        (cx + diagonal * inner_rx, cy - diagonal * inner_ry, 1),
        (left, cy - tangent * inner_ry, 0),
        (left, cy, 1),
    ]
    return [(round(x + shear * (y - cy)), round(y), on) for x, y, on in drawing]


def lift_hooks(glyph, hooks, *, spacing_reference=None):
    """Replace contour spans indexed by find_hooks, leaving the input untouched."""
    if not hooks:
        return glyph
    # The approved hook thickness depends on the room above its tip. Measure
    # it on the original rails, independently of how an adjacent fold is split.
    reference_room = {}
    if spacing_reference is not None:
        for h in find_hooks(spacing_reference):
            offset = spacing_reference.endPtsOfContours[h.contour - 1] + 1 if h.contour else 0
            left = spacing_reference.coordinates[offset + h.end][0]
            reference_room[h.contour, h.tip, h.bottom] = _crowded_tip(spacing_reference, h, left)
    by_contour = defaultdict(list)
    for hook in hooks:
        by_contour[hook.contour].append(hook)

    coords, flags, endpoints = [], array("B"), []
    start = 0
    for index, end in enumerate(glyph.endPtsOfContours):
        contour = glyph.coordinates[start:end + 1]
        original_flags = glyph.flags[start:end + 1]
        spans = by_contour[index]
        # A cyclic hook may straddle the glyph's chosen move point. Put the
        # seam at that hook's entry so every replacement is one linear splice.
        seam = next((h.start for h in spans if h.end < h.start), 0)
        rotated = contour[seam:] + contour[:seam]
        rotated_flags = original_flags[seam:] + original_flags[:seam]
        count = len(contour)
        cursor = 0
        for hook in sorted(spans, key=lambda h: (h.start - seam) % count):
            first = (hook.start - seam) % count
            last = (hook.end - seam) % count
            if first < cursor or last < first:
                raise ValueError("Vertical hook spans overlap.")
            coords.extend(rotated[cursor:first])
            flags.extend(rotated_flags[cursor:first])
            headroom = (reference_room[hook.contour, hook.tip, hook.bottom] if spacing_reference is not None
                        else _crowded_tip(glyph, hook, contour[hook.end][0]))
            drawing = (_lift_free_tip(contour, original_flags, hook, headroom) if hook.tip_only
                       else _hook_points(contour, hook, headroom))
            for x, y, on in drawing:
                coords.append((x, y))
                flags.append(on)
            cursor = last + 1
        coords.extend(rotated[cursor:])
        flags.extend(rotated_flags[cursor:])
        endpoints.append(len(coords) - 1)
        start = end + 1
    result = deepcopy(glyph)
    result.coordinates = GlyphCoordinates(coords)
    result.flags = flags
    result.endPtsOfContours = endpoints
    result.recalcBounds(None)
    return result
