#!/usr/bin/env python3
"""Build pure, comment-free Appendix A text + Word docx with printed line numbers.

Deterministic:
  - APPENDIX_SOURCE_CODE.txt line N  ==  docs/Appendix_A_Source_Code.docx line N
  - Line numbers are printed as part of each Word line (NNN | ...), so wrapping
    cannot renumber the source.
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[2]
APPENDIX_TXT = ROOT / "APPENDIX_SOURCE_CODE.txt"
APPENDIX_DOCX = ROOT / "docs" / "Appendix_A_Source_Code.docx"


def strip_python_comments(source: str) -> str:
    """Remove # comments and docstrings; keep code and string literals intact."""
    out: list[str] = []
    i = 0
    n = len(source)
    in_squote = False
    in_dquote = False
    in_tsquote = False
    in_tdquote = False
    # Treat triple-quoted strings used as docstrings (only whitespace before) as removable.
    line_start = True
    only_ws_before = True

    def peek(k: int = 0) -> str:
        return source[i + k] if i + k < n else ""

    while i < n:
        ch = source[i]
        nxt2 = peek(0) + peek(1) + peek(2)

        if not (in_squote or in_dquote or in_tsquote or in_tdquote):
            if nxt2 == "'''":
                # docstring if only whitespace so far on this "statement start"
                if only_ws_before:
                    i += 3
                    while i < n and not (source[i:i + 3] == "'''"):
                        i += 1
                    i = min(i + 3, n)
                    only_ws_before = True
                    continue
                in_tsquote = True
                out.append("'''")
                i += 3
                only_ws_before = False
                continue
            if nxt2 == '"""':
                if only_ws_before:
                    i += 3
                    while i < n and not (source[i:i + 3] == '"""'):
                        i += 1
                    i = min(i + 3, n)
                    only_ws_before = True
                    continue
                in_tdquote = True
                out.append('"""')
                i += 3
                only_ws_before = False
                continue
            if ch == "#":
                while i < n and source[i] != "\n":
                    i += 1
                continue
            if ch == "'":
                in_squote = True
                out.append(ch)
                i += 1
                only_ws_before = False
                continue
            if ch == '"':
                in_dquote = True
                out.append(ch)
                i += 1
                only_ws_before = False
                continue
            if ch == "\n":
                out.append(ch)
                i += 1
                only_ws_before = True
                continue
            if not ch.isspace():
                only_ws_before = False
            out.append(ch)
            i += 1
            continue

        # Inside a string
        if in_tsquote:
            if nxt2 == "'''":
                out.append("'''")
                i += 3
                in_tsquote = False
                only_ws_before = False
            else:
                out.append(ch)
                i += 1
            continue
        if in_tdquote:
            if nxt2 == '"""':
                out.append('"""')
                i += 3
                in_tdquote = False
                only_ws_before = False
            else:
                out.append(ch)
                i += 1
            continue
        if in_squote:
            out.append(ch)
            i += 1
            if ch == "\\" and i < n:
                out.append(source[i])
                i += 1
            elif ch == "'":
                in_squote = False
            continue
        if in_dquote:
            out.append(ch)
            i += 1
            if ch == "\\" and i < n:
                out.append(source[i])
                i += 1
            elif ch == '"':
                in_dquote = False
            continue

    text = "".join(out)
    # Drop lines that became empty after comment removal, but keep intentional blank
    # separators to at most one consecutive blank line.
    cleaned: list[str] = []
    blank_run = 0
    for line in text.splitlines():
        # Remove trailing whitespace left after stripping end-of-line comments
        line = line.rstrip()
        if line.strip() == "":
            blank_run += 1
            if blank_run <= 1:
                cleaned.append("")
            continue
        blank_run = 0
        cleaned.append(line)
    while cleaned and cleaned[0] == "":
        cleaned.pop(0)
    while cleaned and cleaned[-1] == "":
        cleaned.pop()
    return "\n".join(cleaned) + "\n"


def strip_html_comments(source: str) -> str:
    return re.sub(r"<!--.*?-->", "", source, flags=re.S)


def strip_css_comments(source: str) -> str:
    return re.sub(r"/\*.*?\*/", "", source, flags=re.S)


def section(title: str, body: str) -> str:
    bar = "=" * 78
    body = body.rstrip() + "\n"
    return f"{bar}\nFile: {title}\n{bar}\n\n{body}"


def build_appendix_text() -> str:
    app_py = strip_python_comments((ROOT / "app.py").read_text(encoding="utf-8"))
    login = strip_html_comments((ROOT / "templates" / "login.html").read_text(encoding="utf-8"))
    dash = strip_html_comments((ROOT / "templates" / "dashboard.html").read_text(encoding="utf-8"))
    css_raw = strip_css_comments((ROOT / "static" / "style.css").read_text(encoding="utf-8"))
    css_lines = []
    blank = 0
    for line in css_raw.splitlines():
        line = line.rstrip()
        if line.strip() == "":
            blank += 1
            if blank <= 1:
                css_lines.append("")
            continue
        blank = 0
        css_lines.append(line)
    css = "\n".join(css_lines).strip() + "\n"

    req = (ROOT / "requirements.txt").read_text(encoding="utf-8").rstrip() + "\n"

    parts = [
        section("app.py", app_py),
        section("templates/login.html", login),
        section("templates/dashboard.html", dash),
        section("static/style.css", css),
        section("requirements.txt", req),
    ]
    return "\n".join(parts).rstrip() + "\n"


def set_run_font(run, name: str = "Consolas", size_pt: float = 8.5) -> None:
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size_pt)


def build_docx(lines: list[str]) -> None:
    doc = Document()
    for section_ in doc.sections:
        section_.top_margin = Cm(1.5)
        section_.bottom_margin = Cm(1.5)
        section_.left_margin = Cm(1.5)
        section_.right_margin = Cm(1.5)

    title = doc.add_paragraph()
    title_run = title.add_run("Appendix A – Full Source Code")
    title_run.bold = True
    set_run_font(title_run, size_pt=14)
    title.paragraph_format.space_after = Pt(8)

    note = doc.add_paragraph()
    note_run = note.add_run(
        "Pure source code only (no comments). Line numbers below match "
        "APPENDIX_SOURCE_CODE.txt exactly (NNN | …)."
    )
    set_run_font(note_run, size_pt=9)
    note.paragraph_format.space_after = Pt(10)

    width = max(3, len(str(len(lines))))
    for idx, line in enumerate(lines, start=1):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        # Keep each source line as one Word paragraph so wrapping cannot invent new numbers.
        text = f"{idx:0{width}d} | {line}"
        run = p.add_run(text)
        set_run_font(run, size_pt=8.5)

    APPENDIX_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(APPENDIX_DOCX)


def verify_docx_matches_txt(lines: list[str]) -> None:
    from docx import Document as Doc

    doc = Doc(APPENDIX_DOCX)
    # Skip title + note paragraphs
    paras = [p.text for p in doc.paragraphs]
    code_paras = paras[2:]
    if len(code_paras) != len(lines):
        raise SystemExit(
            f"DOCX line count {len(code_paras)} != TXT line count {len(lines)}"
        )
    width = max(3, len(str(len(lines))))
    for i, (raw, para) in enumerate(zip(lines, code_paras), start=1):
        expected = f"{i:0{width}d} | {raw}"
        if para != expected:
            raise SystemExit(
                f"Mismatch at line {i}:\nTXT: {raw!r}\nDOCX:{para!r}\nEXP: {expected!r}"
            )


def main() -> None:
    text = build_appendix_text()
    # Safety checks per file section (CSS hex colors like #f4f6f8 are not comments)
    current_file = ""
    for i, line in enumerate(text.splitlines(), start=1):
        if line.startswith("File: "):
            current_file = line[len("File: "):].strip()
            continue
        if set(line) <= {"="} or line.strip() == "":
            continue
        if "<!--" in line or "-->" in line:
            raise SystemExit(f"HTML comment remains at line {i}: {line}")
        if current_file.endswith(".css"):
            continue
        if current_file.endswith(".py"):
            if not _hash_only_in_strings(line):
                raise SystemExit(f"Python comment-like # remains at line {i}: {line}")
        if "/*" in line or "*/" in line:
            raise SystemExit(f"CSS comment remains at line {i}: {line}")

    APPENDIX_TXT.write_text(text, encoding="utf-8")
    lines = text.splitlines()
    build_docx(lines)
    verify_docx_matches_txt(lines)
    print(f"wrote {APPENDIX_TXT} ({len(lines)} lines)")
    print(f"wrote {APPENDIX_DOCX} ({len(lines)} numbered lines, verified 1-to-1)")


def _hash_only_in_strings(line: str) -> bool:
    """Return True if every # is inside a single/double-quoted string."""
    in_s = in_d = False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and in_s or in_d:
            i += 2
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            return False
        i += 1
    return True


if __name__ == "__main__":
    main()
