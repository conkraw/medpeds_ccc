"""Longitudinal milestone matrices for the resident semi-annual review."""

from __future__ import annotations

from collections import defaultdict
import re
from typing import Any

from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from ccc.ccc_summary import _MILESTONE_DOMAINS, _fmt, _milestone_checkpoint
from ccc.reports import _blank, _text


def _metric(value: Any) -> str:
    code = re.sub(r"[\s_-]+", "", _text(value)).upper()
    code = re.sub(r"^PROF(?=\d)", "PRO", code)
    return code if re.fullmatch(r"(?:PC|MK|SBP|PBLI|PRO|ICS)\d+", code) else _text(value)


def _order(checkpoint: tuple[int, str, str]) -> tuple:
    pgy, academic, half = checkpoint
    return academic, pgy, half == "eoy"


def _label(checkpoint: tuple[int, str, str]) -> str:
    pgy, academic, half = checkpoint
    return f"PGY{pgy} {half.upper()}\n{academic}"


def _history(ctx: Any, entries: list[dict]) -> tuple[list[tuple], dict]:
    """Keep each checkpoint, selecting the latest result per competency.

    The report context supplies resident/date-filtered cumulative records.
    For Final reviews these come from the preserved cumulative snapshot.
    """
    groups: dict[tuple, list[tuple[str, str]]] = defaultdict(list)
    selected = ctx.narrative_review if ctx.explicit_review else None
    last_checkpoint = None
    if selected:
        last_checkpoint = (int(selected["pgy"]), str(selected["academic_year"]),
                           "my" if selected["half"] == "Midyear" else "eoy")
    for record in ctx.cumulative:
        if record.get("category") != "milestones" or record.get("specialty") not in _MILESTONE_DOMAINS:
            continue
        pgy, academic, half, observed = _milestone_checkpoint(record, ctx, entries)
        checkpoint = (pgy, academic, half)
        if not ctx.resident["start_date"] <= observed <= ctx.period_end:
            continue
        if last_checkpoint and _order(checkpoint) > _order(last_checkpoint):
            continue
        value = record.get("value")
        if _blank(value):
            value = (record.get("values") or {}).get("assessment_status", "")
        key = (record["specialty"], checkpoint, _metric(record.get("metric")))
        groups[key].append((observed, _fmt(value)))
    cells = {}
    for key, observations in groups.items():
        latest = max(observed for observed, _ in observations)
        # Keep equal-date disagreements rather than choose a record ID or
        # average distinct assessments. A later blank does not revive a score.
        values = sorted({value for observed, value in observations if observed == latest})
        cells[key] = (tuple(values), latest)
    checkpoints = sorted({key[1] for key in cells}, key=_order)
    return checkpoints, cells


def _shade(cell: Any, color: str) -> None:
    element = OxmlElement("w:shd")
    element.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(element)


def _cell(cell: Any, value: str, *, bold: bool = False, size: float = 7,
          white: bool = False, keep: bool = False) -> None:
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = keep
    p.paragraph_format.keep_together = True
    run = p.add_run(value)
    run.bold = bold
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(255, 255, 255) if white else RGBColor(0, 0, 0)


def _table(doc: Any, widths: list[float], rows: int) -> Any:
    table = doc.add_table(rows=rows, cols=len(widths))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for column, width in zip(table.columns, widths):
        column.width = Inches(width)
    for row in table.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell, width in zip(row.cells, widths):
            cell.width = Inches(width)
    properties = table._tbl.tblPr
    table_width = properties.find(qn("w:tblW"))
    table_width.set(qn("w:type"), "dxa")
    table_width.set(qn("w:w"), str(round(sum(widths) * 1440)))
    margins = OxmlElement("w:tblCellMar")
    for side, width in (("top", 45), ("bottom", 45), ("left", 12), ("right", 12)):
        margin = OxmlElement(f"w:{side}")
        margin.set(qn("w:w"), str(width))
        margin.set(qn("w:type"), "dxa")
        margins.append(margin)
    properties.append(margins)
    return table


def _note(doc: Any, text: str) -> None:
    p = doc.add_paragraph(text)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(4)
    for run in p.runs:
        run.font.size = Pt(8)


def add_milestone_history(doc: Any, ctx: Any, entries: list[dict]) -> None:
    checkpoints, cells = _history(ctx, entries)
    if ctx.limited_final_history:
        _note(doc, "Historical milestones are limited to the evidence preserved in this finalized review.")
    if not checkpoints:
        return
    section = doc.sections[-1]
    width = (section.page_width - section.left_margin - section.right_margin) / Inches(1)
    notes = []
    conflicts = False
    extras = []
    for specialty, domains in _MILESTONE_DOMAINS.items():
        metrics = [f"{domain.upper()}{number}" for domain, count in domains for number in range(1, count + 1)]
        table = _table(doc, [0.9] + [(width - 0.9) / len(metrics)] * len(metrics), 3 + len(checkpoints))
        title = table.cell(0, 0).merge(table.cell(0, len(metrics)))
        _shade(title, "D9EAF7")
        _cell(title, "MEDICINE MILESTONES" if specialty == "Medicine" else "PEDIATRIC MILESTONES",
              bold=True, size=8, keep=True)
        _cell(table.cell(1, 0), "Review", bold=True, keep=True)
        _shade(table.cell(1, 0), "EDEDED")
        offset = 1
        for domain, count in domains:
            group = table.cell(1, offset).merge(table.cell(1, offset + count - 1))
            _shade(group, "EDEDED")
            _cell(group, domain.upper(), bold=True, keep=True)
            for number in range(1, count + 1):
                cell = table.cell(2, offset + number - 1)
                _shade(cell, "000000")
                _cell(cell, str(number), bold=True, white=True, keep=True)
            offset += count
        _cell(table.cell(2, 0), "", keep=True)
        for row in table.rows[:3]:
            row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for index, checkpoint in enumerate(checkpoints, 3):
            _cell(table.cell(index, 0), _label(checkpoint), bold=True)
            for column, metric in enumerate(metrics, 1):
                values, observed = cells.get((specialty, checkpoint, metric), (("",), ""))
                conflicts = conflicts or len(values) > 1
                display = []
                for value in values:
                    # Long statuses or unusually precise numbers retain their
                    # exact text below the compact score grid.
                    if len(value) > 5:
                        marker = f"[{len(notes) + 1}]"
                        location = _label(checkpoint).replace("\n", " ")
                        notes.append(f"{marker} {specialty}, {location}, {metric}, {observed}: {value}")
                        display.append(marker)
                    else:
                        display.append(value or "x")
                _cell(table.cell(index, column), "\n".join(display))
        for (source_specialty, checkpoint, metric), (values, observed) in cells.items():
            if source_specialty == specialty and metric not in metrics:
                extras.append((specialty, checkpoint, metric, values, observed))
        spacer = doc.add_paragraph()
        spacer.paragraph_format.line_spacing = Pt(2)
        spacer.paragraph_format.space_after = Pt(2)
    _note(doc, "MY = midyear. EOY = end of year. x = no recorded result. Each cell shows the latest result recorded for that competency within that review period.")
    if conflicts:
        _note(doc, "Different results recorded on the same latest date are shown on separate lines in that cell.")
    for text in notes:
        _note(doc, text)
    for specialty, checkpoint, metric, values, observed in sorted(extras, key=lambda item: (item[0], _order(item[1]), item[2])):
        location = _label(checkpoint).replace("\n", " ")
        _note(doc, f"Additional milestone: {specialty}, {location}, {metric}, {observed}: {', '.join(value or 'x' for value in values)}")
