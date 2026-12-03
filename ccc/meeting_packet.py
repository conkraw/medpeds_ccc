"""Plan and collate resident reports into one private, in-memory PDF.

The UI builds each resident's normal CCC Word report and converts it using the
existing local converter. This module orders those reports and copies their
PDF pages without reformatting the resident's assessment or evidence.
"""

from __future__ import annotations

from copy import deepcopy
from io import BytesIO
import re
import unicodedata
from typing import Any

from ccc import model as m


class PacketError(m.ValidationError):
    """An actionable packet error without parser output or resident details."""


def _fold(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value).casefold()
    return " ".join("".join(char for char in decomposed if not unicodedata.combining(char)).split())


def _name_order(name: str) -> tuple[str, str, str]:
    # This is display ordering only. Resident selection always uses saved IDs.
    name = re.sub(r",?\s+(?:M\.?D\.?|D\.?O\.?|MBBS|Ph\.?D\.?)\s*$", "", name.strip(), flags=re.I)
    if "," in name:
        surname, given = name.split(",", 1)
    else:
        parts = name.split()
        while len(parts) > 1 and parts[-1].rstrip(".").casefold() in {"jr", "sr", "ii", "iii", "iv"}:
            parts.pop()
        surname = parts[-1] if parts else ""
        given = " ".join(parts[:-1])
    return _fold(surname), _fold(given), _fold(name)


def pgy_label(pgy: int) -> str:
    if pgy in range(1, 5):
        return f"PGY{pgy}"
    return "Completed training" if pgy > 4 else "Not started"


def plan_packet(state: dict, resident_ids: list[str], cutoff: Any, *,
                review_ids: dict[str, str] | None = None, period_start: Any = None) -> list[dict]:
    """Resolve every selected resident and sort by report PGY, then surname.

    A saved-review packet requires one explicit review ID per resident. It
    never substitutes current evidence for a missing saved review or skips a
    selected resident. Returned records are detached from the saved state.
    """
    cutoff = m.iso_date(cutoff, "Packet evidence cutoff")
    shared_start = m.iso_date(period_start, "Reporting period starts") if period_start is not None else None
    if shared_start and shared_start > cutoff:
        raise PacketError("The reporting period must start on or before the packet date.")
    if shared_start and review_ids is not None:
        raise PacketError("Saved CCC reviews use their own dates. Turn off the shared reporting start date.")
    if not isinstance(resident_ids, (list, tuple)) or not resident_ids:
        raise PacketError("Choose at least one resident for the meeting packet.")
    if any(not isinstance(identifier, str) or not identifier for identifier in resident_ids):
        raise PacketError("Choose residents from the saved roster.")
    if len(set(resident_ids)) != len(resident_ids):
        raise PacketError("Each resident can appear only once in a meeting packet.")
    if review_ids is not None and (not isinstance(review_ids, dict) or set(review_ids) != set(resident_ids)):
        raise PacketError("Choose one saved CCC review for every selected resident.")

    entries = []
    for identifier in resident_ids:
        matches = [resident for resident in state["residents"] if resident["id"] == identifier]
        if len(matches) != 1:
            raise PacketError("A selected resident is no longer in the roster. Choose the residents again.")
        resident = deepcopy(matches[0])
        review = None
        name = str(resident.get("name", "")).strip()
        if review_ids is None:
            training_start = m.iso_date(resident.get("start_date"), "Resident training start")
            if training_start > cutoff:
                raise PacketError("A selected resident has not started by the packet date. Choose a later date or remove that resident.")
            start = shared_start or training_start
            end = cutoff
            pgy = m.current_pgy(resident, cutoff)
        else:
            selected_review = review_ids.get(identifier)
            if not isinstance(selected_review, str) or not selected_review:
                raise PacketError("Choose one saved CCC review for every selected resident.")
            reviews = [item for item in state["reviews"] if item.get("id") == selected_review
                       and item.get("resident_id") == identifier]
            if len(reviews) != 1:
                raise PacketError("A selected review does not belong to that resident or is no longer available. Choose the saved reviews again.")
            review = deepcopy(reviews[0])
            start = m.iso_date(review.get("period_start"), "Review period starts")
            end = m.iso_date(review.get("period_end"), "Review evidence cutoff")
            meeting = m.iso_date(review.get("review_date"), "Review meeting date")
            if start > end or meeting < end:
                raise PacketError("A selected review has invalid dates. Correct its review dates before preparing the packet.")
            if end > cutoff or meeting > cutoff:
                raise PacketError("A selected review is after the packet date. Choose a later date or an earlier saved review.")
            pgy = review.get("pgy")
            if type(pgy) is not int or pgy not in range(1, 5) or review.get("status") not in {"Draft", "Final"}:
                raise PacketError("A selected review has an invalid training year or status. Open that review before preparing the packet.")
            if review["status"] == "Final":
                profile = review.get("snapshot_resident")
                if (not isinstance(profile, dict) or profile.get("id") != identifier
                        or not isinstance(review.get("snapshot"), list)):
                    raise PacketError("A finalized review is missing its preserved resident details or evidence. Check that review before preparing the packet.")
                name = str(profile.get("name", "")).strip()
        if not name:
            raise PacketError("A selected report has no resident name. Check the saved resident or review.")
        entries.append({"resident_id": identifier, "resident": resident, "name": name,
                        "pgy": pgy, "pgy_label": pgy_label(pgy), "period_start": start,
                        "period_end": end, "review": review})
    return sorted(entries, key=lambda entry: (entry["pgy"], *_name_order(entry["name"]), entry["resident_id"]))


def merge_packet(entries: list[dict], pdfs: list[bytes], *, duplex: bool = False) -> dict:
    """Copy complete report PDFs in planned order, with optional sheet padding.

    No cover or divider pages are added. Each resident starts a new page.
    Duplex mode inserts a blank page only between residents when required for
    the next resident to begin on the front of a sheet. The returned page
    ranges describe report pages and exclude those blank separator pages.
    """
    if (not isinstance(entries, (list, tuple)) or not entries or not isinstance(pdfs, (list, tuple))
            or len(entries) != len(pdfs)):
        raise PacketError("Every selected resident needs a complete report before the meeting packet can be prepared.")
    if type(duplex) is not bool:
        raise PacketError("Choose whether the packet will be printed on both sides.")
    required = {"resident_id", "name", "pgy", "pgy_label"}
    if any(not isinstance(entry, dict) or not required.issubset(entry)
           or not isinstance(entry["resident_id"], str) or not entry["resident_id"]
           or not isinstance(entry["name"], str) or not entry["name"]
           or type(entry["pgy"]) is not int or entry["pgy"] < 1
           or entry["pgy_label"] != pgy_label(entry["pgy"]) for entry in entries):
        raise PacketError("The packet selection has changed. Choose the residents and prepare the packet again.")
    if len({entry["resident_id"] for entry in entries}) != len(entries):
        raise PacketError("Each resident can appear only once in a meeting packet.")
    if any(entries[index]["pgy"] > entries[index + 1]["pgy"] for index in range(len(entries) - 1)):
        raise PacketError("The packet order has changed. Choose the residents and prepare the packet again.")
    if any(not isinstance(data, bytes) or not re.match(rb"%PDF-[12]\.\d", data)
           or b"%%EOF" not in data[-1024:] for data in pdfs):
        raise PacketError("One resident's report could not be read as a complete PDF. Prepare the meeting packet again.")

    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        raise PacketError("PDF packet support is not installed. Update requirements.txt and restart the app.") from None

    writer = PdfWriter()
    readers = []
    rows = []
    groups = {}
    try:
        # Validate every page tree before combining any resident report.
        for data in pdfs:
            reader = PdfReader(BytesIO(data), strict=True)
            if reader.is_encrypted or not reader.pages:
                raise ValueError("Unavailable pages")
            readers.append(reader)
        for index, (entry, reader) in enumerate(zip(entries, readers)):
            first = len(writer.pages)
            for page in reader.pages:
                writer.add_page(page)
            last = len(writer.pages)
            group = groups.get(entry["pgy"])
            if group is None:
                group = writer.add_outline_item(entry["pgy_label"], first, bold=True)
                groups[entry["pgy"]] = group
            writer.add_outline_item(entry["name"], first, parent=group)
            rows.append({"resident_id": entry["resident_id"], "name": entry["name"],
                         "pgy_label": entry["pgy_label"], "start_page": first + 1,
                         "end_page": last, "pages": last - first})
            if duplex and index + 1 < len(entries) and last % 2:
                box = writer.pages[-1].mediabox
                writer.add_blank_page(width=float(box.width), height=float(box.height))
        writer.add_metadata({"/Title": "Med-Peds CCC meeting packet", "/Producer": "Med-Peds CCC"})
        output = BytesIO()
        writer.write(output)
        payload = output.getvalue()
        page_count = len(writer.pages)
        # Check the final page tree without invoking another conversion.
        complete = PdfReader(BytesIO(payload), strict=True)
        if len(complete.pages) != page_count:
            raise ValueError("Incomplete packet")
        complete.close()
        return {"pdf": payload, "rows": rows, "page_count": page_count}
    except Exception:
        raise PacketError("The PDF reports could not be combined. Prepare the meeting packet again. No partial packet was created.") from None
    finally:
        writer.close()
        for reader in readers:
            reader.close()
