"""Apply reviewed clinic counts to dated annual progress in one transaction.

PDF parsing and matching belong to the upload interface. This module accepts
explicit roster IDs and retains the existing annual-progress version format.
It never writes files, contacts storage, or changes finalized review snapshots.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import PurePath
import re
from typing import Any

from ccc import annual
from ccc import model as m


COUNT_KEYS = ("adult_clinic_count", "pediatric_clinic_count")
_DATE_MAP = "clinic_count_dates"


def _validate_progress(state: dict) -> None:
    """Validate optional count provenance before using it to carry values."""
    annual.validate_state_progress(state)
    for entry in state.get("annual_progress", []):
        for snapshot in [*entry.get("versions", []), entry]:
            if _DATE_MAP not in snapshot:
                continue
            dates = snapshot[_DATE_MAP]
            if (not isinstance(dates, dict)
                    or any(key not in COUNT_KEYS for key in dates)
                    or any(not isinstance(value, str)
                           or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)
                           or m.parse_date(value) is None
                           or not snapshot["period_start"] <= value <= snapshot["as_of"]
                           for value in dates.values())):
                raise m.ValidationError("The saved clinic count dates are invalid. Check the annual progress entry before importing.")


def training_year_options(state: dict, resident_id: str, as_of: Any) -> list[dict]:
    """Return saved years covering the count date, or one date-derived year."""
    cutoff = m.iso_date(as_of, "Clinic counts through")
    resident = m.resident_by_id(state, resident_id)
    _validate_progress(state)
    if cutoff < resident["start_date"]:
        raise m.ValidationError("The clinic count date is before this resident's training start.")
    entries = [entry for entry in state.get("annual_progress", [])
               if entry["resident_id"] == resident_id
               and entry["period_start"] <= cutoff <= entry["period_end"]]
    if not entries:
        # A present-day PGY override must not relabel a historical export.
        pgy = m.current_pgy({**resident, "pgy_override": None}, cutoff)
        if pgy not in range(1, 5):
            raise m.ValidationError("Add this resident's training year in Yearly progress before importing these clinic counts.")
        entries = [annual.default_progress(resident, pgy, cutoff)]
    result = []
    for entry in sorted(entries, key=lambda item: (item["period_start"], item["pgy"], item["academic_year"])):
        result.append({"year_id": entry.get("id", "new"), "pgy": entry["pgy"],
                       "academic_year": entry["academic_year"], "period_start": entry["period_start"],
                       "period_end": entry["period_end"],
                       "label": f"PGY{entry['pgy']} ({entry['academic_year']}) · {entry['period_start']} to {entry['period_end']}"})
    return result


def _target(state: dict, row: dict, cutoff: str) -> tuple[dict, dict | None]:
    resident_id = row["resident_id"]
    options = training_year_options(state, resident_id, cutoff)
    if row.get("year_id"):
        options = [option for option in options if option["year_id"] == row["year_id"]]
    if row.get("pgy") is not None:
        if type(row["pgy"]) is not int or row["pgy"] not in range(1, 5):
            raise m.ValidationError("Choose PGY1 through PGY4 for the clinic counts.")
        options = [option for option in options if option["pgy"] == row["pgy"]]
    if len(options) != 1:
        raise m.ValidationError("Choose the saved training year for this resident's clinic counts.")
    target = options[0]
    old = next((entry for entry in state.get("annual_progress", [])
                if entry["resident_id"] == resident_id and entry["id"] == target["year_id"]), None)
    return target, old


def _timeline(entry: dict | None) -> tuple[dict[str, dict], set[tuple[str, str]]]:
    """Select the current value set at each date and retain explicit clears."""
    timeline = {}
    clears = set()
    previous = {key: None for key in COUNT_KEYS}
    snapshots = [*entry.get("versions", []), entry] if entry else []
    for _, snapshot in sorted(enumerate(snapshots), key=lambda item: (item[1]["as_of"], item[0])):
        observed = snapshot["as_of"]
        for key in COUNT_KEYS:
            value = snapshot["fields"].get(key)
            if value is None and previous[key] is not None:
                clears.add((observed, key))
            elif value is not None:
                clears.discard((observed, key))
            previous[key] = value
        timeline[observed] = {key: deepcopy(value) for key, value in snapshot.items() if key != "versions"}
    return timeline, clears


def _merged_timeline(old: dict | None, counts: dict, cutoff: str) -> tuple[dict[str, dict], bool, list[str]]:
    original, clears = _timeline(old)
    timeline = deepcopy(original)
    point = timeline.get(cutoff)
    if point and all(point["fields"].get(key) == value for key, value in counts.items()):
        return timeline, False, []
    preceding = [item for observed, item in timeline.items() if observed <= cutoff]
    base = deepcopy(preceding[-1]) if preceding else {"fields": {key: None for key in annual.FIELD_LABELS}}
    base["as_of"] = cutoff
    base["fields"].update(counts)
    base.setdefault(_DATE_MAP, {}).update({key: cutoff for key in COUNT_KEYS})
    timeline[cutoff] = base
    carrying = set(COUNT_KEYS)
    kept = set()
    for observed in sorted(date for date in original if date > cutoff):
        snapshot = timeline[observed]
        source_dates = snapshot.get(_DATE_MAP, {})
        for key in list(carrying):
            value = original[observed]["fields"].get(key)
            source_date = source_dates.get(key)
            known_earlier_import = bool(m.parse_date(source_date) and source_date <= cutoff)
            if (observed, key) in clears or (value is not None and not known_earlier_import):
                carrying.remove(key)
                kept.add(key)
                continue
            snapshot["fields"][key] = counts[key]
            snapshot.setdefault(_DATE_MAP, {})[key] = cutoff
    return timeline, True, sorted(kept)


def plan_clinic_import(state: dict, rows: list[dict], as_of: Any) -> list[dict]:
    """Validate the whole reviewed batch and describe each proposed update."""
    cutoff = m.iso_date(as_of, "Clinic counts through")
    if not isinstance(rows, list) or len(rows) > 250:
        raise m.ValidationError("Choose up to 250 clinic count rows to import.")
    _validate_progress(state)
    result = []
    used = set()
    for row in rows:
        if not isinstance(row, dict):
            raise m.ValidationError("Review the clinic count rows before saving.")
        if row.get("include") is False or not row.get("resident_id"):
            continue
        resident_id = row["resident_id"]
        resident = m.resident_by_id(state, resident_id)
        if resident_id in used:
            raise m.ValidationError("More than one PDF row is assigned to the same resident. Keep one row or correct the resident matches.")
        used.add(resident_id)
        counts = {key: annual._numeric(key, row.get(key)) for key in COUNT_KEYS}
        if any(value is None for value in counts.values()):
            raise m.ValidationError("Enter both adult and pediatric clinic counts for every selected resident. Use zero only when the report records zero.")
        target, old = _target(state, row, cutoff)
        timeline, changed, kept = _merged_timeline(old, counts, cutoff)
        current = timeline[max(timeline)]
        old_timeline, _ = _timeline(old)
        previous = old_timeline[max(old_timeline)]["fields"] if old_timeline else {}
        action = ("Already saved" if not changed else
                  "Add dated history and keep newer totals" if len(kept) == 2 else
                  "Update available yearly totals" if kept else "Update yearly totals")
        result.append({"resident_id": resident_id,
                       "resident_name": str(row.get("resident_name") or "").strip(),
                       "roster_name": resident["name"], **target, "as_of": cutoff, **counts,
                       "previous_adult": previous.get("adult_clinic_count"),
                       "previous_pediatric": previous.get("pediatric_clinic_count"),
                       "current_adult": current["fields"].get("adult_clinic_count"),
                       "current_pediatric": current["fields"].get("pediatric_clinic_count"),
                       "newer_fields_kept": kept, "action": action, "changed": changed})
    if not result:
        raise m.ValidationError("Choose at least one matched resident to save clinic counts.")
    return result


def _source_info(value: dict | None) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise m.ValidationError("The clinic upload details are invalid. Read the PDF again.")
    result = {}
    if "filename" in value:
        if not isinstance(value["filename"], str):
            raise m.ValidationError("The clinic upload filename is invalid.")
        result["filename"] = PurePath(value["filename"].replace("\\", "/")).name[:240]
    if "sha256" in value:
        if not isinstance(value["sha256"], str) or not re.fullmatch(r"[0-9a-fA-F]{64}", value["sha256"]):
            raise m.ValidationError("The clinic upload fingerprint is invalid. Read the PDF again.")
        result["sha256"] = value["sha256"].lower()
    if "method" in value:
        if value["method"] not in {"text", "image"}:
            raise m.ValidationError("The clinic upload method is invalid.")
        result["method"] = value["method"]
    return result


def apply_clinic_import(state: dict, rows: list[dict], as_of: Any, actor: str,
                        source_info: dict | None = None, remember_aliases: bool = True) -> dict:
    """Return a candidate state with dated counts and confirmed aliases only."""
    proposals = plan_clinic_import(state, rows, as_of)
    source = _source_info(source_info)
    if type(remember_aliases) is not bool:
        raise m.ValidationError("Choose whether to remember the confirmed resident names.")
    result = deepcopy(state)
    if remember_aliases:
        for proposal in proposals:
            resident = m.resident_by_id(result, proposal["resident_id"])
            alias = proposal["resident_name"]
            known = {m.normalize_name(name) for name in [resident["name"], *resident.get("aliases", [])]}
            if m.normalize_name(alias) and m.normalize_name(alias) not in known:
                result = m.save_resident(result, {**resident, "aliases": [*resident.get("aliases", []), alias]}, actor)
    changed = []
    for proposal in proposals:
        if not proposal["changed"]:
            continue
        entries = result.setdefault("annual_progress", [])
        old = next((entry for entry in entries if entry["id"] == proposal["year_id"]), None)
        counts = {key: proposal[key] for key in COUNT_KEYS}
        timeline, _, _ = _merged_timeline(old, counts, proposal["as_of"])
        original, _ = _timeline(old)
        stamp = m.now_iso()
        identity = {key: proposal[key] for key in ("resident_id", "pgy", "academic_year", "period_start", "period_end")}
        identity.update(id=old["id"] if old else m.new_id(),
                        created_at=old.get("created_at", stamp) if old else stamp,
                        created_by=old.get("created_by", actor) if old else actor)
        versions = deepcopy(old.get("versions", [])) if old else []
        if old:
            versions.append({key: deepcopy(value) for key, value in old.items() if key != "versions"})
        last = max(timeline)
        for observed in sorted(timeline):
            item = {**timeline[observed], **identity, "as_of": observed,
                    "updated_at": stamp, "updated_by": actor}
            if observed == last:
                current = item
            elif observed not in original or item["fields"] != original[observed]["fields"] or item.get(_DATE_MAP) != original[observed].get(_DATE_MAP):
                versions.append(item)
        current["versions"] = versions
        if old:
            entries[entries.index(old)] = current
        else:
            entries.append(current)
        changed.append(proposal["resident_id"])
    if changed:
        m.with_audit(result, actor, "Clinic counts imported", resident_ids=changed,
                     as_of=m.iso_date(as_of), source=source)
    return m.validate_state(result)
