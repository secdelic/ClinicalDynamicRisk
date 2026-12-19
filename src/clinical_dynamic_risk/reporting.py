"""Native Word tables in two styles. All labels and notes come from the caller."""
import re
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Mm


def journal_value(text):
    return re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", str(text))


def add_table(doc, title, rows, note, *, mode="journal", widths=None, size=9):
    """First row supplies headings. Column widths, if given, are in mm."""
    if mode not in ("journal", "report"):
        raise ValueError(mode)
    if not rows or not rows[0] or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError("Rectangular table required")
    paper = mode == "journal"
    if paper and (len(title.split()) > 15 or len(note.split()) > 300):
        raise ValueError("Title or legend too long")
    ink = "000000" if paper else "192E41"

    def write(p, value, points, color, bold=False):
        fmt = p.paragraph_format
        fmt.space_before = Pt(2)
        fmt.space_after = Pt(3)
        fmt.line_spacing = 1.05
        r = p.add_run(journal_value(value) if paper else str(value))
        r.font.name = "Arial"
        r.font.size = Pt(points)
        r.font.color.rgb = RGBColor.from_string(color)
        r.bold = bold

    heading = doc.add_paragraph()
    heading.paragraph_format.keep_with_next = True
    write(heading, title, size+2, ink, True)
    table = doc.add_table(rows=0, cols=len(rows[0]))
    if widths is not None:
        table.autofit = False
        for col, width in zip(table.columns, widths, strict=True):
            col.width = Mm(width)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "bottom", "insideH"):
        border = OxmlElement("w:"+side)
        border.set(qn("w:val"), "single")
        border.set(qn("w:sz"), "4" if side != "insideH" else "2")
        border.set(qn("w:color"), ink if paper else "D1E1EA")
        borders.append(border)
    table._tbl.tblPr.append(borders)
    for i, row in enumerate(rows):
        tr = table.add_row()
        props = tr._tr.get_or_add_trPr()
        props.append(OxmlElement("w:cantSplit"))
        if not i:
            props.append(OxmlElement("w:tblHeader"))
        for j, (cell, value) in enumerate(zip(tr.cells, row, strict=True)):
            if widths is not None:
                cell.width = Mm(widths[j])
            if not paper:
                fill = OxmlElement("w:shd")
                fill.set(qn("w:fill"), "183F54" if i == 0 else ("EAF3F6" if i % 2 else "FFFFFF"))
                cell._tc.get_or_add_tcPr().append(fill)
            p = cell.paragraphs[0]
            p.alignment = 0 if j == 0 else 1
            write(p, value, size, ink if paper or i else "FFFFFF", i == 0)
    write(doc.add_paragraph(), note, size, ink)
    return table
