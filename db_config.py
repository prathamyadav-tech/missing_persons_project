"""Central database configuration loaded from environment variables."""
import os
import certifi
import mysql.connector


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Required database setting {name} is missing.")
    return value


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": _required("DB_PASSWORD"),
    "database": os.getenv("DB_NAME", "missing_persons_db"),
}

if os.getenv("DB_SSL") == "1":
    DB_CONFIG["ssl_ca"] = certifi.where()
    DB_CONFIG["ssl_verify_cert"] = True
    DB_CONFIG["ssl_verify_identity"] = True


def get_connection(**overrides):
    """Open a fresh MySQL connection using DB_CONFIG and optional overrides."""
    cfg = {**DB_CONFIG, **overrides}
    if "database" in overrides and overrides["database"] is None:
        cfg.pop("database", None)
    return mysql.connector.connect(**cfg)
