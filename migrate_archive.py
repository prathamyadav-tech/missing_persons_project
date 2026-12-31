"""
migrate_archive.py
Idempotent database migration adding soft-delete archive columns to
missing_persons and unidentified_bodies, and creating the audit_log table.

Safe to run multiple times. Checks information_schema before ALTER TABLE.

Usage:
    python migrate_archive.py
"""
ARCHIVE_TABLES = ("missing_persons", "unidentified_bodies")

ARCHIVE_COLUMNS = (
    ("is_archived", "TINYINT(1) NOT NULL DEFAULT 0"),
    ("archived_at", "DATETIME NULL"),
    ("archived_by", "VARCHAR(80) NULL"),
    ("archive_reason", "VARCHAR(255) NULL"),
)

AUDIT_LOG_DDL = """
CREATE TABLE IF NOT EXISTS audit_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    action VARCHAR(50) NOT NULL,
    table_name VARCHAR(64) NOT NULL,
    record_id INT NOT NULL,
    username VARCHAR(100) NOT NULL,
    reason VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""


def _column_exists(cursor, db_name: str, table_name: str, column_name: str) -> bool:
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s
          AND TABLE_NAME = %s
          AND COLUMN_NAME = %s
        """,
        (db_name, table_name, column_name),
    )
    row = cursor.fetchone()
    return bool(row and row[0] > 0)


def run_archive_migration(connection, db_name: str) -> dict:
    """
    Apply archive columns and audit_log table idempotently using an existing
    MySQL connection. Table and column names come strictly from hardcoded tuples.
    """
    added_columns: list[str] = []
    cursor = connection.cursor()
    try:
        for table_name in ARCHIVE_TABLES:
            for col_name, col_def in ARCHIVE_COLUMNS:
                if not _column_exists(cursor, db_name, table_name, col_name):
                    # Both table_name and col_name/col_def come from hardcoded constants.
                    cursor.execute(
                        f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"
                    )
                    added_columns.append(f"{table_name}.{col_name}")

        cursor.execute(AUDIT_LOG_DDL)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()

    return {
        "database": db_name,
        "added_columns": added_columns,
        "audit_log_ensured": True,
    }


def main():
    from db_config import DB_CONFIG, get_connection

    db_name = DB_CONFIG["database"]
    conn = get_connection()
    try:
        result = run_archive_migration(conn, db_name)
    finally:
        conn.close()

    if result["added_columns"]:
        print(f"Archive migration completed on '{db_name}'. Added columns:")
        for col in result["added_columns"]:
            print(f"  - {col}")
    else:
        print(f"Archive migration checked '{db_name}': all columns already present.")
    print("audit_log table ensured.")


if __name__ == "__main__":
    main()
