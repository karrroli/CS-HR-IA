#!/usr/bin/env python3
"""Render short code excerpts as dark IDE-style PNG screenshots for Criterion D.

Excerpts and line numbers match APPENDIX_SOURCE_CODE.txt (commented Appendix A).
Callout labels annotate the key lines for the teacher checklist.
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
COMMENT = (106, 153, 85)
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


def appendix_lines(start, end):
    """Return (line_number, text) pairs from APPENDIX_SOURCE_CODE.txt inclusive."""
    all_lines = APPENDIX.read_text(encoding="utf-8").splitlines()
    pairs = []
    for num in range(start, end + 1):
        pairs.append((num, all_lines[num - 1]))
    return pairs


def tokenize_line(line):
    # Whole-line / trailing comments in green
    in_single = False
    in_double = False
    comment_at = None
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            comment_at = idx
            break

    code_part = line if comment_at is None else line[:comment_at]
    comment_part = "" if comment_at is None else line[comment_at:]

    tokens = []
    i = 0
    while i < len(code_part):
        ch = code_part[i]
        if ch in "\"'":
            quote = ch
            j = i + 1
            while j < len(code_part) and code_part[j] != quote:
                j += 1
            j = min(j + 1, len(code_part))
            tokens.append((code_part[i:j], STRING))
            i = j
            continue
        if ch.isdigit():
            j = i
            while j < len(code_part) and (code_part[j].isdigit() or code_part[j] == "."):
                j += 1
            tokens.append((code_part[i:j], NUMBER))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i
            while j < len(code_part) and (code_part[j].isalnum() or code_part[j] == "_"):
                j += 1
            word = code_part[i:j]
            color = KEYWORD if word in KEYWORDS else DEFAULT
            if tokens and tokens[-1][0].rstrip().endswith("def"):
                color = FUNC
            tokens.append((word, color))
            i = j
            continue
        tokens.append((ch, DEFAULT))
        i += 1

    if comment_part:
        tokens.append((comment_part, COMMENT))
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
                # Highlight the key line background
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
            # small connector
            draw.line([x + 8, y + 8, box_x0, y + 8], fill=CALLOUT, width=1)
            draw.text((box_x0 + 8, y), label, fill=CALLOUT, font=callout_font)
        y += line_h

    path = OUT / filename
    img.save(path)
    print("wrote", path)


# 1. Password hashing / login — appendix lines 70–71 and 201–205
render_snippet(
    "code_01_login_hash.png",
    "Appendix A — login / password hashing",
    appendix_lines(70, 71) + [(None, "")] + appendix_lines(201, 205),
    callouts={
        70: "hash before store",
        201: "verify hash at login",
        205: "keep user_id in session",
    },
)

# 2. File upload reading / validation — appendix lines 264–286
render_snippet(
    "code_02_file_upload.png",
    "Appendix A — file upload and validation",
    appendix_lines(264, 286),
    callouts={
        271: "multi-file getlist",
        278: "reject non-.txt",
        286: "name = first line",
    },
)

# 3. Linear search scoring — appendix lines 140–149
render_snippet(
    "code_03_linear_search.png",
    "Appendix A — linear search scoring",
    appendix_lines(140, 149),
    callouts={
        145: "outer: resume words",
        146: "inner: keywords",
        148: "count each match",
    },
)

# 4. Bubble sort — appendix lines 152–164
render_snippet(
    "code_04_bubble_sort.png",
    "Appendix A — bubble sort ranking",
    appendix_lines(152, 164),
    callouts={
        161: "compare neighbour scores",
        162: "swap → highest first",
    },
)

# 5. SQLite parameterised query — appendix lines 406–411
render_snippet(
    "code_05_sqlite.png",
    "Appendix A — SQLite parameterised query",
    appendix_lines(406, 411),
    callouts={
        406: "clear old Match rows",
        409: "? placeholders (safe)",
        411: "commit = persistent",
    },
)

# 6. Error handling invalid data — appendix lines 193–195 and 400–403
render_snippet(
    "code_06_error_handling.png",
    "Appendix A — error handling for invalid data",
    appendix_lines(193, 195) + [(None, "")] + appendix_lines(400, 403),
    callouts={
        194: "empty login → flash",
        401: "no candidates → flash",
        403: "no keywords → flash",
    },
)

print("done")
