"""Check outer folds, crossbars and counters on the exported SC point grid."""
from math import atan2, degrees
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.pens.pointInsidePen import PointInsidePen
from fontTools.ttLib import TTFont


class Contours(BasePen):
    def __init__(self):
        super().__init__(None)
        self.contours = []

    def _moveTo(self, point):
        self.start = self.point = point
        self.contours.append([])

    def _lineTo(self, point):
        self.contours[-1].append((self.point, point))
        self.point = point

    def _qCurveToOne(self, control, point):
        self.contours[-1].append((self.point, control, point))
        self.point = point

    def _closePath(self):
        if self.point != self.start:
            self._lineTo(self.start)


def check_fold(glyph, window, flat_corners):
    pen = Contours()
    glyph.draw(pen)
    vertices = set()
    turns = []
    for contour in pen.contours:
        for i, segment in enumerate(contour):
            point = segment[0]
            vertices.add(point)
            x, y = point
            if not (window[0] <= x <= window[2] and window[1] <= y <= window[3]):
                continue
            previous = next(p for p in reversed(contour[i - 1][:-1]) if p != point)
            following = next(p for p in segment[1:] if p != point)
            ax, ay = x - previous[0], y - previous[1]
            bx, by = following[0] - x, following[1] - y
            turns.append(abs(degrees(atan2(ax * by - ay * bx, ax * bx + ay * by))))
    # The cut faces in 0.700 produced direction jumps of 99° and 79°.
    # Allow a few degrees for rounding quadratic control points to font units.
    assert len(turns) >= 2 and max(turns) < 6, turns
    assert flat_corners <= vertices


font_path = Path(__file__).resolve().parents[1] / "dist/sc/MolsansSC-Regular.ttf"
with TTFont(font_path) as font:
    outlines = font.getGlyphSet()
    cmap = font.getBestCmap()
    # Each window covers the outer fold; the reference points protect the
    # free end of the horizontal and the sharp inside corner of that stroke.
    check_fold(outlines[cmap[ord("子")]], (756, 645, 885, 763), {(161, 740), (161, 668), (710, 668)})
    check_fold(outlines[cmap[ord("水")]], (335, 510, 427, 580), {(84, 558), (84, 484), (322, 484)})
    # Here the fold touches a neighbouring stroke at a single shared vertex.
    for char, contact in (("盆", (764, 604)), ("檫", (646, 566))):
        pen = Contours()
        outlines[cmap[ord(char)]].draw(pen)
        assert sum(any(s[0] == contact for s in ring) for ring in pen.contours) == 2, char


def contains(font, char, point):
    pen = PointInsidePen(font.getGlyphSet(), point)
    font.getGlyphSet()[font.getBestCmap()[ord(char)]].draw(pen)
    return pen.getResult()


with TTFont(font_path.with_name("MolsansSC-Bold.ttf")) as font:
    # The lower crossbar must pass all the way through the hook.
    assert all(contains(font, "摹", (x, 50)) for x in range(150, 851, 10))
    assert not contains(font, "摹", (660, 103))
with TTFont(font_path.with_name("MolsansSC-Thin.ttf")) as font:
    for char, x, inside, top in (("霞", 713, 104, 157), ("裰", 818, 216, 308)):
        assert contains(font, char, (x, top)), char
        assert not contains(font, char, (x, inside)), char

for style in ("ExtraBold", "Black"):
    with TTFont(font_path.with_name(f"MolsansSC-{style}.ttf")) as font:
        # Ignore the dot immediately above the bend, which can touch the curve.
        for char, left in (("孚", 760), ("浮", 825), ("俘", 830), ("蜉", 850)):
            glyph = font["glyf"][font.getBestCmap()[ord(char)]]
            handles = [x for (x, y), flag in zip(glyph.coordinates, glyph.flags)
                       if x >= left and 380 <= y <= 455 and not flag & 1]
            assert len(handles) >= 2, (style, char)
