"""Check the original five approved hooks and representative contour matches."""
from hashlib import sha256
from pathlib import Path
from struct import pack
import sys

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source/sc"))
from hook_detection import find_hooks
from hook_style import lift_hooks
from source_han import DEFAULT_DONOR, adapted_glyphs, read_donor


samples = {"子": 1, "字": 1, "学": 1, "孝": 1, "孩": 1, "打": 2, "删": 3,
           "胧": 1, "也": 1, "阗": 1, "禽": 1, "泳": 1, "蒸": 1, "卺": 2, "腺": 2,
           "亅": 1, "⼅": 1, "㇚": 1,
           "分": 0, "生": 0, "戈": 0, "心": 0}
# Start anchors of the 14-point approved hooks. The rest of each character,
# including the horizontal fold above 子, can be revised independently.
hook_starts = {"子": (542, 30), "字": (538, 34), "学": (535, 30),
               "孝": (564, 26), "孩": (273, 26)}
donor_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DONOR
with read_donor(donor_path) as donor, TTFont(ROOT / "dist/sc/MolsansSC-Regular.ttf") as font:
    sources, _ = adapted_glyphs(donor, {}, characters=samples)
    spacing, _ = adapted_glyphs(donor, {}, characters=samples, smooth_outer_folds=False)
    glyf = font["glyf"]
    cmap = font.getBestCmap()
    assert "ss02" not in {r.FeatureTag for r in font["GSUB"].table.FeatureList.FeatureRecord}
    accepted = sha256()
    for char, count in samples.items():
        source = sources[char]
        hooks = find_hooks(source)
        assert len(hooks) == count, char
        expected = lift_hooks(source, hooks, spacing_reference=spacing[char])
        actual = glyf[cmap[ord(char)]]
        coords, ends, flags = actual.getCoordinates(glyf)
        assert (coords, ends, flags) == expected.getCoordinates(glyf), char
        if char in hook_starts:
            first = list(coords).index(hook_starts[char])
            contour = next(i for i, end in enumerate(ends) if end >= first)
            start = ends[contour - 1] + 1 if contour else 0
            length = ends[contour] - start + 1
            for offset in range(14):
                i = start + (first - start + offset) % length
                accepted.update(pack(">hhB", *coords[i], flags[i] & 1))
    # Hook coordinates and on-curve flags from the approved 0.600 forms.
    assert accepted.hexdigest() == "08308ce4855d283b600567b9c1dc4fca79bf636dc7b62918f2f416a8650f83f0"
