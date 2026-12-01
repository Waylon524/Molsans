"""Locate the hooked terminals of upright strokes in the fitted Source Han outlines."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Hook:
    contour: int
    start: int
    end: int
    bottom: int
    tip: int
    cap_y: int
    face_start: int
    face_end: int
    width: int
    tip_only: bool = False


def _contour_hooks(contour, points, flags):
    on = [i for i, flag in enumerate(flags) if flag & 1]
    count = len(on)
    if count < 7:
        return
    for k, face_end in enumerate(on):
        def index(offset):
            return on[(k + offset) % count]

        def xy(offset):
            return points[index(offset)]

        face_start = index(-1)
        tip, tip_y = points[face_end]
        bottom_x, bottom = points[face_start]
        cap_height = tip_y - bottom
        # The short cut at a hook tip rises leftward. The outer stroke approaches
        # it almost horizontally; the return above it heads back to the right.
        before_x, before_y = xy(-2)
        shelf_x, shelf_y = xy(1)
        if not (24 <= cap_height <= 118 and 0 <= bottom_x - tip <= .85 * cap_height
                and before_x - bottom_x >= 16 and shelf_x - tip >= 9
                and -5 <= before_y - bottom <= .32 * (before_x - bottom_x) + 3
                and abs(shelf_y - tip_y) <= .16 * (shelf_x - tip) + 2):
            continue
        size = len(points)
        if shelf_x - tip < 20:
            # A diagonal can cut across the upper shelf of an otherwise
            # upright hook (禽、阗). The shaft and the descending/outside
            # curves still identify it. Move only the tiny exposed cap.
            outside, elbow_y = xy(-3)
            above_x, above_y = xy(-4)
            if ((index(-4) + 1) % size == index(-3) and above_y > elbow_y + 45
                    and abs(above_x - outside) <= .12 * (above_y - elbow_y)
                    and .6 * cap_height < elbow_y - bottom < 2.2 * cap_height
                    and 1.5 * cap_height < outside - tip < 5.5 * cap_height
                    and all((index(i - 1) + 1) % size != index(i) for i in (-2, -1, 0))
                    and (face_end + 1) % size == index(1)):
                yield Hook(contour, index(-2), index(1), bottom, tip, above_y,
                           face_start, face_end, cap_height, tip_only=True)
            continue
        end = index(2)
        left, inside_y = points[end]
        next_x, inside_top = xy(3)
        if left <= shelf_x or inside_y <= shelf_y:
            continue
        inner_rail = ((end + 1) % size == index(3) and inside_top > inside_y
                      and abs(next_x - left) <= .12 * (inside_top - inside_y))
        # Most elbows have two curves below the stem plus the approach to the
        # cap. In some fitted components this shoulder is split one more time.
        for outer in (-3, -4):
            start = index(outer)
            right, outside_y = points[start]
            prev_x, outside_top = xy(outer - 1)
            width = right - left
            if not (32 <= width <= 115 and abs(outside_y - inside_y) <= .35 * width
                    and .43 * width <= outside_y - bottom <= 2.15 * width
                    and 1.15 * width <= right - tip <= 5.9 * width
                    and .45 * width <= cap_height <= 1.6 * width):
                continue
            if not (inner_rail and (index(outer - 1) + 1) % len(points) == start and outside_top > outside_y
                    and abs(prev_x - right) <= .12 * (outside_top - outside_y)):
                continue
            # The inside turn finishes tangentially at the upright. A box corner
            # or a bent left-falling stroke lacks this pair of curved shoulders.
            if (index(1) + 1) % len(points) == end or (start + 1) % len(points) == index(outer + 1):
                continue
            yield Hook(contour, start, end, bottom, tip, min(inside_top, outside_top),
                       face_start, face_end, width)
            break
        else:
            # Beside another stroke (e.g. 月 in 胧), one side of the turn
            # may disappear at a union. Identify the remaining cut and its
            # curved upper shelf: the lower shelf may be truncated by the
            # next component (孱). Only this free terminal may move.
            curved_rim = all((index(i - 1) + 1) % size != index(i) for i in (0, 1, 2))
            if not curved_rim:
                continue
            last_x, last_y = points[(end - 1) % size]
            upright_return = inside_y > last_y and abs(left - last_x) <= .2 * (inside_y - last_y) + 2
            width = cap_height
            if not (inner_rail and upright_return):
                # The upper-right hook of 也 has two near-upright but curved
                # rails. Exclude hooks that sweep diagonally (刀, 力, 勹)
                # and the long, right-facing foot at the bottom of 也 itself.
                right, outside_y = xy(-3)
                prev_x, outside_top = xy(-4)
                control_x, control_y = points[(index(-3) + 1) % size]
                width = right - left
                if not (32 <= width <= 115 and abs(inside_y - outside_y) <= .75 * width
                        and .45 * width <= cap_height <= 1.6 * width
                        and outside_top > outside_y + 35 and inside_top > inside_y + 35
                        and abs(prev_x - right) < .18 * (outside_top - outside_y)
                        and abs(next_x - left) < .18 * (inside_top - inside_y)
                        and outside_y > control_y and abs(right - control_x) <= .5 * (outside_y - control_y)
                        and inside_y > last_y and abs(left - last_x) <= .5 * (inside_y - last_y)):
                    continue
            yield Hook(contour, index(-2), end, bottom, tip, inside_top,
                       face_start, face_end, width, tip_only=True)


def find_hooks(glyph):
    """Find each free left-returning upright hook, with contour-local cyclic indices."""
    hooks = []
    offset = 0
    for contour, stop in enumerate(glyph.endPtsOfContours):
        points = glyph.coordinates[offset:stop + 1]
        flags = glyph.flags[offset:stop + 1]
        hooks.extend(_contour_hooks(contour, points, flags))
        offset = stop + 1
    return hooks
