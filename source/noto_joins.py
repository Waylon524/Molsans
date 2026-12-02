"""Small fillets at stroke intersections in the pinned Noto Sans outlines."""
from copy import deepcopy
from math import dist

from fontTools.misc.roundTools import otRound
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates


# Only these vertices join two distinct strokes. A letter like I has four
# rectangular outline corners but no stroke junction at either end.
LETTER_JOINS = {
    'B': (17,18,26,27,28,29), 'D': (5,6,16,17),
    'E': (1,2,5,6,9,10), 'F': (2,5,6,9), 'H': (2,3,8,9),
    'L': (0,3), 'P': (9,12,14,15), 'R': (12,15,17,18), 'T': (2,7),
    'f': (1,4,23), 't': (12,18,21), 'AE': (1,2,9,10,13,14,17,18),
    'OE': (6,7,10,11),
    'b.sc': (17,18,26,27,35,36), 'd.sc': (5,6,14,15),
    'e.sc': (0,3,4,7,8,11), 'f.sc': (0,3,4,7), 'h.sc': (3,4,9,10),
    'l.sc': (1,4), 'p.sc': (9,12,20,21), 'r.sc': (10,13,21,22),
    't.sc': (2,5), 'ae.sc': (0,7,8,11,12,15,16,19),
    'oe.sc': (7,8,11,12), 'gamma.sc': (1,4),
}


def round_joins(source, corners, trim):
    def toward(p, q, cut):
        scale = cut/dist(q,p)
        return tuple(otRound(v+(w-v)*scale) for v,w in zip(p,q))

    coords, flags, ends = [], [], []
    start = 0
    for end in source.endPtsOfContours:
        for i in range(start,end+1):
            p = source.coordinates[i]
            if i in corners:
                before = i-1 if i > start else end
                after = i+1 if i < end else start
                a,b = source.coordinates[before],source.coordinates[after]
                assert source.flags[before] & source.flags[i] & source.flags[after] & 1
                assert (a[0]-p[0])*(b[0]-p[0]) + (a[1]-p[1])*(b[1]-p[1]) == 0
                cut = min(trim,dist(a,p)/3,dist(b,p)/3)
                coords.extend((toward(p,a,cut),p,toward(p,b,cut)))
                flags.extend((1,0,1))
            else:
                coords.append(p)
                flags.append(source.flags[i])
        ends.append(len(coords)-1)
        start = end+1
    result = deepcopy(source)
    result.coordinates = GlyphCoordinates(coords)
    result.flags = bytearray(flags)
    result.endPtsOfContours = ends
    result.removeHinting()
    return result
