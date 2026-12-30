"""
Police Form — Report a Missing Person.
Official law enforcement intake desk.
"""
import os
import uuid
import streamlit as st
from database import insert_missing_person
from style import (
    inject_custom_css,
    page_header,
    format_case_id,
    status_stamp,
    html,
    escape,
    SLATE,
    TEXT,
    CRIMSON,
    MUTED,
    BORDER,
    NEUTRAL_TINT,
)
from auth import require_role, render_sidebar_auth

st.set_page_config(page_title="Missing Person Intake — Police Desk", layout="wide")
inject_custom_css()
render_sidebar_auth()
require_role(["police", "admin"])

page_header(
    title="Missing Person Intake Registry",
    subtitle="Official law enforcement intake form. Records filed here are indexed for cross-referencing against hospital and mortuary admissions.",
    jurisdiction="LAW ENFORCEMENT DESK // CASE INTAKE"
)

UPLOAD_DIR = os.path.join(os.getenv("UPLOAD_ROOT", "uploads"), "missing")
os.makedirs(UPLOAD_DIR, exist_ok=True)

st.markdown(html('<div class="folder-tab tab-crimson">INTAKE CASE FILE // FIRST INFORMATION</div>'), unsafe_allow_html=True)

with st.container(border=True):
    with st.form("missing_person_form", clear_on_submit=False):
        # ---------- SECTION 01: PERSON DETAILS ----------
        st.markdown(html('<div class="eyebrow" style="color: #C62828;">01 PERSON DETAILS</div>'), unsafe_allow_html=True)
        col1, col2 = st.columns(2, gap="large")

        with col1:
            name = st.text_input("Full Legal Name *", placeholder="Enter official full name")
            age = st.number_input("Age (Years) *", min_value=0, max_value=120, step=1)
            gender = st.selectbox("Gender *", ["Male", "Female", "Other"])
            height_cm = st.number_input("Estimated Height (cm)", min_value=0, max_value=250, step=1)

        with col2:
            last_seen_location = st.text_input("Last Known Location *", placeholder="e.g. Anand Vihar ISBT, East Delhi")
            last_seen_date = st.date_input("Date Last Seen *")
            reported_by = st.text_input("Investigating Officer / Police Station *", placeholder="e.g. PS Anand Vihar, SI R. Sharma")

        st.markdown(html('<div class="case-divider"></div>'), unsafe_allow_html=True)

        # ---------- SECTION 02: PHYSICAL DESCRIPTION ----------
        st.markdown(html('<div class="eyebrow" style="color: #C62828;">02 PHYSICAL DESCRIPTION & CORPOREAL MARKS</div>'), unsafe_allow_html=True)
        col_desc1, col_desc2 = st.columns(2, gap="large")

        with col_desc1:
            distinguishing_marks = st.text_area(
                "Distinguishing Marks (Scars, Tattoos, Piercings, Birthmarks)",
                placeholder="e.g. 2-inch surgical scar on left cheek, tribal tattoo on right forearm, mole near right eye",
                help="Used by multi-attribute scoring to identify physical matches"
            )
        with col_desc2:
            clothing_description = st.text_area(
                "Clothing & Personal Belongings (last seen wearing)",
                placeholder="e.g. blue collared shirt, black denim jeans, brown leather sandals, silver wristwatch"
            )

        st.markdown(html('<div class="case-divider"></div>'), unsafe_allow_html=True)

        # ---------- SECTION 03: PHOTO ----------
        st.markdown(html('<div class="eyebrow" style="color: #C62828;">03 FACIAL PHOTO RECORD</div>'), unsafe_allow_html=True)
        p_upload_col, p_preview_col = st.columns([1.4, 1.0], gap="large")

        with p_upload_col:
            photo = st.file_uploader(
                "Upload Frontal Facial Photograph *",
                type=["jpg", "jpeg", "png"],
                help="High-resolution frontal portrait required for facial embedding extraction"
            )
            st.caption("Standard passport-style or well-lit candid portrait. Supported: JPG, JPEG, PNG.")

        # with p_preview_col:
        #     st.markdown(html(f"""
        #     <div style="font-size: 0.78rem; font-weight: 700; color: {MUTED}; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.4rem;">
        #         Evidence Photo Preview
        #     </div>
        #     """), unsafe_allow_html=True)
        #     if photo is not None:
        #         st.image(photo, use_container_width=True)
        #         st.caption(f"Ready: {escape(photo.name)} ({round(photo.size / 1024, 1)} KB)")
        #     else:
        #         st.markdown(html(f"""
        #         <div style="height: 150px; border: 1.5px dashed {BORDER}; border-radius: 6px; background: {NEUTRAL_TINT}; display: flex; flex-direction: column; align-items: center; justify-content: center; color: {MUTED}; font-size: 0.8rem; text-align: center; padding: 1rem;">
        #             <span class="case-id" style="color: {SLATE}; margin-bottom: 0.2rem;">[ NO PHOTO LOADED ]</span>
        #             Upload a portrait to view biometric inspection preview
        #         </div>
        #         """), unsafe_allow_html=True)

        # st.markdown(html('<div class="case-divider"></div>'), unsafe_allow_html=True)

        # Submit Bar
        sub_col1, sub_col2 = st.columns([1.5, 2.5])
        with sub_col1:
            submitted = st.form_submit_button("Submit Missing Person Intake")

        if submitted:
            if not name or not last_seen_location or not reported_by or photo is None:
                st.error("Missing mandatory fields. Please fill all required fields (*) and upload an identification photo.")
            else:
                ext = photo.name.split(".")[-1]
                filename = f"{uuid.uuid4().hex}.{ext}"
                photo_path = os.path.join(UPLOAD_DIR, filename)
                with open(photo_path, "wb") as f:
                    f.write(photo.getbuffer())

                data = {
                    "name": name,
                    "age": int(age),
                    "gender": gender,
                    "last_seen_location": last_seen_location,
                    "last_seen_date": last_seen_date,
                    "photo_path": photo_path,
                    "height_cm": int(height_cm) if height_cm else None,
                    "distinguishing_marks": distinguishing_marks,
                    "clothing_description": clothing_description,
                    "reported_by": reported_by,
                }

                try:
                    new_id = insert_missing_person(data)
                    case_code = format_case_id(new_id, prefix="MP")
                    esc_code = escape(case_code)
                    esc_name = escape(name)
                    st.success(f"Intake registered successfully. Official Case ID: {case_code}")
                    st.markdown(html(f"""
                    <div style="background: #F0FDF4; border: 1px solid #86EFAC; border-radius: 6px; padding: 1rem 1.2rem; margin-top: 0.8rem;">
                        <div style="font-weight: 700; color: #166534; margin-bottom: 0.2rem;">
                            Case File {esc_code} Opened — Status: {status_stamp('Open')}
                        </div>
                        <div style="font-size: 0.85rem; color: #166534; line-height: 1.5;">
                            Subject {esc_name} has been indexed into the central registry. You can now cross-reference this case against hospital mortuary entries on the Matching Dashboard.
                        </div>
                    </div>
                    """), unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Database error during filing: {e}")
