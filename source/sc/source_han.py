"""Fit Source Han Sans and Resource Han Rounded CN to Molsans for horizontal text."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

from diagonal_folds import smooth_folds
from soft_corners import round_joins


DEFAULT_DONOR = Path.home() / "Library/Fonts/SourceHanSansSC-Regular.otf"
DONOR_SHA256 = "f1d8611151880c6c336aabeac4640ef434fa13cbfbf1ffe82d0a71b2a5637256"
DONOR_URL = "https://github.com/adobe-fonts/source-han-sans/blob/2.005R/OTF/SimplifiedChinese/SourceHanSansSC-Regular.otf"
ROUNDED_SHA256 = "1c5c623f008eabef10c45135a48b01b46311f9369c28857355872cfe05f48dc0"
ROUNDED_URL = "https://github.com/CyanoHao/Resource-Han-Rounded/releases/download/v0.990/RHR-CN-0.990.7z"
PUNCTUATION = "　〇、。，；：？！（）〔〕【】《》〈〉「」『』［］｛｝％～￥"
# The standalone character, its Kangxi radical and the CJK vertical-hook stroke.
HOOK_FORMS = "亅⼅㇚"
EXTRA_HAN = "鎓"


def gb2312_han():
    # Levels 1 and 2 occupy rows 16–87. The last five cells in row 55 are empty.
    return "".join(
        bytes((lead, trail)).decode("gb2312", errors="ignore")
        for lead in range(0xB0, 0xF8) for trail in range(0xA1, 0xFF)
    )


def read_donor(path, *, rounded=False):
    if rounded:
        flag, filename, digest, url = "--rounded", "ResourceHanRoundedCN-Regular.ttf", ROUNDED_SHA256, ROUNDED_URL
    else:
        flag, filename, digest, url = "--source-han", "SourceHanSansSC-Regular.otf", DONOR_SHA256, DONOR_URL
    if not path.is_file():
        raise SystemExit(f"Use {flag} PATH with {filename} from {url}")
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise SystemExit(f"Expected the unmodified {filename} from {url}")
    return TTFont(BytesIO(data))


def adapted_glyphs(donor, existing_cmap, *, rounded=False, characters=None, fold_counts=None,
                   smooth_outer_folds=True):
    outlines = donor.getGlyphSet()
    cmap = donor.getBestCmap()
    if characters is None:
        characters = gb2312_han() + PUNCTUATION + ("" if rounded else HOOK_FORMS + EXTRA_HAN)
    glyphs = {}
    advances = {}
    scale = 0.98 if rounded else 0.97
    for char in characters:
        if ord(char) in existing_cmap:
            continue
        source = outlines[cmap[ord(char)]]
        pen = TTGlyphPen(None)
        # Resource Han Rounded is already TrueType. Source Han Sans uses CFF.
        outline_pen = pen if rounded else Cu2QuPen(pen, max_err=0.5, reverse_direction=True)
        # Centre the smaller drawing within its original advance. The source's
        # optical centre near y=380 moves down to the Latin cap midpoint at 360.
        target = TransformPen(outline_pen, (scale, 0, 0, scale,
                                            source.width * (1 - scale) / 2, 360 - 380 * scale))
        if rounded or char in PUNCTUATION:
            source.draw(target)
        else:
            recording = RecordingPen()
            source.draw(recording)
            if smooth_outer_folds:
                folded = RecordingPen()
                count = smooth_folds(recording, folded)
                if count and fold_counts is not None:
                    fold_counts[char] = count
                recording = folded
            round_joins(recording, target)
        glyphs[char] = pen.glyph()
        advances[char] = source.width
    return glyphs, advances
