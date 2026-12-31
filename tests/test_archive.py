"""
tests/test_archive.py
Integration tests for the archive / restore / permanent delete / audit_log feature.

Requires a SEPARATE test MySQL database specified via TEST_DB_NAME.
Refuses to run if TEST_DB_NAME is missing or equals DB_NAME.

Required environment variables:
  DB_HOST       (default: localhost)
  DB_PORT       (default: 3306)
  DB_USER       (default: root)
  DB_PASSWORD   (required)
  DB_NAME       (default: missing_persons_db)
  TEST_DB_NAME  (required, must differ from DB_NAME)
"""
import datetime
import os
import re
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from migrate_archive import ARCHIVE_COLUMNS, ARCHIVE_TABLES, run_archive_migration


def _load_test_config() -> tuple[dict, str]:
    prod_db = os.getenv("DB_NAME", "missing_persons_db").strip()
    test_db = os.getenv("TEST_DB_NAME", "").strip()
    password = os.getenv("DB_PASSWORD")

    if not password:
        raise RuntimeError(
            "Required environment variable DB_PASSWORD is missing. "
            "Set DB_PASSWORD and TEST_DB_NAME before running pytest."
        )
    if not test_db:
        raise RuntimeError(
            "Required environment variable TEST_DB_NAME is missing. "
            "Refusing to run tests against the production database."
        )
    if test_db.lower() == prod_db.lower():
        raise RuntimeError(
            f"Refusing to run tests: TEST_DB_NAME ('{test_db}') must differ from DB_NAME ('{prod_db}')."
        )
    if not re.fullmatch(r"[A-Za-z0-9_]+", test_db):
        raise RuntimeError(f"Unsafe TEST_DB_NAME value: '{test_db}'.")

    import db_config

    cfg = {**db_config.DB_CONFIG, "database": test_db}
    return cfg, test_db


def _create_tables_from_schema(conn):
    schema_text = (PROJECT_ROOT / "schema.sql").read_text(encoding="utf-8")
    statements = re.findall(
        r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+.*?;",
        schema_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    assert statements, "No CREATE TABLE statements found in schema.sql"
    cursor = conn.cursor()
    for stmt in statements:
        cursor.execute(stmt)
    conn.commit()
    cursor.close()


@pytest.fixture(scope="session")
def test_db_config():
    cfg, test_db = _load_test_config()
    from db_config import get_connection

    # Ensure the separate test database exists
    conn = get_connection(database=None)
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {test_db}")
    conn.commit()
    cursor.close()
    conn.close()

    # Ensure schema and archive migration are applied on the test database
    conn = get_connection(database=test_db)
    _create_tables_from_schema(conn)
    run_archive_migration(conn, test_db)
    conn.close()
    return cfg


@pytest.fixture
def db_module(test_db_config, monkeypatch, tmp_path):
    """Return database module pointed strictly at TEST_DB_NAME with clean tables and temp uploads."""
    monkeypatch.setenv("DB_NAME", test_db_config["database"])
    upload_root = tmp_path / "uploads"
    (upload_root / "missing").mkdir(parents=True, exist_ok=True)
    (upload_root / "unidentified").mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("UPLOAD_ROOT", str(upload_root))

    import db_config
    import database

    monkeypatch.setattr(db_config, "DB_CONFIG", test_db_config)
    monkeypatch.setattr(database, "DB_CONFIG", test_db_config)

    # Clean fictional test rows before each test
    conn = db_config.get_connection()
    cursor = conn.cursor()
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    cursor.execute("TRUNCATE TABLE audit_log")
    cursor.execute("TRUNCATE TABLE matches")
    cursor.execute("TRUNCATE TABLE missing_persons")
    cursor.execute("TRUNCATE TABLE unidentified_bodies")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    conn.commit()
    cursor.close()
    conn.close()

    return database, upload_root


def _make_mp_data(photo_path: str | None = None, name: str = "Test Citizen") -> dict:
    return {
        "name": name,
        "age": 30,
        "gender": "Male",
        "last_seen_location": "Central Station",
        "last_seen_date": datetime.date(2026, 1, 10),
        "photo_path": photo_path,
        "height_cm": 172,
        "distinguishing_marks": "Small scar on left eyebrow",
        "clothing_description": "Blue jacket",
        "reported_by": "PS Test Unit",
    }


def _make_ub_data(photo_path: str | None = None, location: str = "River Park") -> dict:
    return {
        "approx_age": 31,
        "gender": "Male",
        "found_location": location,
        "found_date": datetime.date(2026, 1, 12),
        "photo_path": photo_path,
        "height_cm": 171,
        "distinguishing_marks": "Scar on eyebrow",
        "clothing_description": "Dark jacket",
        "reported_by": "City Mortuary Test",
    }


def test_migration_is_idempotent(test_db_config):
    from db_config import get_connection

    db_name = test_db_config["database"]
    conn = get_connection(database=db_name)
    try:
        # Drop archive columns if present to verify migration actually adds them
        cursor = conn.cursor()
        for table in ARCHIVE_TABLES:
            for col_name, _ in ARCHIVE_COLUMNS:
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s
                    """,
                    (db_name, table, col_name),
                )
                if cursor.fetchone()[0] > 0:
                    cursor.execute(f"ALTER TABLE {table} DROP COLUMN {col_name}")
        conn.commit()
        cursor.close()

        first = run_archive_migration(conn, db_name)
        assert len(first["added_columns"]) == len(ARCHIVE_TABLES) * len(ARCHIVE_COLUMNS)

        second = run_archive_migration(conn, db_name)
        assert second["added_columns"] == []
        assert second["audit_log_ensured"] is True

        cursor = conn.cursor()
        for table in ARCHIVE_TABLES:
            for col_name, _ in ARCHIVE_COLUMNS:
                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s
                    """,
                    (db_name, table, col_name),
                )
                assert cursor.fetchone()[0] == 1, f"{table}.{col_name} should exist exactly once"
        cursor.close()
    finally:
        conn.close()


def test_archive_hides_from_active_and_matching_but_preserves_row_and_status(db_module):
    database, _ = db_module
    mp_id = database.insert_missing_person(_make_mp_data(name="Aarav Fiction"))
    ub_id = database.insert_unidentified_body(_make_ub_data(location="Harbor Road"))

    database.archive_record(
        "missing_persons", mp_id, "officer_test", "police", "Person found alive"
    )
    database.archive_record(
        "unidentified_bodies", ub_id, "doctor_test", "hospital", "Body identified and claimed"
    )

    assert database.fetch_missing_persons().empty
    assert database.fetch_unidentified_bodies().empty
    assert database.fetch_all_missing_persons_as_dicts() == []
    assert database.fetch_all_unidentified_bodies_as_dicts() == []
    assert database.get_missing_person_by_id(mp_id) is None
    assert database.get_unidentified_body_by_id(ub_id) is None

    mp_all = database.fetch_missing_persons(include_archived=True)
    assert len(mp_all) == 1
    row = mp_all.iloc[0]
    assert bool(row["is_archived"]) is True
    assert row["archived_by"] == "officer_test"
    assert row["archived_at"] is not None
    assert row["archive_reason"] == "Person found alive"
    assert row["status"] == "Open"  # status unchanged on archive


def test_restore_brings_record_back_and_logs_audit(db_module):
    database, _ = db_module
    mp_id = database.insert_missing_person(_make_mp_data(name="Meera Fiction"))

    database.archive_record(
        "missing_persons", mp_id, "officer_test", "police", "Entered by mistake or duplicate"
    )
    assert database.fetch_missing_persons().empty

    database.restore_record("missing_persons", mp_id, "admin_test", "admin")
    active = database.fetch_missing_persons()
    assert len(active) == 1
    row = active.iloc[0]
    assert bool(row["is_archived"]) is False
    assert row["archived_by"] is None
    assert row["archived_at"] is None
    assert row["archive_reason"] is None
    assert row["status"] == "Open"

    audit = database.fetch_audit_log(limit=20)
    assert list(audit["action"]) == ["restore", "archive"]
    assert set(audit["table_name"]) == {"missing_persons"}
    assert set(audit["record_id"]) == {mp_id}


def test_role_permissions_enforced_at_database_layer(db_module):
    database, _ = db_module
    mp_id = database.insert_missing_person(_make_mp_data(name="Rohan Fiction"))
    ub_id = database.insert_unidentified_body(_make_ub_data(location="North Pier"))

    with pytest.raises(PermissionError):
        database.archive_record(
            "unidentified_bodies", ub_id, "officer_test", "police", "Body identified and claimed"
        )
    with pytest.raises(PermissionError):
        database.archive_record(
            "missing_persons", mp_id, "doctor_test", "hospital", "Person found alive"
        )

    database.archive_record(
        "missing_persons", mp_id, "officer_test", "police", "Person found alive"
    )

    for bad_role in ("police", "hospital", "viewer", ""):
        with pytest.raises(PermissionError):
            database.restore_record("missing_persons", mp_id, "user_test", bad_role)
        with pytest.raises(PermissionError):
            database.delete_record_permanently("missing_persons", mp_id, "user_test", bad_role)


def test_permanent_delete_removes_record_matches_photo_and_logs(db_module):
    database, upload_root = db_module
    photo_file = upload_root / "missing" / "fictional_face.png"
    photo_file.write_bytes(b"fake-image-bytes")

    mp_id = database.insert_missing_person(_make_mp_data(photo_path=str(photo_file)))
    ub_id = database.insert_unidentified_body(_make_ub_data())
    database.save_match(mp_id, ub_id, 80.0, 75.0, 77.5)

    res = database.delete_record_permanently("missing_persons", mp_id, "admin_test", "admin")
    assert res["deleted"] is True
    assert res["matches_deleted"] == 1
    assert res["photo_deleted"] is True
    assert res["photo_refused"] is False
    assert not photo_file.exists()

    assert database.fetch_missing_persons(include_archived=True).empty
    assert database.fetch_all_saved_matches(include_archived=True).empty

    audit = database.fetch_audit_log(limit=10)
    assert len(audit) == 1
    assert audit.iloc[0]["action"] == "delete"
    assert audit.iloc[0]["table_name"] == "missing_persons"
    assert int(audit.iloc[0]["record_id"]) == mp_id
    assert audit.iloc[0]["username"] == "admin_test"


def test_permanent_delete_refuses_photo_outside_uploads(db_module, tmp_path):
    database, upload_root = db_module

    outside_abs = tmp_path / "do_not_delete.txt"
    outside_abs.write_text("sensitive", encoding="utf-8")

    # Test traversal path escaping UPLOAD_ROOT
    traversal_path = os.path.join(str(upload_root), "missing", "..", "..", "do_not_delete.txt")

    mp_id_1 = database.insert_missing_person(_make_mp_data(photo_path=str(outside_abs)))
    mp_id_2 = database.insert_missing_person(_make_mp_data(photo_path=traversal_path))

    res1 = database.delete_record_permanently("missing_persons", mp_id_1, "admin_test", "admin")
    assert res1["deleted"] is True
    assert res1["photo_deleted"] is False
    assert res1["photo_refused"] is True
    assert outside_abs.exists()

    res2 = database.delete_record_permanently("missing_persons", mp_id_2, "admin_test", "admin")
    assert res2["deleted"] is True
    assert res2["photo_deleted"] is False
    assert res2["photo_refused"] is True
    assert outside_abs.exists()


def test_archiving_hides_saved_match_from_pending_queue(db_module):
    database, _ = db_module
    mp_id = database.insert_missing_person(_make_mp_data(name="Kiran Fiction"))
    ub_id = database.insert_unidentified_body(_make_ub_data(location="South Market"))
    database.save_match(mp_id, ub_id, 60.0, 70.0, 65.0)

    assert len(database.fetch_all_saved_matches(confirmed=False)) == 1
    assert len(database.fetch_top_matches(mp_id)) == 1

    database.archive_record(
        "unidentified_bodies", ub_id, "admin_test", "admin", "Body identified and claimed"
    )
    assert database.fetch_all_saved_matches(confirmed=False).empty
    assert database.fetch_top_matches(mp_id).empty
    assert len(database.fetch_all_saved_matches(confirmed=False, include_archived=True)) == 1

    database.restore_record("unidentified_bodies", ub_id, "admin_test", "admin")
    assert len(database.fetch_all_saved_matches(confirmed=False)) == 1


def test_sql_injection_reason_and_bad_table_name(db_module):
    database, _ = db_module
    mp_id = database.insert_missing_person(_make_mp_data(name="Inject Test"))
    payload = "Found'; DROP TABLE audit_log; --"

    database.archive_record("missing_persons", mp_id, "officer_test", "police", payload)

    row = database.fetch_missing_persons(include_archived=True).iloc[0]
    assert row["archive_reason"] == payload

    audit = database.fetch_audit_log(limit=10)
    assert len(audit) == 1
    assert audit.iloc[0]["reason"] == payload

    for bad_table in ("users", "matches", "missing_persons; DROP TABLE users; --", ""):
        with pytest.raises(ValueError):
            database.archive_record(bad_table, mp_id, "admin_test", "admin", "test")
        with pytest.raises(ValueError):
            database.restore_record(bad_table, mp_id, "admin_test", "admin")
        with pytest.raises(ValueError):
            database.delete_record_permanently(bad_table, mp_id, "admin_test", "admin")
