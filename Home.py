"""
Home.py — Central Intake & Case Management Registry for Missing Persons & Unidentified Remains.
Run with: streamlit run Home.py
"""
import streamlit as st
from werkzeug.security import generate_password_hash
from style import (
    inject_custom_css,
    page_header,
    html,
    escape,
    SLATE,
    TEXT,
    CRIMSON,
    MUTED,
    BORDER,
)
from auth import (
    is_logged_in,
    authenticate_user,
    login_user,
    render_sidebar_auth,
    get_current_user,
)
from database import (
    fetch_all_users,
    create_user,
    update_user_status,
    get_user_by_username,
    fetch_missing_persons,
    fetch_unidentified_bodies,
    fetch_all_saved_matches,
    fetch_audit_log,
)

st.set_page_config(
    page_title="Missing Persons & Unidentified Remains Registry",
    layout="wide",
)
inject_custom_css()
render_sidebar_auth()

# ============================================================
# UNAUTHENTICATED: LOGIN VIEW (Split Layout with Slate Fact Panel)
# ============================================================
if not is_logged_in():
    col_left, col_right = st.columns([1.25, 1.0], gap="large")

    with col_left:
        panel_content = f"""
        <div style="background-color: {SLATE}; border: 1px solid #2B3545; border-radius: 8px; padding: 2.2rem 2.2rem; color: #FFFFFF; box-shadow: 0 4px 14px rgba(37, 48, 63, 0.08);">
            <div class="folder-tab" style="background: rgba(255,255,255,0.15); color: #FFFFFF !important; margin-bottom: 0.8rem;">
                CENTRAL CASE FILE // LAW ENFORCEMENT & HEALTHCARE
            </div>
            <h1 style="color: #FFFFFF !important; font-size: 2.2rem; font-weight: 700; line-height: 1.2; margin: 0 0 0.8rem 0;">
                Missing Persons & Unidentified Remains Registry
            </h1>
            <p style="color: #C3CEDF; font-size: 0.95rem; line-height: 1.6; margin: 0 0 1.5rem 0;">
                Inter-agency case-management portal linking state police missing person files with hospital mortuary admissions.
            </p>
            <div style="border-top: 1px dashed rgba(195, 206, 223, 0.25); margin-bottom: 1.4rem;"></div>
            <div style="display: flex; flex-direction: column; gap: 1rem;">
                <div style="display: flex; gap: 0.8rem; align-items: flex-start;">
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; font-weight: 700; color: #FF8A80; min-width: 24px;">01</div>
                    <div style="font-size: 0.88rem; line-height: 1.5; color: #E2E8F0;">
                        <strong>8.68 lakh persons</strong> reported missing annually in India. Over 47% remain untraced across jurisdictional boundaries.
                    </div>
                </div>
                <div style="display: flex; gap: 0.8rem; align-items: flex-start;">
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; font-weight: 700; color: #FF8A80; min-width: 24px;">02</div>
                    <div style="font-size: 0.88rem; line-height: 1.5; color: #E2E8F0;">
                        <strong>~50,000 unidentified remains</strong> recovered each year with no centralized biometric bridge to missing records.
                    </div>
                </div>
                <div style="display: flex; gap: 0.8rem; align-items: flex-start;">
                    <div style="font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; font-weight: 700; color: #FF8A80; min-width: 24px;">03</div>
                    <div style="font-size: 0.88rem; line-height: 1.5; color: #E2E8F0;">
                        <strong>Zero external biometric queries.</strong> Evaluates localized facial embeddings and physical markers without touching Aadhaar.
                    </div>
                </div>
            </div>
            <div style="margin-top: 1.8rem; padding-top: 1rem; border-top: 1px dashed rgba(195, 206, 223, 0.25); display: flex; justify-content: space-between; align-items: center;">
                <span class="case-id" style="color: #C3CEDF; font-size: 0.75rem;">JURISDICTION: CENTRAL EXCHANGE</span>
                <span class="stamp stamp-open" style="border-color: #C3CEDF; color: #C3CEDF; background: transparent; transform: none;">RESTRICTED ACCESS</span>
            </div>
        </div>
        """
        st.markdown(html(panel_content), unsafe_allow_html=True)

    with col_right:
        st.markdown(html('<div class="folder-tab">AUTHENTICATION DESK</div>'), unsafe_allow_html=True)
        with st.container(border=True):
            header_html = f"""
            <h3 style="margin: 0 0 0.25rem 0; font-size: 1.25rem;">Personnel Sign In</h3>
            <p style="color: {MUTED}; font-size: 0.85rem; margin: 0 0 1.2rem 0;">
                Enter verified credentials to access authorized operational desks.
            </p>
            """
            st.markdown(html(header_html), unsafe_allow_html=True)

            with st.form("login_form", clear_on_submit=False):
                username_input = st.text_input("Username", placeholder="e.g. officer_sharma")
                password_input = st.text_input("Password", type="password", placeholder="Enter official credentials")
                submit_btn = st.form_submit_button("Sign In")

                if submit_btn:
                    user, err = authenticate_user(username_input, password_input)
                    if err:
                        st.error(err)
                    else:
                        login_user(user)
                        st.success(f"Session established for {user['name']}.")
                        st.rerun()

            footer_html = f"""
            <div style="margin-top: 1.2rem; padding-top: 0.8rem; border-top: 1px solid {BORDER}; font-size: 0.78rem; color: {MUTED}; line-height: 1.5;">
                Operating under official evidence preservation standards. Use fictional test records only in staging; archive, restore, and delete actions are recorded in the Audit Log.
            </div>
            """
            st.markdown(html(footer_html), unsafe_allow_html=True)

# ============================================================
# AUTHENTICATED: INVESTIGATIVE CASE MANAGEMENT CONSOLE
# ============================================================
else:
    current_user = get_current_user()
    role = str(current_user["role"]).lower()
    name = current_user["name"]
    username = current_user["username"]

    esc_name = escape(name)
    esc_username = escape(username)
    esc_role = escape(role)

    page_header(
        title="Investigative Case Management Console",
        subtitle=f"Active operator: {esc_name} &bull; Case officer @{esc_username} &bull; Inter-Agency Law Enforcement & Healthcare Exchange",
        jurisdiction=f"{esc_role.upper()} DESK // ACTIVE SESSION"
    )

    # ---------- EDITORIAL STATEMENT & HOW IT WORKS TIMELINE ----------
    st.markdown(html('<div class="folder-tab tab-crimson">OPERATIONAL MANDATE</div>'), unsafe_allow_html=True)
    with st.container(border=True):
        mandate_html = f"""
        <div style="font-family: 'Newsreader', serif; font-size: 1.65rem; font-weight: 600; line-height: 1.35; color: {TEXT}; margin-bottom: 0.6rem;">
            8.68 lakh reported missing in 2023. <span style="color: {CRIMSON}; font-weight: 700;">53% traced.</span><br/>
            ~50,000 unidentified bodies recovered annually. <span style="color: {CRIMSON}; font-weight: 700;">80–90% never identified.</span>
        </div>
        <p style="color: {MUTED}; font-size: 0.92rem; line-height: 1.6; margin: 0 0 1.2rem 0;">
            This platform bridges state police missing person files with hospital mortuary admissions using localized
            facial recognition embeddings and multi-attribute physical matching — without touching Aadhaar.
        </p>
        <div class="case-divider"></div>
        <div class="eyebrow" style="margin-bottom: 0.8rem;">INVESTIGATIVE WORKFLOW ARCHITECTURE</div>
        <div class="timeline-container">
            <div class="timeline-line"></div>
            <div class="timeline-step">
                <div class="timeline-node">01</div>
                <div style="font-weight: 700; font-size: 0.86rem; color: {TEXT}; margin-bottom: 0.2rem;">Standard Intake</div>
                <div style="color: {MUTED}; font-size: 0.78rem; line-height: 1.45;">Standardized filing with facial photograph & corporeal markers.</div>
            </div>
            <div class="timeline-step">
                <div class="timeline-node">02</div>
                <div style="font-weight: 700; font-size: 0.86rem; color: {TEXT}; margin-bottom: 0.2rem;">Embedding Extraction</div>
                <div style="color: {MUTED}; font-size: 0.78rem; line-height: 1.45;">Local facial similarity comparison and weighted feature indexing.</div>
            </div>
            <div class="timeline-step">
                <div class="timeline-node">03</div>
                <div style="font-weight: 700; font-size: 0.86rem; color: {TEXT}; margin-bottom: 0.2rem;">Candidate Ranking</div>
                <div style="color: {MUTED}; font-size: 0.78rem; line-height: 1.45;">Cross-agency comparison engine scores and queues plausible matches.</div>
            </div>
            <div class="timeline-step">
                <div class="timeline-node">04</div>
                <div style="font-weight: 700; font-size: 0.86rem; color: {TEXT}; margin-bottom: 0.2rem;">Joint Verification</div>
                <div style="color: {MUTED}; font-size: 0.78rem; line-height: 1.45;">Officer and medical examiner physical confirmation before case closure.</div>
            </div>
        </div>
        """
        st.markdown(html(mandate_html), unsafe_allow_html=True)

    st.write("")

    # ---------- ASYMMETRIC OPERATIONAL DESK & CENSUS ----------
    col_desks, col_census = st.columns([1.75, 1.25], gap="large")

    with col_desks:
        st.markdown(html('<div class="folder-tab">OPERATIONAL DESKS</div>'), unsafe_allow_html=True)
        with st.container(border=True):
            if role == "police":
                desk_rows = f"""
                <tr><td style="width: 30%; font-weight: 700; color: {TEXT};">Missing Person Intake</td><td>Register verified first-information reports with facial portraits and distinguishing physical marks.</td><td style="text-align: right; width: 22%;"><a href="Police_Form" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">Open Intake &rarr;</a></td></tr>
                <tr><td style="font-weight: 700; color: {TEXT};">Case Records Archive</td><td>Search, filter, and inspect open and matched cases across all reporting jurisdictions.</td><td style="text-align: right;"><a href="View_Records" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">View Archive &rarr;</a></td></tr>
                <tr><td style="font-weight: 700; color: {TEXT};">Cross-Reference Desk</td><td>Run algorithmic biometric and descriptive matching against mortuary unidentified admissions.</td><td style="text-align: right;"><a href="Matching_Dashboard" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">Run Matches &rarr;</a></td></tr>
                """
            elif role == "hospital":
                desk_rows = f"""
                <tr><td style="width: 30%; font-weight: 700; color: {TEXT};">Mortuary Intake</td><td>Log unidentified deceased individuals or unconscious patients with photo and property records.</td><td style="text-align: right; width: 22%;"><a href="Hospital_Form" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">Open Intake &rarr;</a></td></tr>
                <tr><td style="font-weight: 700; color: {TEXT};">Case Records Archive</td><td>Search and filter open and matched cases across all reporting facilities.</td><td style="text-align: right;"><a href="View_Records" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">View Archive &rarr;</a></td></tr>
                <tr><td style="font-weight: 700; color: {TEXT};">Cross-Reference Desk</td><td>Review candidate matches queued for healthcare verification and dental/physical confirmation.</td><td style="text-align: right;"><a href="Matching_Dashboard" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">Review Matches &rarr;</a></td></tr>
                """
            else:  # admin
                desk_rows = f"""
                <tr><td style="width: 30%; font-weight: 700; color: {TEXT};">Police Intake Desk</td><td>Intake registry for missing person inquiries.</td><td style="text-align: right; width: 22%;"><a href="Police_Form" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">Open Desk &rarr;</a></td></tr>
                <tr><td style="font-weight: 700; color: {TEXT};">Hospital Intake Desk</td><td>Mortuary registry for unidentified remains entries.</td><td style="text-align: right;"><a href="Hospital_Form" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">Open Desk &rarr;</a></td></tr>
                <tr><td style="font-weight: 700; color: {TEXT};">Case Records Archive</td><td>Central registry audit and case dossier inspector.</td><td style="text-align: right;"><a href="View_Records" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">View Archive &rarr;</a></td></tr>
                <tr><td style="font-weight: 700; color: {TEXT};">Matching Dashboard</td><td>Cross-agency candidate ranking and verification queue.</td><td style="text-align: right;"><a href="Matching_Dashboard" target="_self" style="color: {CRIMSON}; font-weight: 700; text-decoration: none; font-size: 0.84rem;">Open Queue &rarr;</a></td></tr>
                """

            st.markdown(html(f"""
            <table class="kv-table">
                {desk_rows}
            </table>
            """), unsafe_allow_html=True)

    with col_census:
        df_mp = fetch_missing_persons()
        df_ub = fetch_unidentified_bodies()
        df_m = fetch_all_saved_matches()

        mp_total = len(df_mp)
        mp_open = len(df_mp[df_mp["status"] == "Open"]) if not df_mp.empty else 0
        ub_total = len(df_ub)
        ub_open = len(df_ub[df_ub["status"] == "Open"]) if not df_ub.empty else 0
        pending_matches = len(df_m[df_m["confirmed"] == 0]) if not df_m.empty else 0
        confirmed_matches = len(df_m[df_m["confirmed"] == 1]) if not df_m.empty else 0

        st.markdown(html('<div class="folder-tab tab-steel">REGISTRY CENSUS</div>'), unsafe_allow_html=True)
        with st.container(border=True):
            census_html = f"""
            <table class="kv-table">
            <tr><td>Missing Persons on File</td><td class="case-id" style="text-align: right;">{mp_total}</td></tr>
            <tr><td>Active Inquiries Pending</td><td class="case-id" style="text-align: right;">{mp_open}</td></tr>
            <tr><td>Unidentified Remains Files</td><td class="case-id" style="text-align: right;">{ub_total}</td></tr>
            <tr><td>Unidentified Remains Open</td><td class="case-id" style="text-align: right;">{ub_open}</td></tr>
            <tr><td>Candidate Verification Queue</td><td class="case-id" style="text-align: right;">{pending_matches}</td></tr>
            <tr><td>Confirmed Identifications</td><td class="case-id" style="text-align: right; color: {CRIMSON}; font-weight: 800;">{confirmed_matches}</td></tr>
            </table>
            <div style="margin-top: 0.9rem; padding-top: 0.8rem; border-top: 1px dashed {BORDER}; font-size: 0.76rem; color: {MUTED};">
            Updated live from primary MySQL case database.
            </div>
            """
            st.markdown(html(census_html), unsafe_allow_html=True)

    # ---------- ADMIN CONTROL PANEL ----------
    if role == "admin":
        st.write("")
        st.markdown(html('<div class="folder-tab tab-crimson">ADMINISTRATION DESK</div>'), unsafe_allow_html=True)
        with st.container(border=True):
            admin_tab1, admin_tab2, admin_tab3, admin_tab4 = st.tabs(
                ["User Accounts", "Register Account", "Registry Status", "Audit Log"]
            )

            with admin_tab1:
                st.markdown("#### Registered System Users")
                users_df = fetch_all_users()
                if not users_df.empty:
                    st.dataframe(users_df, use_container_width=True)

                    st.markdown("#### Account Status Toggle")
                    col_sel, col_act = st.columns([2.5, 1])
                    with col_sel:
                        user_options = {
                            f"ID {u['id']} — {u['username']} ({u['name']}) [{u['role'].upper()}] — {'Active' if u['active'] else 'Inactive'}": u
                            for _, u in users_df.iterrows()
                        }
                        selected_user_str = st.selectbox("Select user account to update:", list(user_options.keys()))
                        selected_user = user_options[selected_user_str]
                    with col_act:
                        st.write("")
                        st.write("")
                        new_status = not bool(selected_user["active"])
                        btn_label = "Deactivate Account" if selected_user["active"] else "Activate Account"
                        if st.button(btn_label, key=f"toggle_active_{selected_user['id']}"):
                            update_user_status(selected_user["id"], new_status)
                            st.success(f"User account '{selected_user['username']}' updated to {'Active' if new_status else 'Inactive'}.")
                            st.rerun()
                else:
                    st.info("No registered users found in database.")

            with admin_tab2:
                st.markdown("#### Register New Operational Account")
                with st.form("create_user_form", clear_on_submit=True):
                    cu_col1, cu_col2 = st.columns(2)
                    with cu_col1:
                        new_username = st.text_input("Username *", placeholder="e.g. officer_verma")
                        new_password = st.text_input("Password *", type="password", placeholder="Minimum 12 characters")
                    with cu_col2:
                        new_name = st.text_input("Full Legal Name *", placeholder="e.g. Inspector Ramesh Verma")
                        new_role = st.selectbox("Operational Role *", ["police", "hospital", "admin"])

                    submitted_user = st.form_submit_button("Create User Account")
                    if submitted_user:
                        if not new_username or not new_password or not new_name:
                            st.error("Please fill all required fields (*).")
                        elif len(new_password) < 12:
                            st.error("Password must be at least 12 characters long.")
                        elif get_user_by_username(new_username.strip()):
                            st.error(f"Username '{new_username.strip()}' already exists. Choose a different username.")
                        else:
                            pw_hash = generate_password_hash(new_password)
                            try:
                                uid = create_user(new_username.strip(), pw_hash, new_name.strip(), new_role)
                                st.success(f"User account '{new_username.strip()}' ({new_role}) created. ID: {uid}")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Database error creating user: {e}")

            with admin_tab3:
                st.markdown("#### Database Registry Overview")
                df_mp_all = fetch_missing_persons(include_archived=True)
                df_ub_all = fetch_unidentified_bodies(include_archived=True)
                mp_archived_total = int(df_mp_all["is_archived"].sum()) if "is_archived" in df_mp_all.columns and not df_mp_all.empty else 0
                ub_archived_total = int(df_ub_all["is_archived"].sum()) if "is_archived" in df_ub_all.columns and not df_ub_all.empty else 0
                overview_html = f"""
                <table class="kv-table">
                <tr><td>Active Missing Persons Inquiries</td><td class="case-id" style="text-align: right;">{len(df_mp)}</td></tr>
                <tr><td>Archived Missing Persons Inquiries</td><td class="case-id" style="text-align: right;">{mp_archived_total}</td></tr>
                <tr><td>Active Unidentified Body Records</td><td class="case-id" style="text-align: right;">{len(df_ub)}</td></tr>
                <tr><td>Archived Unidentified Body Records</td><td class="case-id" style="text-align: right;">{ub_archived_total}</td></tr>
                <tr><td>Active Candidate Pairs in Review Queue</td><td class="case-id" style="text-align: right;">{len(df_m)}</td></tr>
                <tr><td>Confirmed Identifications (Active Pairs)</td><td class="case-id" style="text-align: right; color: {CRIMSON}; font-weight: 800;">{confirmed_matches}</td></tr>
                </table>
                """
                st.markdown(html(overview_html), unsafe_allow_html=True)

            with admin_tab4:
                st.markdown("#### Archive & Deletion Audit Log")
                audit_df = fetch_audit_log(limit=100)
                if audit_df.empty:
                    st.info("No audit log entries recorded yet.")
                else:
                    audit_display = audit_df.rename(columns={
                        "id": "ID",
                        "action": "Action",
                        "table_name": "Table",
                        "record_id": "Record ID",
                        "username": "Performed By",
                        "reason": "Reason",
                        "created_at": "Timestamp",
                    })
                    st.dataframe(audit_display, use_container_width=True, hide_index=True)
