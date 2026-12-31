
"""Central database configuration for local and Streamlit Cloud."""

import os
import certifi
import mysql.connector
import streamlit as st


def get_setting(name, default=None):
    # First check environment variables
    value = os.getenv(name)

    # Then check Streamlit Secrets
    if not value:
        try:
            value = st.secrets.get(name, default)
        except Exception:
            value = default

    return value


def required(name):
    value = get_setting(name)

    if not value:
        raise RuntimeError(f"Required database setting {name} is missing.")

    return str(value)


DB_CONFIG = {
    "host": required("DB_HOST"),
    "port": int(get_setting("DB_PORT", "4000")),
    "user": required("DB_USER"),
    "password": required("DB_PASSWORD"),
    "database": get_setting("DB_NAME", "missing_persons_db"),
}


if str(get_setting("DB_SSL", "1")) == "1":
    DB_CONFIG["ssl_ca"] = certifi.where()
    DB_CONFIG["ssl_verify_cert"] = True
    DB_CONFIG["ssl_verify_identity"] = True


def get_connection(**overrides):
    """Open a fresh MySQL connection."""
    cfg = {**DB_CONFIG, **overrides}

    if "database" in overrides and overrides["database"] is None:
        cfg.pop("database", None)

    return mysql.connector.connect(**cfg)
