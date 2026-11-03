"""
style.py
Design System, HTML formatting helpers, and styling for the Missing Persons platform.

Aesthetic Concept: "Case File / Evidence Board"
- Typography: Newsreader (authoritative editorial serif for headings),
              Inter (clean legible sans for UI/body),
              JetBrains Mono (case IDs, stamps, and timestamps).
- Palette: Slate #3A475C, Text #25303F, Crimson #C62828 (hover #9E1F1F),
           Steel Light #C3CEDF, Muted #66748A, Border #DCE2EB,
           Background #F4F6F9 (with faint dot-grid texture),
           Surface #FFFFFF, Neutral Tint #EAEFF5.
"""
import re
import textwrap
import html as html_lib
import streamlit as st

# Master Animation Toggle
ENABLE_ANIMATIONS = True

# Official Color Palette
SLATE = "#3A475C"
TEXT = "#25303F"
CRIMSON = "#C62828"
CRIMSON_HOVER = "#9E1F1F"
STEEL_LIGHT = "#C3CEDF"
MUTED = "#66748A"
BORDER = "#DCE2EB"
BG = "#F4F6F9"
SURFACE = "#FFFFFF"
NEUTRAL_TINT = "#EAEFF5"

# Compatibility aliases
NAVY = TEXT
SIDEBAR_BG = SLATE
ACCENT = CRIMSON
ACCENT_DARK = CRIMSON_HOVER
ICE = STEEL_LIGHT


def escape(val: any) -> str:
    """Escapes user and dynamic values for safe HTML rendering."""
    if val is None:
        return ""
    return html_lib.escape(str(val))


esc = escape


def html(s: str) -> str:
    """
    Cleans an HTML string for st.markdown:
    - Dedents string
    - Strips leading/trailing whitespace
    - Removes all blank lines (which break HTML blocks in Markdown)
    - Strips leading whitespace from every line so no line starts with 4+ spaces (which trigger code blocks)
    """
    s = textwrap.dedent(s).strip()
    s = re.sub(r"\n\s*\n", "\n", s)
    return "\n".join(line.strip() for line in s.splitlines())


def format_case_id(record_id: int | str, prefix: str = "MP") -> str:
    """Formats an integer ID into an official case number, e.g. MP-2026-0042."""
    try:
        numeric_id = int(record_id)
        return f"{prefix}-2026-{numeric_id:04d}"
    except (ValueError, TypeError):
        return f"{prefix}-2026-{str(record_id)}"


def inject_custom_css():
    """Injects the complete case-file design system and fixes all Streamlit font/icon bugs."""
    animation_rules = "" if ENABLE_ANIMATIONS else """
        *, *::before, *::after {
            animation: none !important;
            transition: none !important;
        }
    """

    css_content = f"""
    <style>
        /* ============================================================
           1. FONT IMPORTS (Google Fonts + Material Symbols Rounded)
           ============================================================ */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;0,6..72,700;1,6..72,400;1,6..72,600&family=JetBrains+Mono:wght@500;600;700;800&family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=swap');

        /* ============================================================
           2. STREAMLIT ICON FONT RESTORATION
              Never apply font-family to * or [class*="st-"].
              Target explicit text elements, and force Material Symbols on icons.
           ============================================================ */
        [data-testid="stIconMaterial"],
        span[class*="material-symbols"],
        [class*="material-symbols"],
        .material-symbols-rounded,
        .material-symbols-outlined,
        [data-testid="stExpanderToggleIcon"] span,
        [data-testid="stFileUploader"] span[class*="material"],
        [data-testid="stSelectbox"] span[class*="material"],
        [data-testid="stSelectbox"] svg,
        button span[class*="material-symbols"],
        i[class*="material-icons"] {{
            font-family: 'Material Symbols Rounded', 'Material Symbols Outlined' !important;
            font-weight: normal !important;
            font-style: normal !important;
            line-height: 1 !important;
            letter-spacing: normal !important;
            text-transform: none !important;
            display: inline-block !important;
            white-space: nowrap !important;
            word-wrap: normal !important;
            direction: ltr !important;
            -webkit-font-feature-settings: 'liga' 1 !important;
            font-feature-settings: 'liga' 1 !important;
            visibility: visible !important;
        }}

        /* ============================================================
           3. BASE TYPOGRAPHY & TEXT ELEMENTS (Inter)
           ============================================================ */
        html, body, p, label, textarea, select, div:not([data-testid*="Icon"]):not([class*="material"]) {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: {TEXT};
            -webkit-font-smoothing: antialiased;
        }}

        /* ============================================================
           4. BACKGROUND TEXTURE: Dot-Grid Evidence Board
           ============================================================ */
        .stApp, [data-testid="stAppViewContainer"] {{
            background-color: {BG} !important;
            background-image: radial-gradient(rgba(58, 71, 92, 0.08) 1px, transparent 1px) !important;
            background-size: 20px 20px !important;
            background-attachment: fixed !important;
        }}

        .block-container {{
            padding-top: 1.8rem !important;
            padding-bottom: 3.5rem !important;
            max-width: 1240px !important;
        }}

        /* ============================================================
           5. EDITORIAL HEADINGS: Newsreader Serif (3-Level Hierarchy)
           ============================================================ */
        h1, h2, h3, [data-testid="stHeadingWithActionElements"] {{
            font-family: 'Newsreader', Georgia, 'Times New Roman', serif !important;
            color: {TEXT} !important;
            text-align: left !important;
            letter-spacing: -0.015em !important;
        }}
        h1 {{
            font-weight: 700 !important;
            font-size: 2.15rem !important;
            line-height: 1.2 !important;
            margin: 0 0 0.5rem 0 !important;
        }}
        h2 {{
            font-weight: 600 !important;
            font-size: 1.45rem !important;
            line-height: 1.25 !important;
            margin: 1.2rem 0 0.4rem 0 !important;
        }}
        h3 {{
            font-weight: 600 !important;
            font-size: 1.15rem !important;
            line-height: 1.3 !important;
            margin: 0.8rem 0 0.3rem 0 !important;
        }}

        /* Monospace Case IDs & Timestamps */
        .case-id {{
            font-family: 'JetBrains Mono', Consolas, monospace !important;
            font-weight: 600 !important;
            font-size: 0.84rem !important;
            letter-spacing: 0.04em !important;
            color: {TEXT} !important;
        }}

        /* Section Eyebrow Labels */
        .eyebrow {{
            font-family: 'JetBrains Mono', monospace !important;
            text-transform: uppercase !important;
            letter-spacing: 0.08em !important;
            font-size: 0.72rem !important;
            font-weight: 700 !important;
            color: {MUTED} !important;
            margin-bottom: 0.35rem !important;
            text-align: left !important;
        }}

        /* ============================================================
           6. CASE FILE CARDS & BORDERED CONTAINERS
           ============================================================ */
        .custom-card, .case-card,
        [data-testid="stVerticalBlockBorderWrapper"] > div:has(> [data-testid="stVerticalBlock"]) {{
            background-color: {SURFACE} !important;
            border-radius: 8px !important;
            border: 1px solid {BORDER} !important;
            box-shadow: 0 1px 3px rgba(37, 48, 63, 0.04) !important;
            transition: transform 200ms ease, border-color 200ms ease, box-shadow 200ms ease !important;
        }}
        .custom-card, .case-card {{
            padding: 1.25rem 1.4rem !important;
            margin-bottom: 1.1rem !important;
            position: relative !important;
        }}
        .custom-card:hover, .case-card:hover,
        [data-testid="stVerticalBlockBorderWrapper"] > div:has(> [data-testid="stVerticalBlock"]):hover {{
            border-color: {STEEL_LIGHT} !important;
            box-shadow: 0 6px 18px rgba(37, 48, 63, 0.08) !important;
        }}

        /* Folder Tab on top of card */
        .folder-tab {{
            display: inline-block;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            padding: 3px 10px 2px 10px;
            background: {SLATE};
            color: #FFFFFF !important;
            border-radius: 4px 4px 0 0;
            margin-bottom: -1px;
            position: relative;
            z-index: 2;
        }}
        .folder-tab.tab-crimson {{
            background: {CRIMSON};
        }}
        .folder-tab.tab-steel {{
            background: {MUTED};
        }}

        /* Thin dashed case divider */
        .case-divider {{
            border: none;
            border-top: 1px dashed {BORDER};
            margin: 1rem 0;
        }}

        /* ============================================================
           7. STAMP-STYLE STATUS BADGES (-2deg rotated stamps)
           ============================================================ */
        .stamp {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 3px 8px;
            border-radius: 3px;
            transform: rotate(-2deg);
            line-height: 1.2;
            white-space: nowrap;
        }}
        .stamp-open {{
            border: 2px solid {SLATE};
            color: {SLATE};
            background-color: rgba(58, 71, 92, 0.06);
        }}
        .stamp-open::before {{
            content: "";
            display: inline-block;
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background-color: {SLATE};
            animation: pulseDot 1.8s infinite ease-in-out;
        }}
        .stamp-matched {{
            border: 2px solid {CRIMSON};
            color: {CRIMSON};
            background-color: rgba(198, 40, 40, 0.06);
        }}
        .stamp-resolved {{
            border: 2px solid #2E7D32;
            color: #2E7D32;
            background-color: rgba(46, 125, 50, 0.06);
        }}

        .stamp-role {{
            display: inline-block;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            padding: 2px 7px;
            border-radius: 3px;
            border: 1px solid {BORDER};
            background: {SURFACE};
            color: {SLATE};
        }}
        .stamp-role-admin {{
            background: {SLATE};
            color: #FFFFFF !important;
            border-color: {SLATE};
        }}

        @keyframes pulseDot {{
            0%, 100% {{ opacity: 1; transform: scale(1); }}
            50% {{ opacity: 0.35; transform: scale(0.8); }}
        }}

        /* ============================================================
           8. BUTTON CONTRAST & HOVER SWEEP
           ============================================================ */
        .stButton > button,
        .stFormSubmitButton > button {{
            background: linear-gradient(to right, {CRIMSON_HOVER} 50%, {CRIMSON} 50%) !important;
            background-size: 200% 100% !important;
            background-position: right bottom !important;
            color: #FFFFFF !important;
            border-radius: 6px !important;
            border: 1px solid {CRIMSON} !important;
            padding: 0.55rem 1.3rem !important;
            font-family: 'Inter', sans-serif !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            letter-spacing: 0.01em !important;
            box-shadow: 0 1px 3px rgba(37, 48, 63, 0.08) !important;
            cursor: pointer !important;
            transition: background-position 220ms ease, transform 100ms ease, box-shadow 200ms ease !important;
        }}
        .stButton > button *,
        .stFormSubmitButton > button * {{
            color: #FFFFFF !important;
        }}
        .stButton > button:hover,
        .stFormSubmitButton > button:hover {{
            background-position: left bottom !important;
            border-color: {CRIMSON_HOVER} !important;
            box-shadow: 0 4px 12px rgba(198, 40, 40, 0.25) !important;
        }}
        .stButton > button:hover *,
        .stFormSubmitButton > button:hover * {{
            color: #FFFFFF !important;
        }}
        .stButton > button:active,
        .stFormSubmitButton > button:active {{
            transform: scale(0.98) !important;
        }}

        /* Secondary / Ghost Action Button */
        .ghost-action .stButton > button,
        .btn-ghost,
        .stButton > button[kind="secondary"],
        button[data-testid="baseButton-secondary"] {{
            background: #FFFFFF !important;
            color: {SLATE} !important;
            border: 1px solid {BORDER} !important;
            box-shadow: 0 1px 2px rgba(37, 48, 63, 0.04) !important;
        }}
        .ghost-action .stButton > button *,
        .btn-ghost *,
        .stButton > button[kind="secondary"] *,
        button[data-testid="baseButton-secondary"] * {{
            color: {SLATE} !important;
        }}
        .ghost-action .stButton > button:hover,
        .btn-ghost:hover,
        .stButton > button[kind="secondary"]:hover,
        button[data-testid="baseButton-secondary"]:hover {{
            background: {NEUTRAL_TINT} !important;
            border-color: {STEEL_LIGHT} !important;
            color: {TEXT} !important;
        }}
        .ghost-action .stButton > button:hover *,
        .btn-ghost:hover *,
        .stButton > button[kind="secondary"]:hover *,
        button[data-testid="baseButton-secondary"]:hover * {{
            color: {TEXT} !important;
        }}

        /* ============================================================
           9. PASSWORD INPUT EYE TOGGLE INSIDE BORDER
           ============================================================ */
        [data-baseweb="input"] {{
            background-color: #FFFFFF !important;
            border: 1px solid {BORDER} !important;
            border-radius: 6px !important;
            padding: 0 6px 0 0 !important;
            display: flex !important;
            align-items: center !important;
            overflow: hidden !important;
            transition: border-color 150ms ease, box-shadow 150ms ease !important;
        }}
        [data-baseweb="input"]:focus-within {{
            border-color: {CRIMSON} !important;
            box-shadow: 0 0 0 1px {CRIMSON} !important;
        }}
        [data-baseweb="input"] input {{
            border: none !important;
            outline: none !important;
            background: transparent !important;
            box-shadow: none !important;
            padding: 0.55rem 0.75rem !important;
            color: {TEXT} !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 0.88rem !important;
            flex: 1 1 auto !important;
            min-width: 0 !important;
        }}
        [data-baseweb="input"] button {{
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            color: {MUTED} !important;
            padding: 0 6px !important;
            margin: 0 !important;
            cursor: pointer !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            min-width: 32px !important;
            height: 32px !important;
            border-radius: 4px !important;
        }}
        [data-baseweb="input"] button:hover {{
            background-color: {NEUTRAL_TINT} !important;
            color: {TEXT} !important;
        }}
        [data-baseweb="input"] button * {{
            color: inherit !important;
        }}

        /* Textareas and Selectboxes */
        textarea, [data-baseweb="textarea"], [data-baseweb="select"] {{
            background-color: #FFFFFF !important;
            border: 1px solid {BORDER} !important;
            border-radius: 6px !important;
            color: {TEXT} !important;
            font-family: 'Inter', sans-serif !important;
            transition: border-color 150ms ease !important;
        }}
        textarea:focus, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"]:focus-within {{
            border-color: {CRIMSON} !important;
            box-shadow: 0 0 0 1px {CRIMSON} !important;
        }}
        [data-testid="stWidgetLabel"] label, [data-testid="stWidgetLabel"] p {{
            color: {TEXT} !important;
            font-weight: 600 !important;
            font-size: 0.83rem !important;
        }}

        /* ============================================================
           10. FILE UPLOADER CLEAN EVIDENCE DROPZONE
           ============================================================ */
        [data-testid="stFileUploader"] section {{
            background-color: #FFFFFF !important;
            border: 1.5px dashed {STEEL_LIGHT} !important;
            border-radius: 8px !important;
            padding: 1.25rem !important;
            text-align: center !important;
            transition: border-color 200ms ease, background-color 200ms ease !important;
        }}
        [data-testid="stFileUploader"] section:hover {{
            border-color: {SLATE} !important;
            background-color: #FAFBFD !important;
        }}
        [data-testid="stFileUploader"] button {{
            background-color: #FFFFFF !important;
            color: {SLATE} !important;
            border: 1px solid {BORDER} !important;
            border-radius: 6px !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
            box-shadow: none !important;
            padding: 0.4rem 0.9rem !important;
        }}
        [data-testid="stFileUploader"] button:hover {{
            background-color: {NEUTRAL_TINT} !important;
            border-color: {STEEL_LIGHT} !important;
            color: {TEXT} !important;
        }}
        [data-testid="stFileUploader"] button * {{
            color: inherit !important;
        }}

        /* ============================================================
           11. SIDEBAR: NAVIGATION CONTRAST & LOGOUT GHOST
           ============================================================ */
        [data-testid="stSidebar"] {{
            background-color: {SLATE} !important;
            border-right: 1px solid {BORDER} !important;
            box-shadow: none !important;
        }}
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] label {{
            color: #E6EBF3 !important;
        }}
        [data-testid="stSidebar"] div {{
            color: #E6EBF3;
        }}
        [data-testid="stSidebar"] strong,
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {{
            color: #FFFFFF !important;
            font-family: 'Inter', sans-serif !important;
        }}
        [data-testid="stSidebar"] hr {{
            border-color: rgba(220, 226, 235, 0.15) !important;
            margin: 0.6rem 0 !important;
        }}

        [data-testid="stSidebarNav"] a {{
            color: {STEEL_LIGHT} !important;
            font-weight: 500 !important;
            font-size: 0.85rem !important;
            border-radius: 4px !important;
            margin: 2px 0 !important;
            padding: 0.45rem 0.75rem !important;
            border-left: 3px solid transparent !important;
            transition: transform 150ms ease, background-color 150ms ease, border-left-color 200ms ease, color 150ms ease !important;
        }}
        [data-testid="stSidebarNav"] a:hover {{
            color: #FFFFFF !important;
            background-color: rgba(255, 255, 255, 0.08) !important;
            transform: translateX(3px) !important;
        }}
        [data-testid="stSidebarNav"] li a[aria-current="page"],
        [data-testid="stSidebarNav"] a.active,
        [data-testid="stSidebarNav"] li:has(a[aria-current="page"]) a {{
            border-left: 4px solid {CRIMSON} !important;
            color: #FFFFFF !important;
            background-color: rgba(255, 255, 255, 0.12) !important;
            font-weight: 600 !important;
            border-top-left-radius: 0 !important;
            border-bottom-left-radius: 0 !important;
        }}
        [data-testid="stSidebarNav"] li a[aria-current="page"] span,
        [data-testid="stSidebarNav"] a.active span {{
            color: #FFFFFF !important;
        }}

        /* Sidebar Logout Ghost Button */
        [data-testid="stSidebar"] .stButton > button {{
            background: transparent !important;
            color: #FFFFFF !important;
            border: 1px solid #C3CEDF !important;
            border-radius: 6px !important;
            box-shadow: none !important;
            font-weight: 600 !important;
            font-size: 0.85rem !important;
            padding: 0.45rem 1rem !important;
            width: 100% !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            transition: background-color 150ms ease, border-color 150ms ease !important;
        }}
        [data-testid="stSidebar"] .stButton > button:hover {{
            background: rgba(255, 255, 255, 0.1) !important;
            border-color: #FFFFFF !important;
            color: #FFFFFF !important;
        }}
        [data-testid="stSidebar"] .stButton > button * {{
            color: #FFFFFF !important;
            visibility: visible !important;
            opacity: 1 !important;
            font-weight: 600 !important;
        }}

        /* ============================================================
           12. TABS WITH SLIDING CRIMSON INDICATOR
           ============================================================ */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 8px !important;
            background-color: transparent !important;
            border-bottom: 2px solid {BORDER} !important;
            padding-bottom: 0 !important;
            margin-bottom: 1.2rem !important;
        }}
        .stTabs [data-baseweb="tab-border"],
        .stTabs [data-baseweb="tab-highlight"] {{
            background-color: {CRIMSON} !important;
            height: 2px !important;
            transition: all 250ms cubic-bezier(0.4, 0, 0.2, 1) !important;
        }}
        .stTabs [data-baseweb="tab"] {{
            background-color: transparent !important;
            border: none !important;
            border-radius: 0 !important;
            padding: 0.55rem 1rem !important;
            font-family: 'Inter', sans-serif !important;
            font-weight: 600 !important;
            font-size: 0.86rem !important;
            color: {MUTED} !important;
            transition: color 150ms ease !important;
        }}
        .stTabs [data-baseweb="tab"]:hover {{
            color: {TEXT} !important;
        }}
        .stTabs [data-baseweb="tab"][aria-selected="true"] {{
            color: {CRIMSON} !important;
            font-weight: 700 !important;
        }}
        .stTabs [data-baseweb="tab"][aria-selected="true"] p,
        .stTabs [data-baseweb="tab"][aria-selected="true"] span {{
            color: {CRIMSON} !important;
        }}

        /* ============================================================
           13. DENSE CASE-MANAGEMENT TABLES & DATAFRAMES
           ============================================================ */
        [data-testid="stDataFrame"], [data-testid="stTable"] {{
            border-radius: 6px !important;
            border: 1px solid {BORDER} !important;
            overflow: hidden !important;
            background-color: {SURFACE} !important;
            box-shadow: 0 1px 3px rgba(37, 48, 63, 0.04) !important;
        }}
        [data-testid="stDataFrame"] th, .dataframe th, [role="columnheader"] {{
            background-color: {NEUTRAL_TINT} !important;
            color: {TEXT} !important;
            font-family: 'Inter', sans-serif !important;
            font-weight: 700 !important;
            font-size: 0.78rem !important;
            text-transform: uppercase !important;
            letter-spacing: 0.05em !important;
            border-bottom: 1px solid {BORDER} !important;
        }}
        [data-testid="stDataFrame"] tr:hover, .dataframe tr:hover, [role="row"]:hover {{
            background-color: #F8FAFD !important;
        }}

        /* Key-Value Evidence Comparison Table */
        .kv-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.84rem;
            line-height: 1.45;
        }}
        .kv-table td {{
            padding: 0.4rem 0.6rem;
            border-bottom: 1px solid {BORDER};
            vertical-align: top;
        }}
        .kv-table td:first-child {{
            font-weight: 600;
            color: {MUTED};
            width: 32%;
            font-size: 0.8rem;
        }}
        .kv-table td:last-child {{
            color: {TEXT};
        }}
        .kv-table tr:last-child td {{
            border-bottom: none;
        }}

        /* Evidence Comparison Grid Cells */
        .match-field-match {{
            background-color: rgba(195, 206, 223, 0.35);
            color: {TEXT} !important;
            font-weight: 700;
            border-radius: 4px;
            padding: 2px 7px;
            display: inline-block;
        }}
        .match-field-mismatch {{
            color: {MUTED} !important;
            font-weight: 400;
            padding: 2px 6px;
            display: inline-block;
        }}

        /* ============================================================
           14. MOTION: STAGGERED FADE-UP ANIMATIONS (60ms steps)
           ============================================================ */
        .fade-up-1 {{ animation: fadeUp 360ms ease forwards; animation-delay: 60ms; }}
        .fade-up-2 {{ animation: fadeUp 360ms ease forwards; animation-delay: 120ms; }}
        .fade-up-3 {{ animation: fadeUp 360ms ease forwards; animation-delay: 180ms; }}
        .fade-up-4 {{ animation: fadeUp 360ms ease forwards; animation-delay: 240ms; }}

        @keyframes fadeUp {{
            from {{
                opacity: 0;
                transform: translateY(12px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        /* ============================================================
           15. MOTION: CIRCULAR SCORE RING (Conic-Gradient)
           ============================================================ */
        .score-ring {{
            width: 82px;
            height: 82px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
            background: conic-gradient(var(--ring-color, {CRIMSON}) calc(var(--ring-val, 75) * 1%), {NEUTRAL_TINT} 0);
            box-shadow: 0 2px 8px rgba(37, 48, 63, 0.08);
            animation: ringScale 400ms ease forwards;
        }}
        .score-ring::after {{
            content: "";
            position: absolute;
            width: 64px;
            height: 64px;
            border-radius: 50%;
            background: #FFFFFF;
        }}
        .score-ring-val {{
            position: relative;
            z-index: 2;
            font-family: 'JetBrains Mono', monospace;
            font-size: 1.25rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: var(--ring-color, {TEXT});
        }}
        @keyframes ringScale {{
            from {{ transform: scale(0.9); opacity: 0.5; }}
            to {{ transform: scale(1); opacity: 1; }}
        }}

        /* ============================================================
           16. MOTION: SCAN-LINE ANIMATION (Biometric Scan State)
           ============================================================ */
        .scan-wrapper {{
            position: relative;
            overflow: hidden;
            border: 1px solid {BORDER};
            border-radius: 6px;
            background: #FFFFFF;
        }}
        .scan-line-bar {{
            position: absolute;
            left: 0;
            width: 100%;
            height: 3px;
            background: linear-gradient(90deg, transparent, {CRIMSON}, #FF8A80, {CRIMSON}, transparent);
            box-shadow: 0 0 10px rgba(198, 40, 40, 0.7);
            animation: scanMove 1.6s infinite ease-in-out;
            z-index: 10;
        }}
        @keyframes scanMove {{
            0% {{ top: 0%; opacity: 0.7; }}
            50% {{ top: 96%; opacity: 1; }}
            100% {{ top: 0%; opacity: 0.7; }}
        }}

        /* ============================================================
           17. 4-STEP TIMELINE WITH CONNECTING LINE
           ============================================================ */
        .timeline-container {{
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            position: relative;
            margin: 1.2rem 0 0.5rem 0;
            padding: 0 10px;
        }}
        .timeline-line {{
            position: absolute;
            top: 18px;
            left: 40px;
            right: 40px;
            height: 2px;
            background: {STEEL_LIGHT};
            z-index: 1;
        }}
        .timeline-step {{
            position: relative;
            z-index: 2;
            width: 22%;
            text-align: left;
        }}
        .timeline-node {{
            width: 36px;
            height: 36px;
            border-radius: 6px;
            background: #FFFFFF;
            border: 2px solid {SLATE};
            color: {SLATE};
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: 'JetBrains Mono', monospace;
            font-weight: 800;
            font-size: 0.8rem;
            margin-bottom: 0.6rem;
            box-shadow: 0 2px 4px rgba(37, 48, 63, 0.06);
        }}
        .timeline-step:hover .timeline-node {{
            border-color: {CRIMSON};
            color: {CRIMSON};
        }}

        /* ============================================================
           18. EMPTY STATES
           ============================================================ */
        .empty-case-box {{
            border: 1.5px dashed {BORDER};
            background-color: {SURFACE};
            border-radius: 8px;
            padding: 2.2rem 1.5rem;
            text-align: left;
            margin: 1rem 0;
        }}

        /* ============================================================
           19. RESPONSIVE LAYOUT FOR LAPTOP & MOBILE SCREENS
           ============================================================ */
        @media (max-width: 768px) {{
            .block-container {{
                padding-top: 1rem !important;
                padding-bottom: 2rem !important;
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
            }}
            h1 {{
                font-size: 1.65rem !important;
            }}
            h2 {{
                font-size: 1.25rem !important;
            }}
            .timeline-container {{
                flex-direction: column !important;
                gap: 1.2rem !important;
            }}
            .timeline-line {{
                display: none !important;
            }}
            .timeline-step {{
                width: 100% !important;
            }}
            .custom-card, .case-card {{
                padding: 1rem 1.1rem !important;
            }}
        }}

        /* ============================================================
           20. PREFERS-REDUCED-MOTION (Accessibility Standard)
           ============================================================ */
        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration: 0.001ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.001ms !important;
                scroll-behavior: auto !important;
            }}
        }}

        {animation_rules}

        /* Hide Streamlit footer & Made with Streamlit menu */
        footer {{ visibility: hidden !important; height: 0 !important; padding: 0 !important; margin: 0 !important; }}
        #MainMenu {{ visibility: hidden !important; }}
        header[data-testid="stHeader"] {{ background: transparent !important; }}
    </style>
    """
    st.markdown(html(css_content), unsafe_allow_html=True)


def status_stamp(status: str) -> str:
    """Returns a stamp-style badge (-2deg rotated, 2px border, pulse dot on Open)."""
    s = str(status).strip().capitalize() if status else "Open"
    css_class = {
        "Open": "stamp-open",
        "Matched": "stamp-matched",
        "Resolved": "stamp-resolved",
    }.get(s, "stamp-open")
    escaped_s = escape(s)
    return html(f'<span class="stamp {css_class}">{escaped_s}</span>')


def status_badge(status: str) -> str:
    """Compatibility wrapper mapping to status_stamp."""
    return status_stamp(status)


def role_stamp(role: str) -> str:
    """Returns an authoritative role stamp."""
    r = str(role).lower().strip() if role else ""
    is_admin = r == "admin"
    cls = "stamp-role stamp-role-admin" if is_admin else "stamp-role"
    label = escape(role.upper() if role else "PERSONNEL")
    return html(f'<span class="{cls}">{label}</span>')


def role_badge(role: str) -> str:
    """Compatibility wrapper mapping to role_stamp."""
    return role_stamp(role)


def render_score_ring(score: int | float) -> str:
    """Returns the HTML for an animated conic-gradient score ring."""
    sc = int(round(float(score)))
    color = CRIMSON if sc >= 70 else SLATE
    return html(f"""
    <div class="score-ring" style="--ring-val: {min(max(sc, 0), 100)}; --ring-color: {color};">
        <span class="score-ring-val">{sc}%</span>
    </div>
    """)


def page_header(title: str, subtitle: str = "", jurisdiction: str = ""):
    """
    Clean, institutional page header:
    - Editorial Newsreader serif title
    - Specific explanatory copy
    - Asymmetric left alignment with thin divider
    """
    eyebrow_text = escape(jurisdiction if jurisdiction else "CASE MANAGEMENT REGISTRY")
    esc_title = escape(title)
    esc_subtitle = escape(subtitle) if subtitle else ""
    subtitle_html = f'<p style="color: {MUTED}; font-size: 0.9rem; margin: 0; line-height: 1.5; max-width: 820px;">{esc_subtitle}</p>' if esc_subtitle else ''

    content = f"""
    <div style="margin-bottom: 1.6rem; border-bottom: 1px solid {BORDER}; padding-bottom: 1rem;">
        <div class="eyebrow">{eyebrow_text}</div>
        <h1 style="margin: 0 0 0.4rem 0;">{esc_title}</h1>
        {subtitle_html}
    </div>
    """
    st.markdown(html(content), unsafe_allow_html=True)


def render_empty_state(headline: str, message: str, action_label: str = "", action_link: str = "") -> None:
    """Renders a purposeful, designed empty-state box."""
    esc_headline = escape(headline)
    esc_message = escape(message)
    action_html = ""
    if action_label and action_link:
        esc_label = escape(action_label)
        action_html = f"""
        <div style="margin-top: 0.9rem;">
            <a href="{action_link}" target="_self" style="color: {CRIMSON}; font-weight: 600; text-decoration: none; font-size: 0.85rem;">
                {esc_label} &rarr;
            </a>
        </div>
        """
    content = f"""
    <div class="empty-case-box">
        <div class="case-id" style="color: {SLATE}; margin-bottom: 0.4rem; font-size: 0.9rem;">
            // {esc_headline}
        </div>
        <p style="color: {MUTED}; font-size: 0.88rem; margin: 0; line-height: 1.5; max-width: 580px;">
            {esc_message}
        </p>
        {action_html}
    </div>
    """
    st.markdown(html(content), unsafe_allow_html=True)
