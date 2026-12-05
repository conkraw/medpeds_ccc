"""Resident discussion reports arranged by the program's semi-annual form.

Recorded evidence supports each question. Only saved review responses select
an answer or make a judgment about wellness, competency, or advancement.
"""

from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from io import BytesIO
import re
from typing import Any

from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from ccc import model as m
from ccc.annual import NARRATIVE_FIELDS
from ccc.ccc_summary import _context, _year_entries
from ccc.reports import _blank, _date, _fields, _iso, _new_document, _number, _text
from ccc.semiannual import QUESTIONS, SECTIONS


TITLE = "Med/Peds Resident Semi-Annual Review"


def _value(value: Any) -> str:
    if _blank(value):
        return ""
    number = _number(value)
    if number is not None:
        return str(int(number)) if number.is_integer() else f"{number:g}"
    return _text(value)


def _period(first: Any, last: Any) -> str:
    first, last = _iso(first), _iso(last)
    if first and last and first != last:
        return f"{_date(first)} to {_date(last)}"
    return _date(last or first) if (last or first) else ""


def _record_date(record: dict) -> str:
    covered = m.milestone_snapshot_period(record) if record.get("category") == "milestones" else None
    return covered[1] if covered else (_iso(record.get("date")) or _iso(record.get("period_end")))


def _record_value(record: dict) -> str:
    result = _value(record.get("value"))
    unit = _text(record.get("unit"))
    if result and unit:
        result += "%" if unit.casefold() in {"%", "percent", "percentage"} else f" {unit}"
    return result


def _record_period(record: dict) -> str:
    return _period(record.get("period_start"), record.get("period_end")) or (
        _date(_record_date(record)) if _record_date(record) else "")


def _label(doc: Any, label: str, value: Any, *, show_blank: bool = False) -> None:
    content = _text(value)
    if not content and not show_blank:
        return
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.add_run(label + ": ").bold = True
    p.add_run(content)


def _note(doc: Any, content: str) -> None:
    p = doc.add_paragraph(content)
    p.paragraph_format.space_after = Pt(4)
    for run in p.runs:
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(65, 65, 65)


def _borders(table: Any) -> None:
    properties = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        edge = OxmlElement(f"w:{side}")
        for key, value in (("val", "single"), ("sz", "4"), ("color", "CBD5DE")):
            edge.set(qn(f"w:{key}"), value)
        borders.append(edge)
    properties.append(borders)
    padding = OxmlElement("w:tblCellMar")
    for side, size in (("top", "70"), ("bottom", "70"), ("left", "90"), ("right", "90")):
        edge = OxmlElement(f"w:{side}")
        edge.set(qn("w:w"), size)
        edge.set(qn("w:type"), "dxa")
        padding.append(edge)
    properties.append(padding)


def _shade(cell: Any, color: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(shading)


def _question(doc: Any, question: dict) -> None:
    # A native heading keeps the question with its first response across a
    # page break. LibreOffice does not consistently honor that relationship
    # when the question is the final paragraph of a separate one-row table.
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    properties = p._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), "D9EAF7")
    properties.append(shading)
    borders = OxmlElement("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        edge = OxmlElement(f"w:{side}")
        for key, value in (("val", "single"), ("sz", "4"), ("color", "CBD5DE"), ("space", "3")):
            edge.set(qn(f"w:{key}"), value)
        borders.append(edge)
    properties.append(borders)
    run = p.add_run(f"{question['number']}. {question['text']}")
    run.bold = True
    run.font.size = Pt(10.5)


def _table(doc: Any, headers: list[str], rows: list[list[Any]], widths: list[float]) -> None:
    if not rows:
        return
    table = doc.add_table(rows=1, cols=len(headers))
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for column, width in zip(table.columns, widths):
        column.width = Inches(width)
    _borders(table)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for index, values in enumerate([headers, *rows]):
        row = table.rows[0] if index == 0 else table.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell, value, width in zip(row.cells, values, widths):
            cell.width = Inches(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = index == 0
            run = p.add_run(_text(value))
            run.font.size = Pt(9.5)
            run.bold = index == 0
            if index == 0:
                _shade(cell, "E8EFF5")
    spacer = doc.add_paragraph()
    spacer.paragraph_format.line_spacing = Pt(2)
    spacer.paragraph_format.space_after = Pt(2)


def _manual_response(doc: Any, question: dict, fields: dict) -> None:
    response_key, comments_key = question.get("response_key"), question.get("comments_key")
    if response_key:
        answer = _text(fields.get(response_key))
        options = question["options"]
        if answer and answer not in options:
            raise m.ValidationError("A saved semi-annual response is invalid. Open that checkpoint and save its answers again.")
        if len(options) == 2:
            p = doc.add_paragraph()
            p.paragraph_format.keep_with_next = bool(comments_key)
            p.add_run("Response: ").bold = True
            p.add_run("     ".join(f"[{'x' if answer == option else ' '}] {option}" for option in options))
        else:
            for index, option in enumerate(options):
                p = doc.add_paragraph(f"[{'x' if answer == option else ' '}] {option}")
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.keep_with_next = index < len(options) - 1 or bool(comments_key)
        if comments_key:
            _label(doc, "Discussion", fields.get(comments_key), show_blank=True)
    elif comments_key:
        p = doc.add_paragraph(_text(fields.get(comments_key)))
        p.paragraph_format.space_after = Pt(5)
        if not _text(fields.get(comments_key)):
            p.paragraph_format.space_before = Pt(4)


def _year_label(entry: dict) -> str:
    return f"PGY{entry['pgy']}\n{_text(entry.get('academic_year'))}"


def _natural_metric(value: str) -> tuple:
    match = re.fullmatch(r"(PC|MK|SBP|PBLI|PRO|ICS)(\d+)", value)
    if match:
        return (("PC", "MK", "SBP", "PBLI", "PRO", "ICS").index(match[1]), int(match[2]), "")
    return (6, 0, value.casefold())


def _metric(value: Any) -> str:
    original = _text(value)
    code = re.sub(r"[\s_-]+", "", original).upper()
    code = re.sub(r"^PROF(?=\d)", "PRO", code)
    return code if re.fullmatch(r"(?:PC|MK|SBP|PBLI|PRO|ICS)\d+", code) else original


def _milestones(doc: Any, records: list[dict]) -> None:
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for record in records:
        if record.get("category") == "milestones" and record.get("specialty") in {"Medicine", "Pediatrics"}:
            grouped[(record["specialty"], _metric(record.get("metric")))].append(record)
    if not grouped:
        return
    selected = {}
    multiple = False
    for key, group in grouped.items():
        latest = max(_record_date(record) for record in group)
        values = []
        for record in group:
            if _record_date(record) == latest:
                value = _value(record.get("value"))
                if not value:
                    value = _text((record.get("values") or {}).get("assessment_status"))
                if value and value not in values:
                    values.append(value)
        multiple = multiple or len(values) > 1
        selected[key] = (", ".join(values), _date(latest) if latest else "")
    rows = []
    for metric in sorted({key[1] for key in selected}, key=_natural_metric):
        medicine, med_date = selected.get(("Medicine", metric), ("", ""))
        pediatrics, peds_date = selected.get(("Pediatrics", metric), ("", ""))
        rows.append([metric, medicine, med_date, pediatrics, peds_date])
    _label(doc, "Milestones", "Most recent recorded result for each competency")
    _table(doc, ["Milestone", "Medicine", "As of", "Pediatrics", "As of"], rows,
           [1.05, 1.2, 1.8, 1.2, 1.85])
    if multiple:
        _note(doc, "More than one result on the most recent date is shown together for review.")


def _observed_encounters(doc: Any, entries: list[dict]) -> None:
    rows = []
    for entry in entries:
        fields = entry.get("fields", {})
        values = [fields.get(f"observed_encounter_{number}") for number in range(1, 5)]
        if any(type(value) is bool for value in values):
            detail = f"{sum(value is True for value in values)} completed, {sum(value is False for value in values)} not completed, {sum(value is None for value in values)} unrecorded"
        elif not _blank(fields.get("observed_encounters_completed")):
            detail = f"{_value(fields['observed_encounters_completed'])} recorded as completed"
        else:
            continue
        rows.append([_year_label(entry), detail, _date(entry["as_of"]) if _iso(entry.get("as_of")) else ""])
    if rows:
        _label(doc, "Observed encounters", "Recorded completion")
        _table(doc, ["Training year", "Completion", "As of"], rows, [1.2, 4.1, 1.8])


def _ite(doc: Any, entries: list[dict], fields: dict) -> None:
    rows = []
    keys = ("medicine_ite_score", "medicine_ite_percentile", "pediatrics_ite_score", "pediatrics_ite_expected_pass_rate")
    for entry in entries:
        values = entry.get("fields", {})
        if not any(not _blank(values.get(key)) for key in keys):
            continue
        rows.append([_year_label(entry), *[_value(values.get(key)) for key in keys],
                     _date(entry["as_of"]) if _iso(entry.get("as_of")) else ""])
    if rows:
        _table(doc, ["Training year", "Medicine ITE score", "Medicine percentile", "Pediatrics ITE score",
                     "Pediatrics expected pass rate (%)", "As of"], rows, [1.05, 1.05, 1.1, 1.05, 1.45, 1.4])
    for key, label in (("usmle_step1", "USMLE Step 1"), ("usmle_step2ck", "USMLE Step 2 CK"),
                       ("usmle_step3", "USMLE Step 3")):
        _label(doc, label, fields.get(key))


def _clinic(doc: Any, entries: list[dict]) -> None:
    rows = []
    for entry in entries:
        values = entry.get("fields", {})
        adult, pediatric = values.get("adult_clinic_count"), values.get("pediatric_clinic_count")
        if _blank(adult) and _blank(pediatric):
            continue
        rows.append([_year_label(entry), _value(adult), _value(pediatric),
                     _date(entry["as_of"]) if _iso(entry.get("as_of")) else ""])
    if rows:
        _table(doc, ["Training year", "Adult patient tally", "Pediatric patient tally", "As of"],
               rows, [1.3, 1.8, 2.0, 2.0])


def _latest_summaries(records: list[dict], category: str) -> list[dict]:
    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for record in records:
        if record.get("category") == category and record.get("record_mode") == "snapshot":
            grouped[(_text(record.get("specialty")), _text(record.get("metric")), _text(record.get("form")))].append(record)
    result = []
    for key in sorted(grouped):
        latest = max(_record_date(record) for record in grouped[key])
        distinct = set()
        for record in grouped[key]:
            marker = (_record_value(record), _record_period(record))
            if _record_date(record) == latest and marker not in distinct:
                result.append(record)
                distinct.add(marker)
    return result


def _procedures(doc: Any, records: list[dict], first: str, last: str) -> None:
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for record in records:
        if record.get("category") == "procedures" and record.get("record_mode", "event") != "snapshot":
            grouped[(_text(record.get("specialty")) or "Combined", _text(record.get("metric")))].append(record)
    if grouped:
        _label(doc, "Logged procedures", _period(first, last))
        rows = [[specialty, metric, str(len(group)), _date(max(_record_date(record) for record in group))]
                for (specialty, metric), group in sorted(grouped.items())]
        _table(doc, ["Specialty", "Procedure", "Log entries", "Most recent"], rows, [1.0, 3.55, 0.95, 1.6])
    summaries = _latest_summaries(records, "procedures")
    if summaries:
        _label(doc, "Latest procedure summaries", "")
        _note(doc, "Imported summary counts are shown separately from individual procedure entries.")
        _table(doc, ["Specialty", "Procedure", "Reported count", "Period"],
               [[record.get("specialty", ""), record.get("metric", ""), _value(record.get("value")), _record_period(record)]
                for record in summaries], [1.0, 2.75, 1.05, 2.3])


def _duty(doc: Any, records: list[dict], fields: dict) -> None:
    shifts = [record for record in records if record.get("category") == "duty_hours"
              and record.get("record_mode", "event") != "snapshot"]
    if shifts:
        dates = [_record_date(record) for record in shifts if _record_date(record)]
        amounts = [_number((record.get("values") or {}).get("reported_hours", record.get("value"))) for record in shifts]
        amounts = [value for value in amounts if value is not None and value >= 0]
        _label(doc, "Imported work-hour entries", str(len(shifts)))
        if dates:
            _label(doc, "Dates represented", _period(min(dates), max(dates)))
        if amounts:
            _label(doc, "Hours in these entries", _value(sum(amounts)))
    summaries = _latest_summaries(records, "duty_hours")
    if summaries:
        _table(doc, ["Specialty", "Measure", "Reported result", "Period"],
               [[record.get("specialty", ""), record.get("metric", ""), _record_value(record), _record_period(record)]
                for record in summaries], [1.0, 2.5, 1.2, 2.4])
    concerns = [record for record in records if record.get("category") == "duty_violations"
                and record.get("record_mode", "event") != "snapshot"]
    if concerns:
        grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for record in concerns:
            grouped[(_text(record.get("specialty")), _text(record.get("metric")))].append(record)
        _label(doc, "Reported work-hour concerns", str(len(concerns)))
        _table(doc, ["Specialty", "Reported concern", "Entries", "Dates represented"],
               [[specialty, metric, str(len(group)), _period(min(_record_date(r) for r in group), max(_record_date(r) for r in group))]
                for (specialty, metric), group in sorted(grouped.items())], [1.0, 2.6, 0.8, 2.7])
    concern_summaries = _latest_summaries(records, "duty_violations")
    if concern_summaries:
        _table(doc, ["Specialty", "Reported concern summary", "Reported result", "Period"],
               [[record.get("specialty", ""), record.get("metric", ""), _record_value(record), _record_period(record)]
                for record in concern_summaries], [1.0, 2.5, 1.2, 2.4])
    _label(doc, "Work-hour review notes", fields.get("duty_resolution_notes"))


def _attendance(doc: Any, records: list[dict]) -> None:
    summaries = _latest_summaries(records, "conferences")
    if summaries:
        rows = []
        for record in summaries:
            values = record.get("values") or {}
            result = _record_value(record)
            if not _blank(values.get("attended")) or not _blank(values.get("offered")):
                result += f"\n{_value(values.get('attended'))} attended / {_value(values.get('offered'))} offered"
            rows.append([record.get("specialty", ""), record.get("metric", ""), result.strip(), _record_period(record)])
        _label(doc, "Latest attendance summaries", "Recorded attendance")
        _table(doc, ["Specialty", "Educational activity", "Attendance", "Period"], rows, [1.0, 2.2, 1.5, 2.4])


def _supporting_evidence(doc: Any, number: int, ctx: Any, entries: list[dict], fields: dict) -> None:
    if number == 3:
        _label(doc, "Areas for growth", fields.get("areas_for_growth"))
        _label(doc, "Planned next steps", fields.get("action_plan"))
    elif number == 5:
        _milestones(doc, ctx.evidence)
        _observed_encounters(doc, entries)
        _label(doc, "Observed encounter feedback", fields.get("observed_encounters_notes"))
    elif number == 7:
        _label(doc, "Recorded rotations and learning experiences", fields.get("rotation_summary"))
    elif number == 8:
        coach = fields["coach_name"] if "coach_name" in fields else ctx.resident.get("coach_name")
        _label(doc, "Faculty coach", coach)
    elif number == 10:
        for key, label in (("abstracts", "Abstracts and presentations"), ("publications", "Publications and scholarship"),
                           ("advocacy", "Advocacy and service")):
            _label(doc, label, fields.get(key))
    elif number == 11:
        _duty(doc, ctx.evidence, fields)
    elif number == 13:
        _ite(doc, entries, fields)
    elif number == 15:
        _clinic(doc, entries)
    elif number == 16:
        _procedures(doc, ctx.cumulative, ctx.resident["start_date"], ctx.period_end)
    elif number == 17:
        _label(doc, "Recorded CCC assessment", fields.get("ccc_decision"))
    elif number == 19:
        _attendance(doc, ctx.evidence)
    elif number == 20:
        first_paragraph = len(doc.paragraphs)
        for key, label in NARRATIVE_FIELDS.items():
            _label(doc, label, fields.get(key), show_blank=True)
        for key, label in (("action_plan", "Action plan"), ("mentor", "Person supporting the plan"),
                           ("follow_up_date", "Follow-up date"), ("next_review_date", "Next review date")):
            _label(doc, label, fields.get(key), show_blank=True)
        # Keep the final summary and its next steps together whenever they
        # fit on a page. Long entries can still flow over more than one page.
        # The section and question headings already keep with the first item.
        summary_paragraphs = doc.paragraphs[first_paragraph:]
        for index, paragraph in enumerate(summary_paragraphs):
            paragraph.paragraph_format.keep_with_next = index < len(summary_paragraphs) - 1


def build_semiannual_report(
    resident: dict,
    records: list[dict],
    reviews: list[dict] | None = None,
    review: dict | None = None,
    period_start: str | None = None,
    period_end: str | None = None,
    program_name: str = "Medicine Pediatrics Residency",
    annual_progress: list[dict] | None = None,
) -> bytes:
    """Return the editable discussion form with essential recorded evidence.

    Annual progress should be selected through the cutoff with
    ``annual.progress_for``. Explicit Final reviews always use their own frozen
    evidence, resident profile, annual values and answers.
    """
    start = period_start or (review or {}).get("period_start") or resident.get("start_date")
    end = period_end or (review or {}).get("period_end")
    ctx = _context(resident, records, reviews or [], start, end, review, annual_progress)
    fields = deepcopy(_fields(ctx.manual_narrative_review))
    selected_review = ctx.manual_narrative_review
    if selected_review:
        checkpoint_suffix = f"r{selected_review['pgy']}{'my' if selected_review['half'] == 'Midyear' else 'eoy'}"
        for modern, legacy in (("overall_impression", "overall_imp"), ("areas_for_growth", "areas_for_growth"),
                               ("patterns_over_time", "patterns"), ("ccc_summary", "ccc_concerns")):
            if modern not in fields:
                fields[modern] = fields.get(f"{legacy}_{checkpoint_suffix}", "")
    entries = _year_entries(ctx)
    doc = _new_document(TITLE, program_name)
    doc.styles["Title"].font.size = Pt(17)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.0
    doc.styles["Normal"].paragraph_format.space_after = Pt(4)
    doc.styles["Heading 1"].font.size = Pt(12)
    doc.styles["Heading 1"].paragraph_format.space_before = Pt(8)
    doc.styles["Heading 1"].paragraph_format.space_after = Pt(5)
    footer = doc.sections[0].footer.paragraphs[0]
    footer.runs[0].text = "Confidential educational record. Page "
    _label(doc, "Resident", ctx.resident.get("name"), show_blank=True)
    chosen = ctx.manual_narrative_review
    checkpoint = (f"PGY{chosen['pgy']} {chosen['half']} ({chosen['academic_year']})" if chosen else
                  f"PGY{ctx.pgy}")
    _label(doc, "Review", checkpoint)
    _label(doc, "Meeting date", _date(chosen["review_date"]) if chosen and _iso(chosen.get("review_date")) else "", show_blank=True)
    _label(doc, "Evidence period", _period(ctx.period_start, ctx.period_end))
    if ctx.final:
        _note(doc, "This review uses the information preserved when it was finalized.")
    previous_section = 0
    for question in QUESTIONS:
        if question["section"] != previous_section:
            previous_section = question["section"]
            doc.add_heading(f"Section {previous_section}: {SECTIONS[previous_section - 1]}", 1)
        _question(doc, question)
        _supporting_evidence(doc, question["number"], ctx, entries, fields)
        _manual_response(doc, question, fields)
    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()
