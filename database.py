"""
database.py
All MySQL access goes through this file so the Streamlit pages stay clean.
"""
import os
import pandas as pd
from db_config import DB_CONFIG, get_connection


ALLOWED_CASE_TABLES = {
    "missing_persons": {
        "archive_roles": {"police", "admin"},
        "match_fk_col": "missing_person_id",
    },
    "unidentified_bodies": {
        "archive_roles": {"hospital", "admin"},
        "match_fk_col": "unidentified_body_id",
    },
}

ARCHIVE_REASONS = [
    "Person found alive",
    "Person found deceased and identified",
    "Body identified and claimed",
    "Entered by mistake or duplicate",
    "Other",
]


def _validate_case_table(table: str) -> str:
    """Validate table name against hardcoded whitelist to prevent SQL injection."""
    if table not in ALLOWED_CASE_TABLES:
        raise ValueError(f"Invalid table name: '{table}'.")
    return table


def _normalize_role(role: str | None) -> str:
    return str(role or "").strip().lower()


def _log_audit(cursor, action: str, table_name: str, record_id: int, username: str, reason: str | None = None):
    """Insert an audit log entry inside an active database transaction."""
    clean_reason = reason[:255] if reason is not None else None
    cursor.execute(
        """
        INSERT INTO audit_log (action, table_name, record_id, username, reason)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (action, table_name, int(record_id), str(username).strip()[:100], clean_reason),
    )


def _safe_delete_photo(photo_path: str | None) -> tuple[bool, bool]:
    """
    Delete a photo file ONLY if its resolved real path resides strictly inside
    the resolved UPLOAD_ROOT directory (default: 'uploads').
    Returns (photo_deleted, photo_refused).
    """
    if not photo_path:
        return False, False

    upload_root = os.path.realpath(os.getenv("UPLOAD_ROOT", "uploads"))
    candidate = os.path.realpath(photo_path)

    try:
        inside_root = (
            os.path.commonpath([upload_root, candidate]) == upload_root
            and candidate != upload_root
        )
    except ValueError:
        # Different drives on Windows
        inside_root = False

    if not inside_root:
        return False, True

    if os.path.isfile(candidate):
        os.remove(candidate)
        return True, False

    return False, False


# ---------- INSERT FUNCTIONS ----------

def insert_missing_person(data: dict) -> int:
    """
    data keys: name, age, gender, last_seen_location, last_seen_date,
               photo_path, height_cm, distinguishing_marks,
               clothing_description, reported_by
    Returns the new row's id.
    """
    conn = get_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO missing_persons
        (name, age, gender, last_seen_location, last_seen_date, photo_path,
         height_cm, distinguishing_marks, clothing_description, reported_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    values = (
        data["name"], data["age"], data["gender"], data["last_seen_location"],
        data["last_seen_date"], data["photo_path"], data["height_cm"],
        data["distinguishing_marks"], data["clothing_description"], data["reported_by"],
    )
    cursor.execute(query, values)
    conn.commit()
    new_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return new_id


def insert_unidentified_body(data: dict) -> int:
    """
    data keys: approx_age, gender, found_location, found_date, photo_path,
               height_cm, distinguishing_marks, clothing_description, reported_by
    Returns the new row's id.
    """
    conn = get_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO unidentified_bodies
        (approx_age, gender, found_location, found_date, photo_path,
         height_cm, distinguishing_marks, clothing_description, reported_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    values = (
        data["approx_age"], data["gender"], data["found_location"], data["found_date"],
        data["photo_path"], data["height_cm"], data["distinguishing_marks"],
        data["clothing_description"], data["reported_by"],
    )
    cursor.execute(query, values)
    conn.commit()
    new_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return new_id


# ---------- FETCH FUNCTIONS ----------

def fetch_missing_persons(status: str = None, include_archived: bool = False) -> pd.DataFrame:
    conn = get_connection()
    query = "SELECT * FROM missing_persons"
    where_clauses = []
    params = []
    if status:
        where_clauses.append("status = %s")
        params.append(status)
    if not include_archived:
        where_clauses.append("is_archived = 0")
    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)
    query += " ORDER BY created_at DESC"
    df = pd.read_sql(query, conn, params=tuple(params))
    conn.close()
    return df


def fetch_unidentified_bodies(status: str = None, include_archived: bool = False) -> pd.DataFrame:
    conn = get_connection()
    query = "SELECT * FROM unidentified_bodies"
    where_clauses = []
    params = []
    if status:
        where_clauses.append("status = %s")
        params.append(status)
    if not include_archived:
        where_clauses.append("is_archived = 0")
    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)
    query += " ORDER BY created_at DESC"
    df = pd.read_sql(query, conn, params=tuple(params))
    conn.close()
    return df


def fetch_all_missing_persons_as_dicts(status: str = None, include_archived: bool = False) -> list:
    """
    Same as fetch_missing_persons but returns a list of plain dicts
    instead of a DataFrame — this is what matching.py expects.
    """
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    query = "SELECT * FROM missing_persons"
    where_clauses = []
    params = []
    if status:
        where_clauses.append("status = %s")
        params.append(status)
    if not include_archived:
        where_clauses.append("is_archived = 0")
    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)
    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def fetch_all_unidentified_bodies_as_dicts(status: str = None, include_archived: bool = False) -> list:
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    query = "SELECT * FROM unidentified_bodies"
    where_clauses = []
    params = []
    if status:
        where_clauses.append("status = %s")
        params.append(status)
    if not include_archived:
        where_clauses.append("is_archived = 0")
    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)
    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def get_missing_person_by_id(mp_id: int, include_archived: bool = False) -> pd.Series:
    df = fetch_missing_persons(include_archived=include_archived)
    row = df[df["id"] == mp_id]
    return row.iloc[0] if not row.empty else None


def get_unidentified_body_by_id(ub_id: int, include_archived: bool = False) -> pd.Series:
    df = fetch_unidentified_bodies(include_archived=include_archived)
    row = df[df["id"] == ub_id]
    return row.iloc[0] if not row.empty else None


# ---------- MATCH FUNCTIONS ----------

def save_match(missing_person_id: int, unidentified_body_id: int,
               text_score: float, face_score: float, final_score: float) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO matches
        (missing_person_id, unidentified_body_id, text_score, face_score, final_score)
        VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(query, (missing_person_id, unidentified_body_id, text_score, face_score, final_score))
    conn.commit()
    new_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return new_id


def fetch_top_matches(missing_person_id: int, limit: int = 5, include_archived: bool = False) -> pd.DataFrame:
    conn = get_connection()
    query = """
        SELECT m.*, u.found_location, u.found_date, u.photo_path AS body_photo,
               u.distinguishing_marks AS body_marks, u.gender AS body_gender
        FROM matches m
        JOIN unidentified_bodies u ON m.unidentified_body_id = u.id
        WHERE m.missing_person_id = %s
    """
    if not include_archived:
        query += " AND u.is_archived = 0"
    query += " ORDER BY m.final_score DESC LIMIT %s"
    df = pd.read_sql(query, conn, params=(missing_person_id, limit))
    conn.close()
    return df


def fetch_all_saved_matches(confirmed: bool = None, include_archived: bool = False) -> pd.DataFrame:
    """
    Returns every saved candidate match (from the 'matches' table) joined
    with basic info from both sides, so the dashboard can show a review queue.
    Pass confirmed=False to see only pending ones, confirmed=True for
    already-confirmed ones, or leave as None to see everything.
    When include_archived=False (default), hides pairs where either record is archived.
    """
    conn = get_connection()
    query = """
        SELECT m.id AS match_id, m.text_score, m.face_score, m.final_score,
               m.confirmed, m.created_at,
               mp.id AS missing_person_id, mp.name AS missing_name,
               mp.age AS missing_age, mp.gender AS missing_gender,
               mp.photo_path AS missing_photo,
               mp.is_archived AS mp_archived,
               ub.id AS unidentified_body_id, ub.approx_age AS body_age,
               ub.gender AS body_gender, ub.found_location,
               ub.photo_path AS body_photo,
               ub.is_archived AS ub_archived
        FROM matches m
        JOIN missing_persons mp ON m.missing_person_id = mp.id
        JOIN unidentified_bodies ub ON m.unidentified_body_id = ub.id
    """
    where_clauses = []
    params = []
    if confirmed is not None:
        where_clauses.append("m.confirmed = %s")
        params.append(confirmed)
    if not include_archived:
        where_clauses.append("mp.is_archived = 0")
        where_clauses.append("ub.is_archived = 0")
    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)
    query += " ORDER BY m.created_at DESC"
    df = pd.read_sql(query, conn, params=tuple(params))
    conn.close()
    return df


def confirm_match(match_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE matches SET confirmed = TRUE WHERE id = %s", (match_id,))
    # also mark both records as Matched
    cursor.execute("""
        UPDATE missing_persons mp
        JOIN matches m ON mp.id = m.missing_person_id
        SET mp.status = 'Matched' WHERE m.id = %s
    """, (match_id,))
    cursor.execute("""
        UPDATE unidentified_bodies ub
        JOIN matches m ON ub.id = m.unidentified_body_id
        SET ub.status = 'Matched' WHERE m.id = %s
    """, (match_id,))
    conn.commit()
    cursor.close()
    conn.close()


# ---------- USER & AUTH FUNCTIONS ----------

def get_user_by_username(username: str) -> dict | None:
    """Fetch a single user by username (dictionary with column names)."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    query = "SELECT * FROM users WHERE username = %s"
    cursor.execute(query, (username,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user


def get_user_by_id(user_id: int) -> dict | None:
    """Fetch a single user by ID."""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    query = "SELECT * FROM users WHERE id = %s"
    cursor.execute(query, (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user


def create_user(username: str, password_hash: str, name: str, role: str, active: bool = True) -> int:
    """Insert a new user account. Returns new user id."""
    conn = get_connection()
    cursor = conn.cursor()
    query = """
        INSERT INTO users (username, password_hash, name, role, active)
        VALUES (%s, %s, %s, %s, %s)
    """
    cursor.execute(query, (username, password_hash, name, role, active))
    conn.commit()
    new_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return new_id


def fetch_all_users() -> pd.DataFrame:
    """Fetch all users (excluding password hashes) as a DataFrame for admin review."""
    conn = get_connection()
    query = "SELECT id, username, name, role, active, created_at FROM users ORDER BY created_at DESC"
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def update_user_status(user_id: int, active: bool):
    """Activate or deactivate a user account."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET active = %s WHERE id = %s", (active, user_id))
    conn.commit()
    cursor.close()
    conn.close()


# ---------- ARCHIVE, RESTORE, PERMANENT DELETE & AUDIT LOG ----------

def archive_record(table: str, record_id: int, username: str, role: str, reason: str) -> dict:
    """
    Soft-delete (close/archive) a case record without changing its status column.
    Enforces table whitelist and role-based permissions at the database layer.
    """
    table = _validate_case_table(table)
    norm_role = _normalize_role(role)
    allowed_roles = ALLOWED_CASE_TABLES[table]["archive_roles"]
    if norm_role not in allowed_roles:
        raise PermissionError(
            f"Role '{role}' is not authorized to archive records in '{table}'."
        )

    clean_username = str(username or "").strip()
    if not clean_username:
        raise ValueError("Username is required to archive a record.")

    clean_reason = str(reason or "").strip()
    if not clean_reason:
        raise ValueError("An archive reason is required.")
    clean_reason = clean_reason[:255]

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT id, is_archived FROM {table} WHERE id = %s",
            (int(record_id),),
        )
        row = cursor.fetchone()
        if not row:
            raise LookupError(f"Record {record_id} not found in '{table}'.")
        if row["is_archived"]:
            raise ValueError(f"Record {record_id} in '{table}' is already archived.")

        cursor.execute(
            f"""
            UPDATE {table}
            SET is_archived = 1,
                archived_at = NOW(),
                archived_by = %s,
                archive_reason = %s
            WHERE id = %s
            """,
            (clean_username[:80], clean_reason, int(record_id)),
        )
        _log_audit(cursor, "archive", table, int(record_id), clean_username, clean_reason)
        conn.commit()
        return {"archived": True, "table": table, "record_id": int(record_id)}
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def restore_record(table: str, record_id: int, username: str, role: str) -> dict:
    """
    Restore an archived case record back to active lists.
    Restricted to admin role at the database layer.
    """
    table = _validate_case_table(table)
    if _normalize_role(role) != "admin":
        raise PermissionError("Only admin users can restore archived records.")

    clean_username = str(username or "").strip()
    if not clean_username:
        raise ValueError("Username is required to restore a record.")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT id, is_archived FROM {table} WHERE id = %s",
            (int(record_id),),
        )
        row = cursor.fetchone()
        if not row:
            raise LookupError(f"Record {record_id} not found in '{table}'.")
        if not row["is_archived"]:
            raise ValueError(f"Record {record_id} in '{table}' is not archived.")

        cursor.execute(
            f"""
            UPDATE {table}
            SET is_archived = 0,
                archived_at = NULL,
                archived_by = NULL,
                archive_reason = NULL
            WHERE id = %s
            """,
            (int(record_id),),
        )
        _log_audit(cursor, "restore", table, int(record_id), clean_username, "Restored from archive")
        conn.commit()
        return {"restored": True, "table": table, "record_id": int(record_id)}
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def delete_record_permanently(table: str, record_id: int, username: str, role: str) -> dict:
    """
    Permanently delete a record:
      1. Delete linked rows in matches
      2. Delete the record itself
      3. Delete the photo file on disk ONLY if it resolves strictly inside UPLOAD_ROOT
      4. Write an audit_log entry
    Restricted to admin role at the database layer.
    """
    table = _validate_case_table(table)
    if _normalize_role(role) != "admin":
        raise PermissionError("Only admin users can permanently delete records.")

    clean_username = str(username or "").strip()
    if not clean_username:
        raise ValueError("Username is required to permanently delete a record.")

    fk_col = ALLOWED_CASE_TABLES[table]["match_fk_col"]
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            f"SELECT id, photo_path FROM {table} WHERE id = %s",
            (int(record_id),),
        )
        row = cursor.fetchone()
        if not row:
            raise LookupError(f"Record {record_id} not found in '{table}'.")

        photo_path = row.get("photo_path")

        cursor.execute(f"DELETE FROM matches WHERE {fk_col} = %s", (int(record_id),))
        matches_deleted = cursor.rowcount

        cursor.execute(f"DELETE FROM {table} WHERE id = %s", (int(record_id),))

        photo_deleted, photo_refused = _safe_delete_photo(photo_path)
        audit_reason = (
            "Permanent delete (refused photo path outside uploads/)"
            if photo_refused
            else "Permanent delete"
        )
        _log_audit(cursor, "delete", table, int(record_id), clean_username, audit_reason)

        conn.commit()
        return {
            "deleted": True,
            "table": table,
            "record_id": int(record_id),
            "matches_deleted": matches_deleted,
            "photo_deleted": photo_deleted,
            "photo_refused": photo_refused,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def fetch_audit_log(limit: int = 100) -> pd.DataFrame:
    """Fetch the most recent audit_log entries."""
    safe_limit = max(1, min(int(limit), 1000))
    conn = get_connection()
    query = """
        SELECT id, action, table_name, record_id, username, reason, created_at
        FROM audit_log
        ORDER BY created_at DESC, id DESC
        LIMIT %s
    """
    df = pd.read_sql(query, conn, params=(safe_limit,))
    conn.close()
    return df