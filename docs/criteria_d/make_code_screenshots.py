#!/usr/bin/env python3
"""Render short code excerpts as dark IDE-style PNG screenshots for Criterion D.

Excerpts and line numbers match pure, comment-free APPENDIX_SOURCE_CODE.txt.
Yellow callouts sit beside the code (annotations outside the source itself).
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
APPENDIX = ROOT / "APPENDIX_SOURCE_CODE.txt"
OUT = Path(__file__).resolve().parent / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)

BG = (30, 30, 30)
GUTTER = (45, 45, 45)
LINE_NUM = (120, 120, 120)
DEFAULT = (212, 212, 212)
KEYWORD = (86, 156, 214)
STRING = (206, 145, 120)
FUNC = (220, 220, 170)
NUMBER = (181, 206, 168)
CALLOUT = (255, 200, 80)
CALLOUT_BG = (55, 48, 20)

KEYWORDS = {
    "def", "return", "for", "in", "if", "else", "elif", "or", "and", "not",
    "None", "True", "False", "import", "from", "as", "try", "except",
    "with", "range", "len", "str", "int", "continue",
}


def get_font(size=18):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/truetype/ubuntu/UbuntuMono-R.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def has_python_comment(text):
    """True if # starts a comment outside string quotes."""
    in_single = False
    in_double = False
    for ch in text:
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return True
    return False


def appendix_lines(start, end):
    """Return (line_number, text) pairs from APPENDIX_SOURCE_CODE.txt inclusive."""
    all_lines = APPENDIX.read_text(encoding="utf-8").splitlines()
    pairs = []
    for num in range(start, end + 1):
        text = all_lines[num - 1]
        if has_python_comment(text):
            raise ValueError(f"Comment in appendix line {num}: {text}")
        pairs.append((num, text))
    return pairs


def tokenize_line(line):
    tokens = []
    i = 0
    while i < len(line):
        ch = line[i]
        if ch in "\"'":
            quote = ch
            j = i + 1
            while j < len(line) and line[j] != quote:
                if line[j] == "\\" and j + 1 < len(line):
                    j += 2
                    continue
                j += 1
            j = min(j + 1, len(line))
            tokens.append((line[i:j], STRING))
            i = j
            continue
        if ch.isdigit():
            j = i
            while j < len(line) and (line[j].isdigit() or line[j] == "."):
                j += 1
            tokens.append((line[i:j], NUMBER))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i
            while j < len(line) and (line[j].isalnum() or line[j] == "_"):
                j += 1
            word = line[i:j]
            color = KEYWORD if word in KEYWORDS else DEFAULT
            if tokens and tokens[-1][0].rstrip().endswith("def"):
                color = FUNC
            tokens.append((word, color))
            i = j
            continue
        tokens.append((ch, DEFAULT))
        i += 1
    return tokens


def render_snippet(filename, title, pairs, callouts=None):
    """pairs: list of (line_number, text). Empty text with line_number None = blank gap.

    callouts: dict {line_number: label} drawn to the right of matching lines.
    """
    callouts = callouts or {}
    font = get_font(17)
    bold = get_font(15)
    callout_font = get_font(14)
    pad_x = 16
    pad_y = 14
    line_h = 26
    gutter_w = 54
    callout_w = 0
    if callouts:
        callout_w = max(len(label) for label in callouts.values()) * 9 + 36

    visible = [text for _, text in pairs]
    max_chars = max((len(line) for line in visible), default=40)
    width = gutter_w + pad_x * 2 + max(560, max_chars * 10 + 40) + callout_w
    height = pad_y * 2 + 28 + line_h * len(pairs) + 10

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, gutter_w, height], fill=GUTTER)
    draw.text((pad_x, 8), title, fill=(170, 170, 170), font=bold)

    y = pad_y + 24
    for num, line in pairs:
        if num is not None:
            num_s = str(num)
            draw.text(
                (gutter_w - 10 - draw.textlength(num_s, font=font), y),
                num_s,
                fill=LINE_NUM,
                font=font,
            )
            if num in callouts:
                draw.rectangle(
                    [gutter_w + 4, y - 2, width - callout_w - 8, y + line_h - 6],
                    fill=(48, 52, 40),
                )
        x = gutter_w + pad_x
        for text, color in tokenize_line(line):
            draw.text((x, y), text, fill=color, font=font)
            x += draw.textlength(text, font=font)

        if num is not None and num in callouts:
            label = callouts[num]
            box_x0 = width - callout_w + 4
            box_y0 = y - 2
            box_x1 = width - 8
            box_y1 = y + line_h - 6
            draw.rectangle([box_x0, box_y0, box_x1, box_y1], fill=CALLOUT_BG, outline=CALLOUT)
            draw.line([x + 8, y + 8, box_x0, y + 8], fill=CALLOUT, width=1)
            draw.text((box_x0 + 8, y), label, fill=CALLOUT, font=callout_font)
        y += line_h

    path = OUT / filename
    img.save(path)
    print("wrote", path)


# 1. Password hashing / login — appendix lines 39–40 and 134–138
render_snippet(
    "code_01_login_hash.png",
    "Appendix A — login / password hashing",
    appendix_lines(39, 40) + [(None, "")] + appendix_lines(134, 138),
    callouts={
        39: "hash before store",
        134: "verify hash at login",
        138: "keep user_id in session",
    },
)

# 2. File upload reading / validation — appendix lines 190–205
render_snippet(
    "code_02_file_upload.png",
    "Appendix A — file upload and validation",
    appendix_lines(190, 205),
    callouts={
        190: "multi-file getlist",
        197: "reject non-.txt",
        205: "name = first line",
    },
)

# 3. Linear search scoring — appendix lines 90–97
render_snippet(
    "code_03_linear_search.png",
    "Appendix A — linear search scoring",
    appendix_lines(90, 97),
    callouts={
        93: "outer: resume words",
        94: "inner: keywords",
        96: "count each match",
    },
)

# 4. Bubble sort — appendix lines 99–108
render_snippet(
    "code_04_bubble_sort.png",
    "Appendix A — bubble sort ranking",
    appendix_lines(99, 108),
    callouts={
        105: "compare neighbour scores",
        106: "swap → highest first",
    },
)

# 5. SQLite parameterised query — appendix lines 309–314
render_snippet(
    "code_05_sqlite.png",
    "Appendix A — SQLite parameterised query",
    appendix_lines(309, 314),
    callouts={
        309: "clear old Match rows",
        312: "? placeholders (safe)",
        314: "commit = persistent",
    },
)

# 6. Error handling invalid data — appendix lines 126–128 and 303–306
render_snippet(
    "code_06_error_handling.png",
    "Appendix A — error handling for invalid data",
    appendix_lines(126, 128) + [(None, "")] + appendix_lines(303, 306),
    callouts={
        127: "empty login → flash",
        304: "no candidates → flash",
        306: "no keywords → flash",
    },
)

print("done")
