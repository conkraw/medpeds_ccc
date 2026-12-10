"""Preview and save clinic visit counts into existing yearly progress."""

from __future__ import annotations

import base64
import hashlib
import json

import pandas as pd
import streamlit as st

from ccc import model as m


def _whole(value, label, *, optional=False):
    if value is None or pd.isna(value):
        if optional:
            return None
        raise m.ValidationError(f"Enter the {label}, or exclude that row.")
    if isinstance(value, bool):
        raise m.ValidationError(f"The {label} must be a whole number.")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise m.ValidationError(f"The {label} must be a whole number.") from None
    if not number.is_integer() or not 0 <= number <= 2**53 - 1:
        raise m.ValidationError(f"The {label} must be a nonnegative whole number.")
    return int(number)


def _reviewed_rows(edited: pd.DataFrame, originals: list[dict], mappings: dict,
                   years: dict) -> list[dict]:
    """Only the reviewed counts and confirmed identities reach the model."""
    source = {row["row_id"]: row for row in originals}
    result = []
    for values in edited.to_dict("records"):
        if not values.get("Include"):
            continue
        row_id = values.get("row_id")
        if row_id not in source:
            raise m.ValidationError("The clinic preview has changed. Read the PDF again.")
        original = source[row_id]
        resident_id = mappings.get(row_id)
        if not resident_id or resident_id.startswith("__"):
            raise m.ValidationError("Match each included name to a resident, or exclude that row.")
        if not values.get("Reviewed"):
            raise m.ValidationError("Check the flagged rows against the PDF and select Reviewed, or exclude those rows.")
        adult = _whole(values.get("Adult visits"), "adult visit count")
        pediatric = _whole(values.get("Pediatric visits"), "pediatric visit count")
        total = _whole(values.get("PDF total"), "PDF total", optional=True)
        if total is not None and adult + pediatric != total:
            raise m.ValidationError("Adult and pediatric counts must add up to the PDF total. Correct the numbers in the preview, or clear the total if it is not available.")
        if not years.get(row_id) or years[row_id] == "__choose__":
            raise m.ValidationError("Choose the training year for each included resident.")
        result.append({"row_id": row_id, "resident_id": resident_id,
                       "resident_name": original["resident_name"], "year_id": years[row_id],
                       "adult_clinic_count": adult, "pediatric_clinic_count": pediatric})
    return result


def _finish_saved_clinic_upload(state: dict) -> None:
    """Retire a failed upload only after its exact candidate was saved."""
    marker = st.session_state.get("clinic_upload_pending_save")
    if not marker or st.session_state.get("pending_save"):
        return
    st.session_state.pop("clinic_upload_pending_save", None)
    expected = set(marker.get("audit_ids", []))
    saved = {event["id"] for event in state.get("audit", [])}
    preview = st.session_state.get("clinic_upload_preview")
    if (expected and expected <= saved and isinstance(preview, dict)
            and preview.get("token") == marker["token"]):
        st.session_state.pop("clinic_upload_preview", None)
        st.session_state["clinic_upload_generation"] = max(
            st.session_state.get("clinic_upload_generation", 0), marker["generation"]) + 1


def render_clinic_upload(state: dict, store) -> None:
    from ccc.ui import _actor, _escape, _permission, _persist, _resident_labels, _today
    from ccc.clinic_import import apply_clinic_import, plan_clinic_import, training_year_options
    from ccc.clinic_pdf import parse_clinic_pdf

    if store is None or not _permission("review"):
        st.caption("A reviewer or administrator can upload clinic counts.")
        return
    if not state["residents"]:
        st.info("Add the resident roster before uploading clinic counts.")
        return
    _finish_saved_clinic_upload(state)
    pending = bool(st.session_state.get("pending_save"))
    st.caption("Upload the Med Peds Clinic List PDF. Adult and pediatric completed visits fill the clinic tallies in Yearly progress and the resident reports.")
    generation = st.session_state.get("clinic_upload_generation", 0)
    uploaded = st.file_uploader("Add clinic counts PDF", type=["pdf"],
                                key=f"clinic_file_{generation}", disabled=pending)
    if uploaded is None:
        st.session_state.pop("clinic_upload_preview", None)
        return
    data = uploaded.getvalue()
    if len(data) > 15 * 1024 * 1024:
        st.error("Use a clinic PDF smaller than 15 MB.")
        st.session_state.pop("clinic_upload_preview", None)
        return
    digest = hashlib.sha256(data).hexdigest()
    token = hashlib.sha256((digest + uploaded.name).encode()).hexdigest()[:16]
    preview = st.session_state.get("clinic_upload_preview")
    if not isinstance(preview, dict) or preview.get("token") != token:
        st.session_state.pop("clinic_upload_preview", None)
        preview = None
    if st.button("Read clinic counts", key="clinic_read_" + token, type="primary", disabled=pending):
        try:
            with st.spinner("Reading the clinic table..."):
                result = parse_clinic_pdf(data, uploaded.name)
            preview = {"token": token, "sha256": digest, "filename": uploaded.name, **result}
            st.session_state["clinic_upload_preview"] = preview
        except m.ValidationError as exc:
            st.session_state.pop("clinic_upload_preview", None)
            st.error(str(exc))
            return
        except Exception:
            st.session_state.pop("clinic_upload_preview", None)
            st.error("The clinic table could not be read. Try a clearer PDF export.")
            return
    if not preview:
        return
    rows = preview["rows"]
    if not rows:
        st.info("No clinic count rows were found in this PDF.")
        return
    default_date = m.parse_date(preview.get("date_hint")) or _today(state)
    as_of = st.date_input("Clinic counts through", value=default_date, key="clinic_date_" + token,
                          help="Use the date represented by these year-to-date counts.", disabled=pending).isoformat()
    if preview.get("date_hint_source"):
        st.caption("The suggested date comes from " + str(preview["date_hint_source"]) + ". Change it if the counts cover a different date.")
    else:
        st.caption("No reporting date was found. Set the date represented by these counts.")
    for warning in preview.get("warnings", []):
        st.caption(str(warning))
    if st.checkbox("Show uploaded clinic report", key="clinic_show_pdf_" + token):
        try:
            from streamlit_pdf import pdf_viewer
            uri = "data:application/pdf;base64," + base64.b64encode(data).decode("ascii")
            pdf_viewer(uri, height=520, key="clinic_pdf_view_" + token)
        except Exception:
            st.download_button("Open original clinic PDF", data, "clinic_report.pdf", "application/pdf",
                               key="clinic_original_" + token)

    labels = _resident_labels(state["residents"])
    roster_ids = sorted(labels, key=lambda rid: labels[rid].casefold())
    options = ["__choose__", *roster_ids, "__skip__"]
    auto = {row["row_id"]: m.match_resident(state, row["resident_name"]) for row in rows}
    missing = [row for row in rows if not auto[row["row_id"]]]
    matched = [row for row in rows if auto[row["row_id"]]]
    mappings = {}

    def choose_name(row):
        row_id = row["row_id"]
        key = "clinic_match_" + token + "_" + row_id
        if st.session_state.get(key) not in options:
            st.session_state.pop(key, None)
        initial = auto[row_id] or "__choose__"
        mappings[row_id] = st.selectbox(
            _escape(row["resident_name"]), options, index=options.index(initial), key=key,
            format_func=lambda rid: "Choose a resident" if rid == "__choose__" else
            "Skip this row" if rid == "__skip__" else labels[rid], disabled=pending)

    if missing:
        with st.expander("Match clinic report names", expanded=True):
            st.caption("Choose the resident for a different spelling or middle name, or skip the row.")
            for row in missing:
                suggestions = m.resident_name_suggestions(state, row["resident_name"])
                if suggestions:
                    st.caption("Possible match: " + ", ".join(_escape(labels[rid]) for rid in suggestions))
                choose_name(row)
    if matched:
        with st.expander("Review matched names"):
            for row in matched:
                choose_name(row)
    remember = st.checkbox("Remember these clinic report names", value=True, key="clinic_remember_" + token,
                           disabled=pending)

    years = {}
    year_labels = {}
    year_errors = []
    mapped = [row for row in rows if mappings.get(row["row_id"]) in labels]
    with st.expander("Training years for these counts"):
        st.caption("The report date selects the training year. Choose a saved year if more than one matches.")
        for row in mapped:
            row_id, rid = row["row_id"], mappings[row["row_id"]]
            try:
                choices = training_year_options(state, rid, as_of)
                lookup = {item["year_id"]: item for item in choices}
                if not choices:
                    raise m.ValidationError("No training year covers this report date. Check the date or the resident's training dates in Yearly progress.")
                ids = list(lookup)
                if len(ids) > 1:
                    ids.insert(0, "__choose__")
                key = f"clinic_year_{token}_{row_id}_{rid}_{as_of}_{state['revision']}"
                chosen = st.selectbox("Training year for " + _escape(labels[rid]), ids, key=key,
                                      format_func=lambda value, items=lookup: "Choose a training year" if value == "__choose__" else items[value]["label"], disabled=pending)
                years[row_id] = chosen
                year_labels[row_id] = lookup.get(chosen, {}).get("label", "Choose training year")
            except m.ValidationError as exc:
                year_errors.append(labels[rid] + ": " + str(exc))
                year_labels[row_id] = "Check training dates"

    st.caption(f"{len(mapped)} of {len(rows)} rows matched to your roster. Edit any numbers below before saving.")
    if any(row.get("issues") for row in rows):
        st.warning("Some numbers need a visual check. Correct them using the PDF, then select Reviewed for those rows.")
        with st.expander("Rows that need checking"):
            for row in rows:
                if row.get("issues"):
                    st.text(row["resident_name"] + ": " + " ".join(row["issues"]))
    table = []
    for row in rows:
        row_id = row["row_id"]
        values = {"row_id": row_id, "Include": mappings[row_id] != "__skip__",
                  "Source name": row["resident_name"], "Resident": labels.get(mappings[row_id], "Choose a resident"),
                  "Training year": year_labels.get(row_id, ""),
                  "Adult visits": row.get("adult_clinic_count"), "Pediatric visits": row.get("pediatric_clinic_count"),
                  "PDF total": row.get("total"), "Reviewed": not bool(row.get("issues"))}
        # The editor key changes when saved records change. Retain the user's
        # corrected cells across a failed save and a reload of those records.
        values.update(preview.get("edited_cells", {}).get(row_id, {}))
        if mappings[row_id] == "__skip__":
            values["Include"] = False
        table.append(values)
    frame = pd.DataFrame(table)
    for column in ("Adult visits", "Pediatric visits", "PDF total"):
        frame[column] = pd.array(frame[column], dtype="Int64")
    editor_context = hashlib.sha256(json.dumps([token, as_of, mappings, years, state["revision"]], sort_keys=True).encode()).hexdigest()[:16]
    edited = st.data_editor(frame, hide_index=True, width="stretch", num_rows="fixed",
                            key="clinic_counts_" + editor_context,
                            disabled=True if pending else ["row_id", "Source name", "Resident", "Training year"],
                            column_config={"row_id": None,
                                           "Include": st.column_config.CheckboxColumn("Include"),
                                           "Reviewed": st.column_config.CheckboxColumn("Reviewed"),
                                           **{column: st.column_config.NumberColumn(column, min_value=0, step=1, format="%d")
                                              for column in ("Adult visits", "Pediatric visits", "PDF total")}})
    st.caption("Only adult and pediatric completed visits are saved. No-shows, cancellations and visit-day counts are excluded. These totals replace the counts for their date instead of being added to prior uploads.")
    proposals = []
    reviewed = []
    problem = ""
    try:
        reviewed = _reviewed_rows(edited, rows, mappings, years)
        if reviewed:
            proposals = plan_clinic_import(state, reviewed, as_of)
    except m.ValidationError as exc:
        problem = str(exc)
    if problem:
        st.info(problem)
    if year_errors:
        with st.expander("Training dates to check", expanded=True):
            for error in year_errors:
                st.info(error)
    if proposals:
        with st.expander("Changes to saved clinic totals"):
            st.dataframe(pd.DataFrame([{"Resident": proposal["roster_name"],
                                        "Year": f"PGY{proposal['pgy']} ({proposal['academic_year']})",
                                        "Prior adult": proposal["previous_adult"],
                                        "Adult in PDF": proposal["adult_clinic_count"],
                                        "Prior pediatric": proposal["previous_pediatric"],
                                        "Pediatric in PDF": proposal["pediatric_clinic_count"],
                                        "Action": proposal["action"]} for proposal in proposals]),
                         hide_index=True, width="stretch")
    save = st.button("Save clinic counts", type="primary", key="clinic_save_" + token,
                     disabled=pending or bool(problem) or not reviewed)
    if save:
        try:
            candidate = apply_clinic_import(state, reviewed, as_of, _actor(),
                source_info={"filename": preview["filename"], "sha256": preview["sha256"], "method": preview["method"]},
                remember_aliases=remember)
            if candidate == state:
                st.info("These clinic counts are already saved.")
            elif _persist(candidate, store, f"Clinic counts saved for {len(reviewed)} residents through {as_of}."):
                st.session_state.pop("clinic_upload_preview", None)
                st.session_state.pop("clinic_upload_pending_save", None)
                st.session_state["clinic_upload_generation"] = generation + 1
                st.rerun()
            elif st.session_state.get("pending_save", {}).get("state") is candidate:
                editable = ("Include", "Adult visits", "Pediatric visits", "PDF total", "Reviewed")
                preview["edited_cells"] = {
                    row["row_id"]: {key: row[key] for key in editable}
                    for row in edited.to_dict("records")}
                prior_audit = {event["id"] for event in state.get("audit", [])}
                st.session_state["clinic_upload_pending_save"] = {
                    "token": token, "generation": generation,
                    "audit_ids": [event["id"] for event in candidate.get("audit", [])
                                  if event["id"] not in prior_audit]}
        except m.ValidationError as exc:
            st.error(str(exc))
