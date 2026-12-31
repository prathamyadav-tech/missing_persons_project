"""
View Records — Dense, table-first case-management archive for missing persons and unidentified remains.
"""
import os
import streamlit as st
from database import (
    fetch_missing_persons,
    fetch_unidentified_bodies,
    archive_record,
    restore_record,
    delete_record_permanently,
    ARCHIVE_REASONS,
)
from style import (
    inject_custom_css,
    page_header,
    status_stamp,
    format_case_id,
    render_empty_state,
    html,
    escape,
    esc,
    BORDER,
    TEXT,
    MUTED,
    CRIMSON,
    SLATE,
    NEUTRAL_TINT,
)
from auth import require_login, render_sidebar_auth, get_current_user

st.set_page_config(page_title="Case Records Archive — Registry", layout="wide")
inject_custom_css()
render_sidebar_auth()
require_login()

current_user = get_current_user()
current_username = current_user["username"]
current_role = str(current_user["role"]).lower()
is_admin = current_role == "admin"


def _render_case_actions(table_name: str, record, case_code: str):
    """Render archive / restore / permanent delete controls enforcing role rules."""
    record_id = int(record["id"])
    is_archived = bool(record.get("is_archived", 0))
    can_archive = (
        current_role == "admin"
        or (table_name == "missing_persons" and current_role == "police")
        or (table_name == "unidentified_bodies" and current_role == "hospital")
    )

    st.markdown(html('<div class="case-divider"></div>'), unsafe_allow_html=True)

    if is_archived:
        arch_by = esc(record.get("archived_by") or "Unknown")
        arch_at = esc(record.get("archived_at") or "Unknown")
        arch_reason = esc(record.get("archive_reason") or "Not specified")
        st.markdown(
            html(
                f"""
                <div style="background: {NEUTRAL_TINT}; border: 1px solid {BORDER}; border-left: 4px solid {SLATE}; border-radius: 6px; padding: 0.75rem 1rem; margin-bottom: 0.8rem;">
                <div class="eyebrow" style="color: {SLATE}; margin-bottom: 0.25rem;">ARCHIVED CASE RECORD</div>
                <div style="font-size: 0.84rem; color: {TEXT}; line-height: 1.5;">
                <strong>Archived by:</strong> {arch_by} &bull; <strong>At:</strong> {arch_at}<br/>
                <strong>Reason:</strong> {arch_reason}
                </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        if is_admin:
            if st.button(
                "Restore record",
                key=f"restore_btn_{table_name}_{record_id}",
                type="secondary",
            ):
                try:
                    restore_record(table_name, record_id, current_username, current_role)
                    st.success(f"Case {case_code} restored to active registry.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not restore record: {exc}")
    elif can_archive:
        with st.expander("Close this case", expanded=False):
            st.caption("Closing archives the case without deleting history or changing its prior status.")
            selected_reason = st.selectbox(
                "Closure / archive reason",
                ARCHIVE_REASONS,
                key=f"archive_reason_{table_name}_{record_id}",
            )
            final_reason = selected_reason
            if selected_reason == "Other":
                extra = st.text_input(
                    "Optional detail",
                    placeholder="Specify reason (optional)",
                    key=f"archive_reason_other_{table_name}_{record_id}",
                )
                if extra.strip():
                    final_reason = extra.strip()

            confirmed_close = st.checkbox(
                f"I confirm I want to close and archive {case_code}.",
                key=f"archive_confirm_{table_name}_{record_id}",
            )
            if st.button(
                "Close case",
                key=f"archive_btn_{table_name}_{record_id}",
                disabled=not confirmed_close,
            ):
                try:
                    archive_record(table_name, record_id, current_username, current_role, final_reason)
                    st.success(f"Case {case_code} closed and archived.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not close case: {exc}")

    if is_admin:
        with st.expander("Permanent delete", expanded=False):
            st.markdown(
                html(
                    f"""
                    <div style="background: #FEF2F2; border: 1px solid #FECACA; border-left: 4px solid {CRIMSON}; border-radius: 4px; padding: 0.65rem 0.9rem; margin-bottom: 0.7rem; font-size: 0.82rem; color: #7F1D1D;">
                    <strong>Irreversible action:</strong> Permanently removes {esc(case_code)}, its linked match rows, and its photo file inside uploads/.
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            typed_confirm = st.text_input(
                "Type DELETE to confirm permanent removal",
                key=f"perm_delete_input_{table_name}_{record_id}",
                placeholder="DELETE",
            )
            if st.button(
                "Permanently delete record",
                key=f"perm_delete_btn_{table_name}_{record_id}",
                disabled=typed_confirm.strip() != "DELETE",
            ):
                try:
                    result = delete_record_permanently(
                        table_name, record_id, current_username, current_role
                    )
                    msg = f"Permanently deleted {case_code} ({result['matches_deleted']} linked match row(s) removed)."
                    if result.get("photo_refused"):
                        msg += " Photo path was outside uploads/ and was not deleted."
                    elif result.get("photo_deleted"):
                        msg += " Photo file removed from disk."
                    st.success(msg)
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not permanently delete record: {exc}")

page_header(
    title="Central Case Records Archive",
    subtitle="Unified repository of law enforcement missing person reports and hospital unidentified remains entries.",
    jurisdiction="CASE MANAGEMENT INDEX // ARCHIVE"
)

tab1, tab2 = st.tabs(["Missing Persons Registry", "Unidentified Remains Registry"])

# ============================================================
# TAB 1: MISSING PERSONS ARCHIVE
# ============================================================
with tab1:
    show_archived_mp = False
    if is_admin:
        show_archived_mp = st.toggle(
            "Show archived records",
            value=False,
            key="show_archived_mp",
        )
    df_missing = fetch_missing_persons(include_archived=show_archived_mp)

    if df_missing.empty:
        render_empty_state(
            headline="NO MISSING PERSON RECORDS ON FILE",
            message="No missing person inquiries are currently registered in the database. Open the Police Desk intake form to file an initial missing person case.",
            action_label="Open Police Intake Form",
            action_link="Police_Form"
        )
    else:
        # Record count as headline number
        archived_mp_count = int(df_missing["is_archived"].sum()) if "is_archived" in df_missing.columns else 0
        active_mp_count = len(df_missing) - archived_mp_count
        extra_mp = f" ({archived_mp_count} archived shown)" if show_archived_mp else ""
        headline_html = f"""
        <div style="font-family: 'Newsreader', serif; font-size: 1.55rem; font-weight: 700; color: {TEXT}; margin-bottom: 0.8rem;">
        <span class="case-id" style="color: {CRIMSON}; font-size: 1.65rem; font-weight: 800;">{active_mp_count}</span> Active Missing Person Case Files{esc(extra_mp)}
        </div>
        """
        st.markdown(html(headline_html), unsafe_allow_html=True)

        # Filter bar
        f_col1, f_col2, f_col3 = st.columns([1.5, 2.5, 1.8], gap="medium")
        with f_col1:
            status_filter = st.selectbox(
                "Status Filter",
                ["All Statuses", "Open", "Matched", "Resolved"],
                key="filter_status_mp"
            )
        with f_col2:
            search_query = st.text_input(
                "Search Case Files",
                placeholder="Search by name, location, officer, or marks...",
                key="search_query_mp"
            )
        with f_col3:
            gender_filter = st.selectbox(
                "Gender Filter",
                ["All Genders", "Male", "Female", "Other"],
                key="gender_filter_mp"
            )

        # Apply filtering in-memory
        filtered_df = df_missing.copy()
        if status_filter != "All Statuses":
            filtered_df = filtered_df[filtered_df["status"] == status_filter]
        if gender_filter != "All Genders":
            filtered_df = filtered_df[filtered_df["gender"] == gender_filter]
        if search_query.strip():
            q = search_query.strip().lower()
            mask = (
                filtered_df["name"].astype(str).str.lower().str.contains(q) |
                filtered_df["last_seen_location"].astype(str).str.lower().str.contains(q) |
                filtered_df["reported_by"].astype(str).str.lower().str.contains(q) |
                filtered_df["distinguishing_marks"].astype(str).str.lower().str.contains(q)
            )
            filtered_df = filtered_df[mask]

        if filtered_df.empty:
            render_empty_state(
                headline="NO MATCHING CASE FILES FOUND",
                message=f"No missing person records match your current filters (Status: '{status_filter}', Query: '{search_query}'). Reset filters to inspect all active records.",
                action_label="Reset Search Filters",
                action_link="View_Records"
            )
        else:
            # Format official case ID
            filtered_df["Case ID"] = filtered_df["id"].apply(lambda x: format_case_id(x, prefix="MP"))
            if show_archived_mp and "is_archived" in filtered_df.columns:
                filtered_df["Record State"] = filtered_df["is_archived"].apply(
                    lambda x: "Archived" if bool(x) else "Active"
                )

            cols_to_show = [
                "Case ID", "status", "name", "age", "gender", "height_cm",
                "last_seen_location", "last_seen_date", "reported_by"
            ]
            if show_archived_mp and "Record State" in filtered_df.columns:
                cols_to_show.insert(2, "Record State")
            available_cols = [c for c in cols_to_show if c in filtered_df.columns]
            display_df = filtered_df[available_cols].rename(columns={
                "status": "Status",
                "name": "Subject Name",
                "age": "Age",
                "gender": "Gender",
                "height_cm": "Height (cm)",
                "last_seen_location": "Last Seen Location",
                "last_seen_date": "Date Reported",
                "reported_by": "Reporting Authority",
            })

            st.caption(f"Displaying {len(display_df)} filtered case records.")
            st.dataframe(display_df, use_container_width=True, hide_index=True)

            # Case Dossier Inspector (contained inside a clean st.container(border=True))
            st.write("")
            st.markdown(html('<div class="folder-tab">CASE DOSSIER INSPECTOR</div>'), unsafe_allow_html=True)
            with st.container(border=True):
                case_options = {
                    f"{format_case_id(r['id'], prefix='MP')} — {r['name']} ({r['age']} yrs, {r['gender']}) [{r['status']}]"
                    + (" [ARCHIVED]" if bool(r.get("is_archived", 0)) else ""): r
                    for _, r in filtered_df.iterrows()
                }

                selected_case_str = st.selectbox("Select case record to inspect full file:", list(case_options.keys()), key="inspect_mp")
                selected_record = case_options[selected_case_str]
                case_code = format_case_id(selected_record['id'], prefix='MP')
                esc_code = escape(case_code)
                esc_name = escape(selected_record['name'])
                esc_gender = escape(selected_record['gender'])
                esc_location = escape(selected_record['last_seen_location'])
                esc_date = escape(selected_record['last_seen_date'])
                esc_reported = escape(selected_record.get('reported_by') or 'Not recorded')
                esc_marks = escape(selected_record.get('distinguishing_marks') or 'None noted on intake')
                esc_clothing = escape(selected_record.get('clothing_description') or 'None noted on intake')
                height_str = f"{selected_record['height_cm']} cm" if selected_record.get('height_cm') else "Not recorded on intake"

                c_photo, c_details = st.columns([1, 2.4], gap="large")

                with c_photo:
                    st_photo_header = f"""
                    <div style="border: 1px solid {BORDER}; border-radius: 6px; padding: 0.8rem; background: #FFFFFF; margin-bottom: 0.5rem;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.6rem;">
                            <span class="case-id" style="font-weight: 800;">{esc_code}</span>
                            {status_stamp(selected_record['status'])}
                        </div>
                    </div>
                    """
                    st.markdown(html(st_photo_header), unsafe_allow_html=True)

                    photo_p = selected_record.get("photo_path")
                    if photo_p and os.path.exists(photo_p):
                        try:
                            st.image(photo_p, use_container_width=True)
                        except Exception:
                            st.caption("(photo file corrupted or unreadable)")
                    else:
                        no_photo_html = f"""
                        <div style="height: 180px; background: {NEUTRAL_TINT}; border: 1.5px dashed {BORDER}; border-radius: 4px; display: flex; flex-direction: column; align-items: center; justify-content: center; color: {MUTED}; font-size: 0.8rem; text-align: center; padding: 1rem;">
                            <span class="case-id">[ NO PHOTO ON FILE ]</span>
                        </div>
                        """
                        st.markdown(html(no_photo_html), unsafe_allow_html=True)

                with c_details:
                    details_table_html = f"""
                    <table class="kv-table">
                    <tr><td>Legal Subject Name</td><td><strong>{esc_name}</strong></td></tr>
                    <tr><td>Age & Gender</td><td>{esc(selected_record['age'])} years &bull; {esc_gender}</td></tr>
                    <tr><td>Recorded Stature</td><td>{esc(height_str)}</td></tr>
                    <tr><td>Last Seen Specifics</td><td>{esc_location} (Reported: {esc_date})</td></tr>
                    <tr><td>Reporting Jurisdiction</td><td>{esc_reported}</td></tr>
                    <tr><td>Distinguishing Marks</td><td>{esc_marks}</td></tr>
                    <tr><td>Clothing & Personal Effects</td><td>{esc_clothing}</td></tr>
                    </table>
                    """
                    st.markdown(html(details_table_html), unsafe_allow_html=True)

                _render_case_actions("missing_persons", selected_record, case_code)


# ============================================================
# TAB 2: UNIDENTIFIED REMAINS ARCHIVE
# ============================================================
with tab2:
    show_archived_ub = False
    if is_admin:
        show_archived_ub = st.toggle(
            "Show archived records",
            value=False,
            key="show_archived_ub",
        )
    df_unidentified = fetch_unidentified_bodies(include_archived=show_archived_ub)

    if df_unidentified.empty:
        render_empty_state(
            headline="NO UNIDENTIFIED REMAINS ON FILE",
            message="No unidentified mortuary records are currently registered in the database. Open the Hospital Desk intake form to log recovered remains.",
            action_label="Open Hospital Intake Form",
            action_link="Hospital_Form"
        )
    else:
        archived_ub_count = int(df_unidentified["is_archived"].sum()) if "is_archived" in df_unidentified.columns else 0
        active_ub_count = len(df_unidentified) - archived_ub_count
        extra_ub = f" ({archived_ub_count} archived shown)" if show_archived_ub else ""
        headline_ub_html = f"""
        <div style="font-family: 'Newsreader', serif; font-size: 1.55rem; font-weight: 700; color: {TEXT}; margin-bottom: 0.8rem;">
        <span class="case-id" style="color: {CRIMSON}; font-size: 1.65rem; font-weight: 800;">{active_ub_count}</span> Unidentified Remains Files on Record{esc(extra_ub)}
        </div>
        """
        st.markdown(html(headline_ub_html), unsafe_allow_html=True)

        f_col1, f_col2, f_col3 = st.columns([1.5, 2.5, 1.8], gap="medium")
        with f_col1:
            status_filter_ub = st.selectbox(
                "Status Filter",
                ["All Statuses", "Open", "Matched", "Resolved"],
                key="filter_status_ub"
            )
        with f_col2:
            search_query_ub = st.text_input(
                "Search Remains Files",
                placeholder="Search by recovery location, facility, or marks...",
                key="search_query_ub"
            )
        with f_col3:
            gender_filter_ub = st.selectbox(
                "Gender Filter",
                ["All Genders", "Male", "Female", "Other", "Unknown"],
                key="gender_filter_ub"
            )

        filtered_ub = df_unidentified.copy()
        if status_filter_ub != "All Statuses":
            filtered_ub = filtered_ub[filtered_ub["status"] == status_filter_ub]
        if gender_filter_ub != "All Genders":
            filtered_ub = filtered_ub[filtered_ub["gender"] == gender_filter_ub]
        if search_query_ub.strip():
            q = search_query_ub.strip().lower()
            mask = (
                filtered_ub["found_location"].astype(str).str.lower().str.contains(q) |
                filtered_ub["reported_by"].astype(str).str.lower().str.contains(q) |
                filtered_ub["distinguishing_marks"].astype(str).str.lower().str.contains(q)
            )
            filtered_ub = filtered_ub[mask]

        if filtered_ub.empty:
            render_empty_state(
                headline="NO MATCHING REMAINS RECORDS",
                message=f"No unidentified remains records match your current filters (Status: '{status_filter_ub}', Query: '{search_query_ub}').",
                action_label="Reset Search Filters",
                action_link="View_Records"
            )
        else:
            filtered_ub["Case ID"] = filtered_ub["id"].apply(lambda x: format_case_id(x, prefix="UB"))
            if show_archived_ub and "is_archived" in filtered_ub.columns:
                filtered_ub["Record State"] = filtered_ub["is_archived"].apply(
                    lambda x: "Archived" if bool(x) else "Active"
                )

            cols_to_show_ub = [
                "Case ID", "status", "approx_age", "gender", "height_cm",
                "found_location", "found_date", "reported_by"
            ]
            if show_archived_ub and "Record State" in filtered_ub.columns:
                cols_to_show_ub.insert(2, "Record State")
            available_cols_ub = [c for c in cols_to_show_ub if c in filtered_ub.columns]
            display_df_ub = filtered_ub[available_cols_ub].rename(columns={
                "status": "Status",
                "approx_age": "Approx Age",
                "gender": "Observed Gender",
                "height_cm": "Estimated Height (cm)",
                "found_location": "Recovery Location",
                "found_date": "Date Brought In",
                "reported_by": "Admitting Mortuary / Facility",
            })

            st.caption(f"Displaying {len(display_df_ub)} filtered remains records.")
            st.dataframe(display_df_ub, use_container_width=True, hide_index=True)

            # Remains Dossier Inspector inside clean st.container(border=True)
            st.write("")
            st.markdown(html('<div class="folder-tab">REMAINS DOSSIER INSPECTOR</div>'), unsafe_allow_html=True)
            with st.container(border=True):
                case_options_ub = {
                    f"{format_case_id(r['id'], prefix='UB')} — {r['gender']} (~{r['approx_age'] or '?'} yrs) — {r['found_location']} [{r['status']}]"
                    + (" [ARCHIVED]" if bool(r.get("is_archived", 0)) else ""): r
                    for _, r in filtered_ub.iterrows()
                }

                selected_case_str_ub = st.selectbox("Select remains record to inspect full file:", list(case_options_ub.keys()), key="inspect_ub")
                selected_record_ub = case_options_ub[selected_case_str_ub]
                case_code_ub = format_case_id(selected_record_ub['id'], prefix='UB')
                esc_code_ub = escape(case_code_ub)
                esc_gender_ub = escape(selected_record_ub['gender'])
                esc_location_ub = escape(selected_record_ub['found_location'])
                esc_date_ub = escape(selected_record_ub['found_date'])
                esc_reported_ub = escape(selected_record_ub.get('reported_by') or 'Not recorded')
                esc_marks_ub = escape(selected_record_ub.get('distinguishing_marks') or 'None observed')
                esc_clothing_ub = escape(selected_record_ub.get('clothing_description') or 'None recovered')
                height_str_ub = f"{selected_record_ub['height_cm']} cm" if selected_record_ub.get('height_cm') else "Not recorded on intake"
                age_str_ub = f"~{selected_record_ub['approx_age']} years" if selected_record_ub.get('approx_age') else "Unknown"

                c_photo_ub, c_details_ub = st.columns([1, 2.4], gap="large")

                with c_photo_ub:
                    st_photo_ub_hdr = f"""
                    <div style="border: 1px solid {BORDER}; border-radius: 6px; padding: 0.8rem; background: #FFFFFF; margin-bottom: 0.5rem;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.6rem;">
                            <span class="case-id" style="font-weight: 800;">{esc_code_ub}</span>
                            {status_stamp(selected_record_ub['status'])}
                        </div>
                    </div>
                    """
                    st.markdown(html(st_photo_ub_hdr), unsafe_allow_html=True)

                    photo_p_ub = selected_record_ub.get("photo_path")
                    if photo_p_ub and os.path.exists(photo_p_ub):
                        try:
                            st.image(photo_p_ub, use_container_width=True)
                        except Exception:
                            st.caption("(photo file corrupted or unreadable)")
                    else:
                        no_photo_ub_html = f"""
                        <div style="height: 180px; background: {NEUTRAL_TINT}; border: 1.5px dashed {BORDER}; border-radius: 4px; display: flex; flex-direction: column; align-items: center; justify-content: center; color: {MUTED}; font-size: 0.8rem; text-align: center; padding: 1rem;">
                            <span class="case-id">[ NO PHOTO ON FILE ]</span>
                        </div>
                        """
                        st.markdown(html(no_photo_ub_html), unsafe_allow_html=True)

                with c_details_ub:
                    details_table_ub_html = f"""
                    <table class="kv-table">
                    <tr><td>Observed Demographics</td><td>{esc(age_str_ub)} &bull; {esc_gender_ub}</td></tr>
                    <tr><td>Estimated Stature</td><td>{esc(height_str_ub)}</td></tr>
                    <tr><td>Recovery Point & Date</td><td>{esc_location_ub} (Recovered: {esc_date_ub})</td></tr>
                    <tr><td>Admitting Facility</td><td>{esc_reported_ub}</td></tr>
                    <tr><td>Corporeal Marks / Scars</td><td>{esc_marks_ub}</td></tr>
                    <tr><td>Clothing & Personal Belongings</td><td>{esc_clothing_ub}</td></tr>
                    </table>
                    """
                    st.markdown(html(details_table_ub_html), unsafe_allow_html=True)

                _render_case_actions("unidentified_bodies", selected_record_ub, case_code_ub)
