#!/usr/bin/env python3
"""Build the Criterion D Word file for teacher submission.

Formatting requested for the Word copy:
  Times New Roman, 12 pt, no bold, no italic.
"""

from __future__ import annotations

import re
from pathlib import Path

from PIL import Image
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[2]
SOURCE_MD = ROOT / "docs" / "CRITERIA_D.md"
OUTPUT_DOCX = ROOT / "docs" / "CRITERIA_D.docx"
SCREENSHOT_DIR = ROOT / "docs"

FONT_NAME = "Times New Roman"
FONT_SIZE = Pt(12)
PAGE_WIDTH_CM = 21.0
MARGIN_CM = 2.54
CONTENT_WIDTH_CM = PAGE_WIDTH_CM - (MARGIN_CM * 2)
MAX_IMAGE_HEIGHT_CM = 18.0


def set_run_font(run) -> None:
    run.bold = False
    run.italic = False
    run.underline = False
    run.font.name = FONT_NAME
    run.font.size = FONT_SIZE
    run.font.bold = False
    run.font.italic = False
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT_NAME)
    for tag in ("w:b", "w:bCs", "w:i", "w:iCs"):
        for node in list(rpr.findall(qn(tag))):
            rpr.remove(node)
    sz = rpr.find(qn("w:sz"))
    if sz is None:
        sz = OxmlElement("w:sz")
        rpr.append(sz)
    sz.set(qn("w:val"), "24")
    sz_cs = rpr.find(qn("w:szCs"))
    if sz_cs is None:
        sz_cs = OxmlElement("w:szCs")
        rpr.append(sz_cs)
    sz_cs.set(qn("w:val"), "24")


def set_paragraph_format(paragraph, space_before=0, space_after=8) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(space_before)
    fmt.space_after = Pt(space_after)
    fmt.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    fmt.line_spacing = 1.15
    fmt.widow_control = True


def add_text(doc: Document, text: str, space_before=0, space_after=8, keep_with_next=False):
    paragraph = doc.add_paragraph()
    set_paragraph_format(paragraph, space_before=space_before, space_after=space_after)
    paragraph.paragraph_format.keep_with_next = keep_with_next
    run = paragraph.add_run(text)
    set_run_font(run)
    return paragraph


def set_cell_border(cell) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_borders = tc_pr.find(qn("w:tcBorders"))
    if tc_borders is None:
        tc_borders = OxmlElement("w:tcBorders")
        tc_pr.append(tc_borders)
    for edge in ("top", "left", "bottom", "right"):
        element = tc_borders.find(qn(f"w:{edge}"))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            tc_borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "000000")


def prevent_row_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:cantSplit")) is None:
        tr_pr.append(OxmlElement("w:cantSplit"))


def mark_header_row(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    if tr_pr.find(qn("w:tblHeader")) is None:
        header = OxmlElement("w:tblHeader")
        header.set(qn("w:val"), "true")
        tr_pr.append(header)


def wrap_long_token(text: str) -> str:
    if "_" not in text and ".txt" not in text and ".png" not in text:
        return text
    return text.replace("_", "_\u200b").replace(".txt", ".\u200btxt").replace(".png", ".\u200bpng")


def shade_cell(cell, color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), color)
    shd.set(qn("w:val"), "clear")


def set_table_widths(table, widths_cm: list[float]) -> None:
    table.autofit = False
    table.allow_autofit = False
    tbl = table._tbl
    tbl_pr = tbl.tblPr if tbl.tblPr is not None else OxmlElement("w:tblPr")
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    total = int(sum(widths_cm) * 567)
    tbl_w.set(qn("w:w"), str(total))
    tbl_w.set(qn("w:type"), "dxa")
    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for child in list(grid):
            grid.remove(child)
    else:
        grid = OxmlElement("w:tblGrid")
        tbl_pr.addnext(grid)
    for width in widths_cm:
        grid_col = OxmlElement("w:gridCol")
        grid_col.set(qn("w:w"), str(int(width * 567)))
        grid.append(grid_col)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(int(widths_cm[idx] * 567)))
            tc_w.set(qn("w:type"), "dxa")


def add_table(doc: Document, rows: list[list[str]], widths_cm: list[float]) -> None:
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    set_table_widths(table, widths_cm)
    for r_idx, row in enumerate(rows):
        for c_idx, value in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.text = ""
            paragraph = cell.paragraphs[0]
            set_paragraph_format(paragraph, space_before=2, space_after=2)
            run = paragraph.add_run(wrap_long_token(value))
            set_run_font(run)
            set_cell_border(cell)
            if r_idx == 0:
                shade_cell(cell, "F2F2F2")
        prevent_row_split(table.rows[r_idx])
        if r_idx == 0:
            mark_header_row(table.rows[r_idx])
    spacer = doc.add_paragraph()
    set_paragraph_format(spacer, space_before=0, space_after=6)
    run = spacer.add_run("")
    set_run_font(run)


def clean_inline(text: str) -> str:
    text = text.strip()
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"\1", text)
    text = text.replace("docs/Appendix_A_Source_Code.docx", "Appendix A")
    text = text.replace("Appendix A (Appendix A)", "Appendix A")
    text = text.replace(
        "The full source code is in Appendix A (Appendix A).",
        "The full source code is in Appendix A.",
    )
    text = text.replace(
        "Screenshots in docs/criteria_d/screenshots/ show",
        "Screenshots below show",
    )
    return text


def parse_table_row(line: str) -> list[str]:
    cells = [clean_inline(cell) for cell in line.strip().strip("|").split("|")]
    return cells


def is_table_separator(line: str) -> bool:
    stripped = line.strip().strip("|")
    parts = [part.strip() for part in stripped.split("|")]
    return all(re.fullmatch(r":?-{3,}:?", part) for part in parts if part)


def add_image(doc: Document, rel_path: str) -> None:
    image_path = SCREENSHOT_DIR / rel_path
    if not image_path.exists():
        raise FileNotFoundError(image_path)
    with Image.open(image_path) as image:
        width_px, height_px = image.size
    width_cm = CONTENT_WIDTH_CM
    height_cm = width_cm * height_px / width_px
    if height_cm > MAX_IMAGE_HEIGHT_CM:
        height_cm = MAX_IMAGE_HEIGHT_CM
        width_cm = height_cm * width_px / height_px
    paragraph = doc.add_paragraph()
    set_paragraph_format(paragraph, space_before=6, space_after=4)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    set_run_font(run)
    run.add_picture(str(image_path), width=Cm(width_cm), height=Cm(height_cm))


def configure_document(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Cm(PAGE_WIDTH_CM)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(MARGIN_CM)
    section.right_margin = Cm(MARGIN_CM)
    section.top_margin = Cm(MARGIN_CM)
    section.bottom_margin = Cm(MARGIN_CM)

    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = FONT_SIZE
    normal.font.bold = False
    normal.font.italic = False
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT_NAME)

    styles_el = doc.styles.element
    doc_defaults = styles_el.find(qn("w:docDefaults"))
    if doc_defaults is None:
        doc_defaults = OxmlElement("w:docDefaults")
        styles_el.insert(0, doc_defaults)
    rpr_default = doc_defaults.find(qn("w:rPrDefault"))
    if rpr_default is None:
        rpr_default = OxmlElement("w:rPrDefault")
        doc_defaults.append(rpr_default)
    default_rpr = rpr_default.find(qn("w:rPr"))
    if default_rpr is None:
        default_rpr = OxmlElement("w:rPr")
        rpr_default.append(default_rpr)
    default_fonts = default_rpr.find(qn("w:rFonts"))
    if default_fonts is None:
        default_fonts = OxmlElement("w:rFonts")
        default_rpr.append(default_fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        default_fonts.set(qn(attr), FONT_NAME)
    default_sz = default_rpr.find(qn("w:sz"))
    if default_sz is None:
        default_sz = OxmlElement("w:sz")
        default_rpr.append(default_sz)
    default_sz.set(qn("w:val"), "24")


def table_widths_for(headers: list[str]) -> list[float]:
    if headers[:3] == ["#", "Technique", "Appendix A lines"]:
        return [1.0, 3.6, 2.9, 5.2, 3.2]
    if headers[:2] == ["Test ID", "SC"]:
        return [1.7, 1.5, 3.1, 4.0, 5.6]
    equal = CONTENT_WIDTH_CM / len(headers)
    return [equal] * len(headers)


def build() -> Path:
    lines = SOURCE_MD.read_text(encoding="utf-8").splitlines()
    doc = Document()
    configure_document(doc)

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line or line == "---":
            i += 1
            continue

        image_match = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", line)
        if image_match:
            add_image(doc, image_match.group(2))
            i += 1
            continue

        if line.startswith("|"):
            table_rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                current = lines[i].strip()
                if not is_table_separator(current):
                    table_rows.append(parse_table_row(current))
                i += 1
            add_table(doc, table_rows, table_widths_for(table_rows[0]))
            continue

        if line.startswith("# "):
            add_text(doc, clean_inline(line[2:]), space_before=0, space_after=10, keep_with_next=True)
            i += 1
            continue
        if line.startswith("## "):
            add_text(doc, clean_inline(line[3:]), space_before=14, space_after=8, keep_with_next=True)
            i += 1
            continue
        if line.startswith("### "):
            add_text(doc, clean_inline(line[4:]), space_before=12, space_after=8, keep_with_next=True)
            i += 1
            continue

        add_text(doc, clean_inline(line), space_before=0, space_after=8)
        i += 1

    # Final pass so every run, including empty spacer runs, stays plain TNR 12.
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            set_run_font(run)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        set_run_font(run)

    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT_DOCX)
    return OUTPUT_DOCX


if __name__ == "__main__":
    path = build()
    print(path)
