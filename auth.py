"""
auth.py
Role-based authentication and access control helpers for Streamlit.
"""
import streamlit as st
from werkzeug.security import check_password_hash
from database import get_user_by_username
from style import role_badge, html, escape


def authenticate_user(username: str, password: str) -> tuple[dict | None, str | None]:
    """
    Validates username and password against the MySQL users table.
    Returns:
        (user_dict, None) on success
        (None, error_message) on failure
    """
    if not username or not password:
        return None, "Please enter both username and password."

    user = get_user_by_username(username.strip())
    if not user:
        return None, "Invalid username or password."

    if not user.get("active", True):
        return None, "This account has been deactivated. Please contact an administrator."

    if not check_password_hash(user["password_hash"], password):
        return None, "Invalid username or password."

    safe_user = {
        "id": user["id"],
        "username": user["username"],
        "name": user["name"] or user["username"],
        "role": user["role"],
        "active": bool(user["active"]),
    }
    return safe_user, None


def login_user(user: dict):
    """Stores user information in Streamlit session_state."""
    st.session_state["logged_in"] = True
    st.session_state["user_id"] = user["id"]
    st.session_state["username"] = user["username"]
    st.session_state["role"] = user["role"]
    st.session_state["name"] = user.get("name") or user["username"]


def logout_user():
    """Clears authentication session state and reloads the app."""
    for key in ["logged_in", "user_id", "username", "role", "name"]:
        st.session_state.pop(key, None)
    st.session_state["logged_in"] = False
    st.rerun()


def is_logged_in() -> bool:
    """Checks if the user has an active authenticated session."""
    return bool(st.session_state.get("logged_in", False))


def get_current_user() -> dict | None:
    """Returns the currently logged-in user dictionary, or None."""
    if not is_logged_in():
        return None
    return {
        "id": st.session_state.get("user_id"),
        "username": st.session_state.get("username"),
        "role": st.session_state.get("role"),
        "name": st.session_state.get("name"),
    }


def require_login():
    """Halts execution if the user is not authenticated."""
    if not is_logged_in():
        st.warning("Authentication required. Please sign in to view this page.")
        st.info("Navigate to the Home page to sign in.")
        st.stop()


def require_role(allowed_roles: str | list[str]):
    """
    Halts execution if the user is not authenticated or lacks the required role.
    Admin role always has access.
    """
    require_login()

    if isinstance(allowed_roles, str):
        allowed_roles = [allowed_roles]

    user_role = str(st.session_state.get("role", "")).lower()
    allowed_normalized = [r.lower() for r in allowed_roles]

    # Admin is granted universal access to all operational pages
    if user_role == "admin" or user_role in allowed_normalized:
        return

    st.error(
        f"Access Denied: You do not have permission to view this page. "
        f"This page requires {' or '.join([r.capitalize() for r in allowed_roles])} privileges."
    )
    st.info("If you require access, contact your system administrator.")
    st.stop()


def render_sidebar_auth():
    """
    Renders user status and logout button in the sidebar,
    and dynamically shows/hides page links based on role permissions.
    """
    if not is_logged_in():
        # Hide all page links in sidebar when not logged in
        st.markdown(
            html("""
            <style>
                [data-testid="stSidebarNav"] {
                    display: none !important;
                }
            </style>
            """),
            unsafe_allow_html=True,
        )
        return

    role = str(st.session_state.get("role", "")).lower()
    hide_css = []
    if role == "police":
        hide_css.append("""
            [data-testid="stSidebarNav"] li:has(a[href*="Hospital_Form"]),
            [data-testid="stSidebarNav"] a[href*="Hospital_Form"] {
                display: none !important;
            }
        """)
    elif role == "hospital":
        hide_css.append("""
            [data-testid="stSidebarNav"] li:has(a[href*="Police_Form"]),
            [data-testid="stSidebarNav"] a[href*="Police_Form"] {
                display: none !important;
            }
        """)

    if hide_css:
        st.markdown(html(f"<style>{''.join(hide_css)}</style>"), unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("---")
        u_name = escape(st.session_state.get('name', 'User'))
        u_user = escape(st.session_state.get('username', ''))
        st.markdown(html(f"<strong>{u_name}</strong>"), unsafe_allow_html=True)
        st.markdown(html(f"<div>Role: {role_badge(role)}</div>"), unsafe_allow_html=True)
        st.caption(f"Logged in as `@{u_user}`")
        if st.button("Logout", key="sidebar_logout_button", use_container_width=True):
            logout_user()
