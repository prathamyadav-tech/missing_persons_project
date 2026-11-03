"""
View Records — Dense, table-first case-management archive for missing persons and unidentified remains.
"""
import os
import streamlit as st
import pandas as pd
from database import fetch_missing_persons, fetch_unidentified_bodies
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
    SLATE,
    CRIMSON,
    NEUTRAL_TINT,
)
from auth import require_login, render_sidebar_auth

st.set_page_config(page_title="Case Records Archive — Registry", layout="wide")
inject_custom_css()
render_sidebar_auth()
require_login()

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
    df_missing = fetch_missing_persons()

    if df_missing.empty:
        render_empty_state(
            headline="NO MISSING PERSON RECORDS ON FILE",
            message="No missing person inquiries are currently registered in the database. Open the Police Desk intake form to file an initial missing person case.",
            action_label="Open Police Intake Form",
            action_link="Police_Form"
        )
    else:
        # Record count as headline number
        headline_html = f"""
        <div style="font-family: 'Newsreader', serif; font-size: 1.55rem; font-weight: 700; color: {TEXT}; margin-bottom: 0.8rem;">
            <span class="case-id" style="color: {CRIMSON}; font-size: 1.65rem; font-weight: 800;">{len(df_missing)}</span> Active Missing Person Case Files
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

            cols_to_show = [
                "Case ID", "status", "name", "age", "gender", "height_cm",
                "last_seen_location", "last_seen_date", "reported_by"
            ]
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
                    f"{format_case_id(r['id'], prefix='MP')} — {r['name']} ({r['age']} yrs, {r['gender']}) [{r['status']}]": r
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


# ============================================================
# TAB 2: UNIDENTIFIED REMAINS ARCHIVE
# ============================================================
with tab2:
    df_unidentified = fetch_unidentified_bodies()

    if df_unidentified.empty:
        render_empty_state(
            headline="NO UNIDENTIFIED REMAINS ON FILE",
            message="No unidentified mortuary records are currently registered in the database. Open the Hospital Desk intake form to log recovered remains.",
            action_label="Open Hospital Intake Form",
            action_link="Hospital_Form"
        )
    else:
        headline_ub_html = f"""
        <div style="font-family: 'Newsreader', serif; font-size: 1.55rem; font-weight: 700; color: {TEXT}; margin-bottom: 0.8rem;">
            <span class="case-id" style="color: {CRIMSON}; font-size: 1.65rem; font-weight: 800;">{len(df_unidentified)}</span> Unidentified Remains Files on Record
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

            cols_to_show_ub = [
                "Case ID", "status", "approx_age", "gender", "height_cm",
                "found_location", "found_date", "reported_by"
            ]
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
                    f"{format_case_id(r['id'], prefix='UB')} — {r['gender']} (~{r['approx_age'] or '?'} yrs) — {r['found_location']} [{r['status']}]": r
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
