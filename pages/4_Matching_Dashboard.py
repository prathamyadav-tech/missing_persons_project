"""
Matching Dashboard — Case-File Evidence Board for Cross-Referencing & Verification Queue.
Two functional workflows:
  1. Cross-Reference Analysis: Compare a missing person against mortuary entries and save candidate matches.
  2. Verification Queue: Joint review and official confirmation of queued candidate pairs.
"""
import os
import streamlit as st
from database import (
    fetch_all_missing_persons_as_dicts,
    fetch_all_unidentified_bodies_as_dicts,
    save_match,
    fetch_all_saved_matches,
    confirm_match,
    archive_record,
)
from matching import find_top_matches_for_missing_person
from style import (
    inject_custom_css,
    page_header,
    status_stamp,
    format_case_id,
    render_score_ring,
    render_empty_state,
    html,
    esc,
    SLATE,
    TEXT,
    CRIMSON,
    MUTED,
    BORDER,
    STEEL_LIGHT,
    NEUTRAL_TINT,
)
from auth import require_login, render_sidebar_auth, get_current_user

st.set_page_config(page_title="Cross-Reference & Verification — Registry", layout="wide")
inject_custom_css()
render_sidebar_auth()
require_login()

current_user = get_current_user()
current_username = current_user["username"]
current_role = str(current_user["role"]).lower()

page_header(
    title="Cross-Reference & Candidate Verification",
    subtitle="Algorithmic comparison between reported missing persons and unidentified remains records, followed by human verification queue.",
    jurisdiction="INVESTIGATIVE MATCHING DESK // EVIDENCE BOARD"
)

tab1, tab2 = st.tabs(["Cross-Reference Analysis", "Verification Queue"])

# ============================================================
# TAB 1: CROSS-REFERENCE ANALYSIS
# ============================================================
with tab1:
    missing_persons = fetch_all_missing_persons_as_dicts()
    unidentified_bodies = fetch_all_unidentified_bodies_as_dicts()

    if not missing_persons:
        render_empty_state(
            headline="NO MISSING PERSON RECORDS REGISTERED",
            message="No missing person inquiries currently exist in the database. Open the Police Desk intake form to register a new missing person file.",
            action_label="Open Police Intake Form",
            action_link="Police_Form"
        )
    elif not unidentified_bodies:
        render_empty_state(
            headline="NO UNIDENTIFIED REMAINS REGISTERED",
            message="No unidentified mortuary records are currently logged in the database. Open the Hospital Desk intake form to file an intake.",
            action_label="Open Hospital Intake Form",
            action_link="Hospital_Form"
        )
    else:
        st.markdown(html('<div class="eyebrow" style="color: #C62828;">STEP 1: SELECT ACTIVE INVESTIGATION SUBJECT</div>'), unsafe_allow_html=True)
        options = {
            f"{format_case_id(p['id'], prefix='MP')} — {p['name']} ({p['age']} yrs, {p['gender']}) — Status: {p['status']}": p
            for p in missing_persons
        }
        selected_label = st.selectbox("Select missing person case file to evaluate:", list(options.keys()))
        selected_person = options[selected_label]
        mp_code = format_case_id(selected_person["id"], prefix="MP")

        col_subject, col_results = st.columns([1.05, 2.15], gap="large")

        with col_subject:
            st.markdown(html(f'<div class="folder-tab">CASE FILE // {esc(mp_code)}</div>'), unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown(html(f"""
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.6rem;">
                <span class="case-id" style="font-weight: 800;">{esc(mp_code)}</span>
                {status_stamp(selected_person['status'])}
                </div>
                """), unsafe_allow_html=True)

                photo_path = selected_person.get("photo_path")
                if photo_path and os.path.exists(photo_path):
                    try:
                        st.image(photo_path, use_container_width=True)
                    except Exception:
                        st.caption("(photo unreadable)")
                else:
                    st.markdown(html(f"""
                    <div style="height: 160px; background: {NEUTRAL_TINT}; border: 1.5px dashed {BORDER}; border-radius: 4px; display: flex; flex-direction: column; align-items: center; justify-content: center; color: {MUTED}; font-size: 0.8rem; text-align: center; padding: 1rem;">
                    <span class="case-id">[ NO PHOTO ON FILE ]</span>
                    </div>
                    """), unsafe_allow_html=True)

                st.markdown(html(f"""
                <div style="margin-top: 0.8rem;">
                <table class="kv-table">
                <tr><td>Subject</td><td><strong>{esc(selected_person['name'])}</strong></td></tr>
                <tr><td>Age / Gender</td><td>{esc(selected_person['age'])} yrs &bull; {esc(selected_person['gender'])}</td></tr>
                <tr><td>Last Known</td><td>{esc(selected_person['last_seen_location'])}</td></tr>
                <tr><td>Date Seen</td><td>{esc(selected_person['last_seen_date'])}</td></tr>
                <tr><td>Marks</td><td>{esc(selected_person.get('distinguishing_marks') or 'None noted')}</td></tr>
                <tr><td>Clothing</td><td>{esc(selected_person.get('clothing_description') or 'None noted')}</td></tr>
                <tr><td>Agency</td><td>{esc(selected_person.get('reported_by') or 'Not recorded')}</td></tr>
                </table>
                </div>
                """), unsafe_allow_html=True)

        with col_results:
            st.markdown(html('<div class="eyebrow" style="color: #C62828;">STEP 2: BIOMETRIC & DESCRIPTIVE CANDIDATE MATCHES</div>'), unsafe_allow_html=True)

            # Biometric scan status indicator
            scan_placeholder = st.empty()
            scan_placeholder.markdown(html(f"""
            <div class="scan-wrapper" style="padding: 1.2rem; margin-bottom: 1rem; border-color: {STEEL_LIGHT};">
            <div class="scan-line-bar"></div>
            <div style="display: flex; align-items: center; gap: 0.8rem;">
            <div class="case-id" style="color: {CRIMSON}; font-weight: 700;">// BIOMETRIC SCANNING</div>
            <div style="color: {TEXT}; font-size: 0.85rem;">Comparing face vectors and physical descriptions against mortuary intake records...</div>
            </div>
            </div>
            """), unsafe_allow_html=True)

            top_matches = find_top_matches_for_missing_person(selected_person, unidentified_bodies, top_n=5)
            scan_placeholder.empty()

            if not top_matches:
                render_empty_state(
                    headline="NO PLAUSIBLE CANDIDATES FOUND",
                    message=f"No unidentified remains entries match the biometric facial threshold or descriptive parameters for subject {selected_person['name']} ({mp_code}).",
                    action_label="Inspect Case Records Archive",
                    action_link="View_Records"
                )
            else:
                st.caption(f"Ranked {len(top_matches)} top candidates by combined similarity.")

                for rank, match in enumerate(top_matches, start=1):
                    score = int(round(match["final_score"]))
                    is_high = score >= 70
                    ub_code = format_case_id(match["id"], prefix="UB")
                    tab_cls = "tab-crimson" if is_high else "tab-steel"

                    # Field matching comparisons for evidence grid
                    # Gender match
                    m_gender = str(selected_person.get("gender", "")).lower()
                    u_gender = str(match.get("gender", "")).lower()
                    gender_match = m_gender == u_gender and m_gender not in ["unknown", "other", ""]

                    # Age match (within 5 yrs)
                    m_age = selected_person.get("age")
                    u_age = match.get("approx_age")
                    age_match = False
                    if m_age is not None and u_age is not None:
                        try:
                            age_match = abs(int(m_age) - int(u_age)) <= 5
                        except Exception:
                            age_match = False

                    # Location / Marks comparison
                    marks_str = match.get("distinguishing_marks") or "None noted"
                    clothing_str = match.get("clothing_description") or "None noted"

                    age_cls = "match-field-match" if age_match else "match-field-mismatch"
                    gender_cls = "match-field-match" if gender_match else "match-field-mismatch"
                    age_tag = " &bull; MATCH (&plusmn;5y)" if age_match else ""
                    gender_tag = " &bull; MATCH" if gender_match else ""
                    found_age = esc(match.get("approx_age") or "?")

                    st.markdown(html(f"""
                    <div class="folder-tab {tab_cls}">CANDIDATE EXHIBIT #{rank} // {esc(ub_code)} // {score}% OVERALL SIMILARITY</div>
                    """), unsafe_allow_html=True)
                    with st.container(border=True):
                        c_ring, c_photos = st.columns([1.1, 3.2], gap="medium")

                        with c_ring:
                            st.markdown(html(f"""
                            <div style="display: flex; flex-direction: column; align-items: center; text-align: center; padding-top: 0.3rem;">
                            {render_score_ring(score)}
                            <div class="eyebrow" style="margin-top: 0.7rem; font-size: 0.7rem;">SIMILARITY SCORE</div>
                            <div style="font-size: 0.78rem; color: {MUTED}; line-height: 1.4; margin-top: 0.2rem;">
                            <div>Face: <strong>{esc(match['face_score'] if match['face_score'] is not None else 'N/A')}%</strong></div>
                            <div>Text: <strong>{esc(int(round(match['text_final_score'])))}%</strong></div>
                            </div>
                            </div>
                            """), unsafe_allow_html=True)

                        with c_photos:
                            # Side-by-side photos with MISSING and FOUND folder tabs
                            p_sub, p_cand = st.columns(2, gap="medium")

                            with p_sub:
                                st.markdown(html(f'<div class="folder-tab" style="font-size: 0.62rem; padding: 2px 7px;">MISSING // {esc(mp_code)}</div>'), unsafe_allow_html=True)
                                p_path_m = selected_person.get("photo_path")
                                if p_path_m and os.path.exists(p_path_m):
                                    st.image(p_path_m, use_container_width=True)
                                else:
                                    st.caption("(photo unreadable)")

                            with p_cand:
                                st.markdown(html(f'<div class="folder-tab tab-steel" style="font-size: 0.62rem; padding: 2px 7px;">FOUND // {esc(ub_code)}</div>'), unsafe_allow_html=True)
                                p_path_b = match.get("photo_path")
                                if p_path_b and os.path.exists(p_path_b):
                                    st.image(p_path_b, use_container_width=True)
                                else:
                                    st.caption("(photo unreadable)")

                        st.markdown(html(f"""
                        <div style="margin-top: 1rem; border-top: 1px dashed {BORDER}; padding-top: 0.8rem;">
                        <div class="eyebrow" style="margin-bottom: 0.4rem;">PHYSICAL DESCRIPTOR COMPARISON MATRIX</div>
                        <table class="kv-table">
                        <tr><td>Age Profile</td><td><span class="{age_cls}">Missing: {esc(selected_person['age'])} yrs &bull; Found: ~{found_age} yrs{age_tag}</span></td></tr>
                        <tr><td>Gender</td><td><span class="{gender_cls}">Missing: {esc(selected_person['gender'])} &bull; Found: {esc(match.get('gender'))}{gender_tag}</span></td></tr>
                        <tr><td>Location Details</td><td><span style="color: {TEXT};">Last seen at {esc(selected_person['last_seen_location'])} &bull; Recovered at {esc(match.get('found_location'))}</span></td></tr>
                        <tr><td>Distinguishing Marks</td><td><span style="color: {TEXT}; font-size: 0.82rem;">{esc(marks_str)}</span></td></tr>
                        <tr><td>Clothing / Belongings</td><td><span style="color: {TEXT}; font-size: 0.82rem;">{esc(clothing_str)}</span></td></tr>
                        </table>
                        </div>
                        """), unsafe_allow_html=True)

                        st.write("")
                        act_c1, _ = st.columns([1.5, 2.5])
                        with act_c1:
                            if st.button("Save to Verification Queue", key=f"save_cand_{match['id']}"):
                                save_match(
                                    missing_person_id=selected_person["id"],
                                    unidentified_body_id=match["id"],
                                    text_score=match["text_final_score"],
                                    face_score=match["face_score"] if match["face_score"] is not None else 0,
                                    final_score=score,
                                )
                                st.success(f"Candidate pair {mp_code} &harr; {ub_code} saved to Verification Queue.")
                                st.rerun()


# ============================================================
# TAB 2: VERIFICATION QUEUE
# ============================================================
with tab2:
    st.markdown(html('<div class="eyebrow" style="color: #C62828;">HUMAN-IN-THE-LOOP VERIFICATION QUEUE</div>'), unsafe_allow_html=True)
    st.markdown("### Saved Candidate Match Pairs")

    # Show immediate post-confirmation close action banner
    last_confirmed = st.session_state.get("last_confirmed_match")
    if last_confirmed:
        lc_match_id = last_confirmed["match_id"]
        lc_mp_id = last_confirmed["missing_person_id"]
        lc_ub_id = last_confirmed["unidentified_body_id"]
        lc_mp_code = last_confirmed["mp_code"]
        lc_ub_code = last_confirmed["ub_code"]
        with st.container(border=True):
            st.success(
                f"Official match confirmed for {lc_mp_code} and {lc_ub_code}. Both records are marked as Matched."
            )
            lc_c1, lc_c2, _ = st.columns([1.8, 1.0, 2.2])
            with lc_c1:
                if current_role == "admin":
                    if st.button("Close both cases now", key=f"close_both_banner_{lc_match_id}"):
                        try:
                            archive_record(
                                "missing_persons", lc_mp_id, current_username, current_role,
                                "Body identified and claimed",
                            )
                            archive_record(
                                "unidentified_bodies", lc_ub_id, current_username, current_role,
                                "Body identified and claimed",
                            )
                            st.session_state.pop("last_confirmed_match", None)
                            st.success(f"Both {lc_mp_code} and {lc_ub_code} closed and archived.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Could not close both cases: {exc}")
                elif current_role == "police":
                    if st.button(f"Close {lc_mp_code}", key=f"close_mp_banner_{lc_match_id}"):
                        try:
                            archive_record(
                                "missing_persons", lc_mp_id, current_username, current_role,
                                "Body identified and claimed",
                            )
                            st.session_state.pop("last_confirmed_match", None)
                            st.success(f"{lc_mp_code} closed and archived.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Could not close case: {exc}")
                elif current_role == "hospital":
                    if st.button(f"Close {lc_ub_code}", key=f"close_ub_banner_{lc_match_id}"):
                        try:
                            archive_record(
                                "unidentified_bodies", lc_ub_id, current_username, current_role,
                                "Body identified and claimed",
                            )
                            st.session_state.pop("last_confirmed_match", None)
                            st.success(f"{lc_ub_code} closed and archived.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Could not close case: {exc}")
            with lc_c2:
                if st.button("Dismiss notice", key=f"dismiss_banner_{lc_match_id}", type="secondary"):
                    st.session_state.pop("last_confirmed_match", None)
                    st.rerun()

    filter_choice = st.radio(
        "Queue Status Filter:",
        ["Pending Verification", "Confirmed Matches", "All Records"],
        horizontal=True
    )
    confirmed_filter = {
        "Pending Verification": False,
        "Confirmed Matches": True,
        "All Records": None
    }[filter_choice]
    include_archived_matches = filter_choice == "Confirmed Matches"

    saved = fetch_all_saved_matches(confirmed=confirmed_filter, include_archived=include_archived_matches)
    rejected_set = st.session_state.get("rejected_matches", set())

    # Exclude locally dismissed ones unless user is viewing "All Records"
    if filter_choice != "All Records" and not saved.empty:
        saved = saved[~saved["match_id"].isin(rejected_set)]

    if saved.empty:
        render_empty_state(
            headline="NO CANDIDATE MATCHES IN QUEUE",
            message=f"No candidate pairs found under filter '{filter_choice}'. Navigate to the 'Cross-Reference Analysis' tab to evaluate cases and dispatch candidate pairs to this verification queue.",
            action_label="Open Cross-Reference Analysis",
            action_link="#"
        )
    else:
        st.caption(f"Displaying {len(saved)} queued candidate records.")

        for _, row in saved.iterrows():
            match_score = int(round(row["final_score"]))
            is_confirmed = bool(row["confirmed"])
            mp_code = format_case_id(row["missing_person_id"], prefix="MP")
            ub_code = format_case_id(row["unidentified_body_id"], prefix="UB")
            mat_code = format_case_id(row["match_id"], prefix="MAT")
            tab_cls = "tab-crimson" if is_confirmed else "tab-steel"

            st.markdown(html(f"""
            <div class="folder-tab {tab_cls}">CASE PAIR // {esc(mat_code)} // {esc(mp_code)} &harr; {esc(ub_code)}</div>
            """), unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown(html(f"""
                <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid {BORDER}; padding-bottom: 0.6rem; margin-bottom: 0.9rem;">
                <div>
                <span class="case-id" style="font-weight: 800; font-size: 0.95rem;">{esc(mat_code)}</span>
                <span style="font-weight: 600; color: {TEXT}; margin-left: 0.6rem; font-size: 0.9rem;">{esc(mp_code)} ({esc(row['missing_name'])}) &harr; {esc(ub_code)}</span>
                </div>
                <div>{status_stamp('Resolved' if is_confirmed else 'Open')}</div>
                </div>
                """), unsafe_allow_html=True)

                c_ring, c_photos = st.columns([1.1, 3.2], gap="medium")

                with c_ring:
                    st.markdown(html(f"""
                    <div style="display: flex; flex-direction: column; align-items: center; text-align: center; padding-top: 0.3rem;">
                    {render_score_ring(match_score)}
                    <div class="eyebrow" style="margin-top: 0.7rem; font-size: 0.7rem;">SIMILARITY SCORE</div>
                    <div style="font-size: 0.78rem; color: {MUTED}; line-height: 1.4; margin-top: 0.2rem;">
                    <div>Text: <strong>{esc(int(round(row['text_score'])))}%</strong></div>
                    <div>Face: <strong>{esc(int(round(row['face_score'])))}%</strong></div>
                    <div style="margin-top: 0.35rem; font-size: 0.74rem;">Logged: {esc(str(row['created_at'])[:10])}</div>
                    </div>
                    </div>
                    """), unsafe_allow_html=True)

                with c_photos:
                    p_sub, p_cand = st.columns(2, gap="medium")

                    with p_sub:
                        st.markdown(html(f'<div class="folder-tab" style="font-size: 0.62rem; padding: 2px 7px;">MISSING // {esc(mp_code)}</div>'), unsafe_allow_html=True)
                        if row.get("missing_photo") and os.path.exists(row["missing_photo"]):
                            st.image(row["missing_photo"], use_container_width=True)
                        else:
                            st.caption("(photo unavailable)")
                        st.markdown(html(f"""
                        <div style="font-size: 0.82rem; color: {TEXT}; margin-top: 0.3rem;">
                        <strong>{esc(row['missing_name'])}</strong> &bull; <span style="color: {MUTED};">{esc(row['missing_age'])} yrs, {esc(row['missing_gender'])}</span>
                        </div>
                        """), unsafe_allow_html=True)

                    with p_cand:
                        st.markdown(html(f'<div class="folder-tab tab-steel" style="font-size: 0.62rem; padding: 2px 7px;">FOUND // {esc(ub_code)}</div>'), unsafe_allow_html=True)
                        if row.get("body_photo") and os.path.exists(row["body_photo"]):
                            st.image(row["body_photo"], use_container_width=True)
                        else:
                            st.caption("(photo unavailable)")
                        st.markdown(html(f"""
                        <div style="font-size: 0.82rem; color: {TEXT}; margin-top: 0.3rem;">
                        <strong>Mortuary Case #{esc(row['unidentified_body_id'])}</strong> &bull; <span style="color: {MUTED};">~{esc(row['body_age'] or '?')} yrs, {esc(row['body_gender'])}</span>
                        </div>
                        """), unsafe_allow_html=True)

                st.markdown(html(f"""
                <div style="margin-top: 1rem; border-top: 1px dashed {BORDER}; padding-top: 0.8rem;">
                <div class="eyebrow" style="margin-bottom: 0.4rem;">VERIFICATION CASE PARTICULARS</div>
                <table class="kv-table">
                <tr><td>Recovery Point</td><td>{esc(row['found_location'])}</td></tr>
                <tr><td>Case Identification Pair</td><td>Missing Person {esc(mp_code)} ({esc(row['missing_name'])}) &bull; Unidentified Remains {esc(ub_code)}</td></tr>
                </table>
                <div style="margin-top: 0.8rem; font-size: 0.78rem; color: {SLATE}; border: 1px solid {BORDER}; background: {NEUTRAL_TINT}; border-radius: 4px; padding: 0.6rem 0.8rem; line-height: 1.5;">
                <strong>Statutory Verification Notice:</strong> Algorithmic matching provides investigative leads only. Conclusive legal closure requires secondary physical verification (forensic dental examination, DNA analysis, or immediate family identification). Confirming updates both records to <strong>Matched</strong> status across police and hospital systems.
                </div>
                </div>
                """), unsafe_allow_html=True)

                st.write("")
                if not is_confirmed:
                    act_col1, act_col2, _ = st.columns([1.5, 1.5, 2.5])
                    with act_col1:
                        if st.button("Confirm Official Match", key=f"confirm_q_{row['match_id']}"):
                            confirm_match(row["match_id"])
                            st.session_state["last_confirmed_match"] = {
                                "match_id": int(row["match_id"]),
                                "missing_person_id": int(row["missing_person_id"]),
                                "unidentified_body_id": int(row["unidentified_body_id"]),
                                "mp_code": mp_code,
                                "ub_code": ub_code,
                            }
                            st.success("Official match confirmed. Both registry records marked as Matched.")
                            st.rerun()
                    with act_col2:
                        if st.button("Dismiss Candidate", key=f"reject_q_{row['match_id']}", type="secondary"):
                            st.session_state.setdefault("rejected_matches", set()).add(row["match_id"])
                            st.info(f"Case pair {mat_code} dismissed from active verification queue.")
                            st.rerun()
                else:
                    mp_archived = bool(row.get("mp_archived", 0))
                    ub_archived = bool(row.get("ub_archived", 0))
                    st.markdown(html("""
                    <div style="font-size: 0.86rem; color: #166534; font-weight: 700; padding: 0.4rem 0;">
                    Confirmed Official Match — Marked Matched in State Law Enforcement & Healthcare Registry.
                    </div>
                    """), unsafe_allow_html=True)

                    if current_role == "admin":
                        if not mp_archived and not ub_archived:
                            if st.button("Close both cases now", key=f"close_both_{row['match_id']}"):
                                try:
                                    archive_record(
                                        "missing_persons", int(row["missing_person_id"]),
                                        current_username, current_role, "Body identified and claimed",
                                    )
                                    archive_record(
                                        "unidentified_bodies", int(row["unidentified_body_id"]),
                                        current_username, current_role, "Body identified and claimed",
                                    )
                                    st.success(f"Both {mp_code} and {ub_code} closed and archived.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Could not close both cases: {exc}")
                        elif not mp_archived:
                            if st.button(f"Close {mp_code}", key=f"close_mp_{row['match_id']}"):
                                try:
                                    archive_record(
                                        "missing_persons", int(row["missing_person_id"]),
                                        current_username, current_role, "Body identified and claimed",
                                    )
                                    st.success(f"{mp_code} closed and archived.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Could not close case: {exc}")
                        elif not ub_archived:
                            if st.button(f"Close {ub_code}", key=f"close_ub_{row['match_id']}"):
                                try:
                                    archive_record(
                                        "unidentified_bodies", int(row["unidentified_body_id"]),
                                        current_username, current_role, "Body identified and claimed",
                                    )
                                    st.success(f"{ub_code} closed and archived.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Could not close case: {exc}")
                        else:
                            st.caption("Both cases are archived.")
                    elif current_role == "police":
                        if not mp_archived:
                            if st.button(f"Close {mp_code}", key=f"close_mp_{row['match_id']}"):
                                try:
                                    archive_record(
                                        "missing_persons", int(row["missing_person_id"]),
                                        current_username, current_role, "Body identified and claimed",
                                    )
                                    st.success(f"{mp_code} closed and archived.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Could not close case: {exc}")
                        else:
                            st.caption(f"{mp_code} is archived.")
                    elif current_role == "hospital":
                        if not ub_archived:
                            if st.button(f"Close {ub_code}", key=f"close_ub_{row['match_id']}"):
                                try:
                                    archive_record(
                                        "unidentified_bodies", int(row["unidentified_body_id"]),
                                        current_username, current_role, "Body identified and claimed",
                                    )
                                    st.success(f"{ub_code} closed and archived.")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(f"Could not close case: {exc}")
                        else:
                            st.caption(f"{ub_code} is archived.")
