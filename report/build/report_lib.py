"""Helpers that add content to the approved report using exactly its paragraph, caption and table formatting.

Everything is inserted *before* an anchor paragraph, so the order of the calls is the order on the page.
Formatting values were read from the existing report (body: justified, line 300, after 84; table caption:
bold, keep-with-next; figure caption: bold, centred; tables: 0.5 pt black borders, fixed layout, header row
repeated and bold, rows not split across pages).
"""
from __future__ import annotations

import copy
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

BODY_WIDTH_DXA = 9072  # 16.0 cm


def _rpr(run, bold=False, italic=False, size=None):
    run.bold = bold or None
    run.italic = italic or None
    if size:
        run.font.size = Pt(size)
    rpr = run._r.get_or_add_rPr()
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "000000")
    rpr.append(color)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "vi-VN")
    rpr.append(lang)


def _new_paragraph(doc, anchor):
    paragraph = copy.deepcopy(doc.paragraphs[0]._p)
    for child in list(paragraph):
        paragraph.remove(child)
    anchor._p.addprevious(paragraph)
    from docx.text.paragraph import Paragraph

    return Paragraph(paragraph, anchor._parent)


def _ppr(paragraph, spacing, line, after=None, before=None, justify=False, center=False, keep_next=False, keep_lines=False):
    ppr = paragraph._p.get_or_add_pPr()
    for tag in ("w:keepNext", "w:keepLines"):
        pass
    if keep_next:
        ppr.append(OxmlElement("w:keepNext"))
    if keep_lines:
        ppr.append(OxmlElement("w:keepLines"))
    sp = OxmlElement("w:spacing")
    if before is not None:
        sp.set(qn("w:before"), str(before))
    sp.set(qn("w:after"), str(after if after is not None else spacing))
    sp.set(qn("w:line"), str(line))
    sp.set(qn("w:lineRule"), "auto")
    ppr.append(sp)
    if center:
        jc = OxmlElement("w:jc")
        jc.set(qn("w:val"), "center")
        ppr.append(jc)
    elif justify:
        jc = OxmlElement("w:jc")
        jc.set(qn("w:val"), "both")
        ppr.append(jc)


def heading(doc, anchor, text, level):
    """A heading cloned from an existing one of the same level, so it carries the report's own direct
    formatting (the bare Heading style differs from what the approved report shows)."""
    from docx.text.paragraph import Paragraph

    sample = next(
        p for p in doc.paragraphs
        if p.style.name == f"Heading {level}" and p.runs and not p.text.startswith(("2.6.6", "3.5")) and p.text[:2] in {"3.", "2."}
    )
    clone = copy.deepcopy(sample._p)
    for attr in list(clone.attrib):
        if attr.endswith("paraId") or attr.endswith("textId"):
            del clone.attrib[attr]
    for child in list(clone):
        if child.tag in (qn("w:bookmarkStart"), qn("w:bookmarkEnd")):
            clone.remove(child)
    runs = clone.findall(qn("w:r"))
    for extra in runs[1:]:
        clone.remove(extra)
    for t in runs[0].findall(qn("w:t")):
        runs[0].remove(t)
    node = OxmlElement("w:t")
    node.text = text
    runs[0].append(node)
    anchor._p.addprevious(clone)
    return Paragraph(clone, anchor._parent)


def body(doc, anchor, text, bold_lead=None):
    p = _new_paragraph(doc, anchor)
    _ppr(p, 84, 300, justify=True)
    if bold_lead:
        _rpr(p.add_run(bold_lead + " "), bold=True)
    _rpr(p.add_run(text))
    return p


def bullet(doc, anchor, text, bold_lead=None):
    p = _new_paragraph(doc, anchor)
    _ppr(p, 60, 300, justify=True)
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), "397")
    ind.set(qn("w:hanging"), "284")
    p._p.get_or_add_pPr().append(ind)
    _rpr(p.add_run("– "))
    if bold_lead:
        _rpr(p.add_run(bold_lead + " "), bold=True)
    _rpr(p.add_run(text))
    return p


def caption(doc, anchor, text, kind):
    p = _new_paragraph(doc, anchor)
    if kind == "table":
        _ppr(p, 72, 252, before=135, keep_next=True, keep_lines=True)
    else:
        _ppr(p, 110, 252, before=50, keep_lines=True, center=True)
    _rpr(p.add_run(text), bold=True)
    return p


def figure(doc, anchor, image: Path, width_cm: float, caption_text: str):
    p = _new_paragraph(doc, anchor)
    _ppr(p, 0, 252, before=60, center=True, keep_next=True)
    p.add_run().add_picture(str(image), width=Cm(width_cm))
    caption(doc, anchor, caption_text, "figure")


def table(doc, anchor, caption_text, header, rows, widths_cm, align=None, font_pt=None):
    """A bordered table with a repeated bold header row. ``widths_cm`` must sum to <= 16.0."""
    caption(doc, anchor, caption_text, "table")
    total = sum(widths_cm)
    widths = [int(BODY_WIDTH_DXA * w / total) if total > 16.0 else int(w * 567) for w in widths_cm]
    tbl = doc.add_table(rows=1 + len(rows), cols=len(header))
    element = tbl._tbl
    element.getparent().remove(element)
    anchor._p.addprevious(element)
    # table properties copied from the report's own tables
    props = element.tblPr
    for child in list(props):
        props.remove(child)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{side}")
        for k, v in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", "000000")):
            b.set(qn(f"w:{k}"), v)
        borders.append(b)
    width = OxmlElement("w:tblW")
    width.set(qn("w:w"), str(sum(widths)))
    width.set(qn("w:type"), "dxa")
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    margins = OxmlElement("w:tblCellMar")
    for side, w in (("top", 68), ("left", 88), ("bottom", 68), ("right", 88)):
        m = OxmlElement(f"w:{side}")
        m.set(qn("w:w"), str(w))
        m.set(qn("w:type"), "dxa")
        margins.append(m)
    for child in (width, borders, layout, margins):
        props.append(child)
    grid = element.tblGrid
    for col, w in zip(grid.findall(qn("w:gridCol")), widths):
        col.set(qn("w:w"), str(w))
    data = [header, *rows]
    for r, (row, values) in enumerate(zip(tbl.rows, data)):
        trpr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trpr.append(cant)
        if r == 0:
            trpr.append(OxmlElement("w:tblHeader"))
        for c, (cell, value) in enumerate(zip(row.cells, values)):
            tcpr = cell._tc.get_or_add_tcPr()
            tcw = OxmlElement("w:tcW")
            tcw.set(qn("w:w"), str(widths[c]))
            tcw.set(qn("w:type"), "dxa")
            tcpr.append(tcw)
            va = OxmlElement("w:vAlign")
            va.set(qn("w:val"), "center")
            tcpr.append(va)
            paragraph = cell.paragraphs[0]
            ppr = paragraph._p.get_or_add_pPr()
            sp = OxmlElement("w:spacing")
            sp.set(qn("w:line"), "247")
            sp.set(qn("w:lineRule"), "auto")
            ppr.append(sp)
            ind = OxmlElement("w:ind")
            ind.set(qn("w:left"), "0")
            ind.set(qn("w:firstLine"), "0")
            ppr.append(ind)
            if align and align[c] == "r" and r > 0:
                jc = OxmlElement("w:jc")
                jc.set(qn("w:val"), "right")
                ppr.append(jc)
            elif align and align[c] == "c":
                jc = OxmlElement("w:jc")
                jc.set(qn("w:val"), "center")
                ppr.append(jc)
            _rpr(paragraph.add_run("" if value is None else str(value)), bold=(r == 0), size=font_pt)
    # a small gap after the table so the next paragraph does not touch it
    spacer = _new_paragraph(doc, anchor)
    _ppr(spacer, 60, 240)
    return tbl
