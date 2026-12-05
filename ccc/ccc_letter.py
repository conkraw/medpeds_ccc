"""Resident CCC letters using the supplied institutional Word templates.

The selected review supplies the summary and checkpoint. Template selection
uses an explicit concerns choice, never keywords or the presence of a summary.
The template's letterhead, images, closing, and fixed wording are retained.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
import re
from zoneinfo import ZoneInfo
from zipfile import BadZipFile, ZipFile

from lxml import etree

from ccc import model as m
from ccc.reports import DEFAULT_PROGRAM_NAME, _text
from ccc.semiannual import LETTER_CONCERNS_OPTIONS


TEMPLATE_DIRECTORY = Path(__file__).resolve().parents[1] / "templates" / "ccc_letters"
TEMPLATE_FILES = {
    "concerns": "my_concerns.docx",
    "midyear": "my_pgy1_to_4_no_concerns.docx",
    "year_end": "eoy_pgy1_to_3_no_concerns.docx",
    "graduating": "eoy_pgy4.docx",
}
_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_XML = "http://www.w3.org/XML/1998/namespace"
_NS = {"w": _W}
_CCC_TOKEN = re.compile(r"\[?CCC_TEXT\]?", re.IGNORECASE)
_STORY = re.compile(r"word/(?:document|header\d+|footer\d+)\.xml\Z")


def _review_context(resident: dict, review: dict) -> tuple[dict, dict]:
    if (not isinstance(resident, dict) or not resident.get("id")
            or not isinstance(review, dict) or review.get("resident_id") != resident["id"]):
        raise m.ValidationError("Choose a saved review belonging to this resident.")
    if type(review.get("pgy")) is not int or review["pgy"] not in range(1, 5) or review.get("half") not in m.HALVES:
        raise m.ValidationError("Choose a PGY1 through PGY4 midyear or end-of-year review.")
    fields = review.get("fields", {})
    if not isinstance(fields, dict):
        raise m.ValidationError("The saved review has invalid answers. Open the review before preparing its letter.")
    profile = resident
    if review.get("status") == "Final":
        profile = review.get("snapshot_resident")
        if not isinstance(profile, dict) or profile.get("id") != resident["id"]:
            raise m.ValidationError(
                "This finalized review is missing its preserved resident details. Restore the saved review before preparing its letter.")
    return profile, fields


def template_filename(review: dict, concerns: str) -> str:
    """Return only a known bundled template for an explicit concerns choice."""
    if concerns not in LETTER_CONCERNS_OPTIONS:
        raise m.ValidationError("Choose Concerns or No concerns for the CCC letter.")
    if (not isinstance(review, dict) or type(review.get("pgy")) is not int
            or review["pgy"] not in range(1, 5) or review.get("half") not in m.HALVES):
        raise m.ValidationError("Choose a PGY1 through PGY4 midyear or end-of-year review.")
    if concerns == "Concerns":
        return TEMPLATE_FILES["concerns"]
    if review["half"] == "Midyear":
        return TEMPLATE_FILES["midyear"]
    return TEMPLATE_FILES["graduating" if review["pgy"] == 4 else "year_end"]


def _letter_day(value: date | str | None) -> date:
    if value is None:
        return datetime.now(ZoneInfo("America/New_York")).date()
    if type(value) is date:
        return value
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise m.ValidationError("Choose a valid letter date.")


def _resident_name(profile: dict) -> str:
    # The notebook prefers its supplied generic name, then the resident name.
    for key in ("generic_name", "name", "subject_name", "Subject Name", "resident_name", "Resident Name"):
        value = _text(profile.get(key))
        if value and value.casefold() not in {"n/a", "na", "none", "nan"}:
            return " ".join(value.split())
    raise m.ValidationError("Enter the resident's name before preparing the CCC letter.")


def _summary(review: dict, fields: dict) -> str:
    if "ccc_summary" in fields:
        value = fields["ccc_summary"]
    else:
        checkpoint = f"r{review['pgy']}" + ("my" if review["half"] == "Midyear" else "eoy")
        value = fields.get(f"ccc_concerns_{checkpoint}", "")
    if value is not None and not isinstance(value, str):
        raise m.ValidationError("Enter the Med-Peds CCC review as text before preparing its letter.")
    result = _text(value)
    if not result:
        raise m.ValidationError("Enter the Med-Peds CCC review before preparing its letter.")
    return result


def _text_nodes(paragraph) -> list:
    """Text owned by this paragraph, excluding nested textbox paragraphs."""
    return [node for node in paragraph.iter(f"{{{_W}}}t")
            if next(node.iterancestors(f"{{{_W}}}p"), None) is paragraph]


def _set_node_text(node, value: str) -> None:
    node.text = value
    if value.startswith(" ") or value.endswith(" "):
        node.set(f"{{{_XML}}}space", "preserve")
    else:
        node.attrib.pop(f"{{{_XML}}}space", None)


def _replace_tokens(paragraph, replacements: dict[str, str]) -> bool:
    """Replace literal tokens across runs without changing other run properties."""
    nodes = _text_nodes(paragraph)
    full = "".join(node.text or "" for node in nodes)
    pattern = re.compile("|".join(re.escape(token) for token in sorted(replacements, key=len, reverse=True)))
    matches = list(pattern.finditer(full))
    if not matches:
        return False
    boundaries = []
    offset = 0
    for node in nodes:
        length = len(node.text or "")
        boundaries.append((offset, offset + length, node))
        offset += length
    # Reverse order keeps all original positions valid, including when a name
    # itself contains a template token. Newly inserted text is never rescanned.
    for match in reversed(matches):
        affected = [(low, high, node) for low, high, node in boundaries
                    if low < match.end() and high > match.start()]
        first_low, _, first = affected[0]
        last_low, _, last = affected[-1]
        prefix = (first.text or "")[:match.start() - first_low]
        suffix = (last.text or "")[match.end() - last_low:]
        replacement = replacements[match.group()]
        if first is last:
            _set_node_text(first, prefix + replacement + suffix)
        else:
            _set_node_text(first, prefix + replacement)
            for _, _, node in affected[1:-1]:
                _set_node_text(node, "")
            _set_node_text(last, suffix)
    return True


def _font_run(run) -> None:
    properties = run.find(f"{{{_W}}}rPr")
    if properties is None:
        properties = etree.Element(f"{{{_W}}}rPr")
        run.insert(0, properties)
    fonts = properties.find(f"{{{_W}}}rFonts")
    if fonts is None:
        fonts = etree.SubElement(properties, f"{{{_W}}}rFonts")
    for name in ("asciiTheme", "hAnsiTheme", "csTheme", "cstheme", "eastAsiaTheme"):
        fonts.attrib.pop(f"{{{_W}}}{name}", None)
    for name in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(f"{{{_W}}}{name}", "Times New Roman")
    for tag in ("sz", "szCs"):
        size = properties.find(f"{{{_W}}}{tag}")
        if size is None:
            size = etree.SubElement(properties, f"{{{_W}}}{tag}")
        size.set(f"{{{_W}}}val", "24")


def _replace_ccc_paragraph(paragraph, summary: str) -> None:
    """Match the notebook: replace the whole token paragraph with summary lines."""
    parent = paragraph.getparent()
    position = parent.index(paragraph)
    properties = paragraph.find(f"{{{_W}}}pPr")
    for line in summary.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not line.strip():
            continue
        replacement = etree.Element(f"{{{_W}}}p")
        if properties is not None:
            replacement.append(deepcopy(properties))
        run = etree.SubElement(replacement, f"{{{_W}}}r")
        _font_run(run)
        text = etree.SubElement(run, f"{{{_W}}}t")
        _set_node_text(text, line.strip())
        parent.insert(position, replacement)
        position += 1
    parent.remove(paragraph)


def _empty_paragraph(paragraph) -> bool:
    """Identify spacing-only paragraphs without deleting drawings or fields."""
    for child in paragraph:
        if child.tag == f"{{{_W}}}pPr":
            continue
        if child.tag != f"{{{_W}}}r":
            return False
        for item in child:
            if item.tag == f"{{{_W}}}rPr":
                continue
            if item.tag != f"{{{_W}}}t" or (item.text or "").strip():
                return False
    return True


def _keep_closing_together(document) -> None:
    """Avoid source trailing blanks and an orphaned name below the signature.

    The original signature drawing is anchored in its body paragraph after
    Sincerely. Keeping this block together moves the drawing with its name.
    """
    body = document.find(f"{{{_W}}}body")
    if body is None:
        return
    for child in reversed(list(body)):
        if child.tag == f"{{{_W}}}sectPr":
            continue
        if child.tag != f"{{{_W}}}p" or not _empty_paragraph(child):
            break
        body.remove(child)
    paragraphs = body.findall(f"{{{_W}}}p")
    beginning = next((index for index, paragraph in enumerate(paragraphs)
                      if "".join(node.text or "" for node in _text_nodes(paragraph)).strip() == "Sincerely,"), None)
    if beginning is None:
        return
    closing = paragraphs[beginning:]
    for index, paragraph in enumerate(closing):
        properties = paragraph.find(f"{{{_W}}}pPr")
        if properties is None:
            properties = etree.Element(f"{{{_W}}}pPr")
            paragraph.insert(0, properties)
        keep_lines = properties.find(f"{{{_W}}}keepLines")
        if keep_lines is None:
            keep_lines = etree.SubElement(properties, f"{{{_W}}}keepLines")
        keep_lines.set(f"{{{_W}}}val", "1")
        keep_next = properties.find(f"{{{_W}}}keepNext")
        if index < len(closing) - 1:
            if keep_next is None:
                keep_next = etree.SubElement(properties, f"{{{_W}}}keepNext")
            keep_next.set(f"{{{_W}}}val", "1")
        elif keep_next is not None:
            properties.remove(keep_next)


def build_ccc_letter(resident: dict, review: dict, *, concerns: str | None = None,
                     letter_date: date | str | None = None,
                     program_name: str = DEFAULT_PROGRAM_NAME) -> bytes:
    """Build one editable letter using only the selected review's CCC summary.

    Both Date placeholders use letter_date, matching the supplied notebook.
    program_name remains accepted for compatibility, but the supplied
    institutional wording and letterhead are not rewritten.
    """
    profile, fields = _review_context(resident, review)
    choice = fields.get("ccc_letter_concerns") if concerns is None else concerns
    if not isinstance(choice, str) or choice not in LETTER_CONCERNS_OPTIONS:
        raise m.ValidationError("Choose Concerns or No concerns for the CCC letter.")
    filename = template_filename(review, choice)
    summary = _summary(review, fields)
    name = _resident_name(profile)
    day = _letter_day(letter_date)
    replacements = {"xxx": name, "Date": f"{day.strftime('%B')} {day.day}, {day.year}",
                    "Month of Year": day.strftime("%B %Y"), "Month of  Year": day.strftime("%B %Y")}
    try:
        template = (TEMPLATE_DIRECTORY / filename).read_bytes()
    except OSError:
        raise m.ValidationError(f"CCC letter template unavailable: templates/ccc_letters/{filename}. Check that this exact file is committed to the app repository (not the data repository).") from None
    try:
        with ZipFile(BytesIO(template)) as source:
            stories = {}
            blocks = []
            for member in source.namelist():
                if not _STORY.fullmatch(member):
                    continue
                root = etree.fromstring(source.read(member), etree.XMLParser(resolve_entities=False, no_network=True))
                stories[member] = root
                for paragraph in root.iter(f"{{{_W}}}p"):
                    text = "".join(node.text or "" for node in _text_nodes(paragraph))
                    blocks.extend([paragraph] * len(_CCC_TOKEN.findall(text)))
            if len(blocks) != 1:
                raise m.ValidationError("The selected CCC letter template must contain exactly one CCC_TEXT block.")
            modified = {"word/document.xml"}
            # Replace template labels before inserting any resident summary,
            # so literal Date/xxx/CCC_TEXT words in user text remain unchanged.
            for member, root in stories.items():
                for paragraph in root.iter(f"{{{_W}}}p"):
                    if _replace_tokens(paragraph, replacements):
                        modified.add(member)
                if blocks[0].getroottree().getroot() is root:
                    modified.add(member)
            _replace_ccc_paragraph(blocks[0], summary)
            _keep_closing_together(stories["word/document.xml"])
            for run in stories["word/document.xml"].iter(f"{{{_W}}}r"):
                _font_run(run)
            output = BytesIO()
            with ZipFile(output, "w") as destination:
                for member in source.infolist():
                    data = (etree.tostring(stories[member.filename], xml_declaration=True,
                                           encoding="UTF-8", standalone=True)
                            if member.filename in modified else source.read(member.filename))
                    destination.writestr(member, data)
            return output.getvalue()
    except m.ValidationError:
        raise
    except (BadZipFile, KeyError, ValueError, etree.XMLSyntaxError):
        raise m.ValidationError("The CCC letter template could not be read. Install the complete updated app package.") from None
