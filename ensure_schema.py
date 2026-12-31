"""Create the app schema on the private MySQL service before each Render deploy."""
from pathlib import Path
import re
import time

import mysql.connector
from db_config import DB_CONFIG, get_connection
from migrate_archive import run_archive_migration


SCHEMA_PATH = Path(__file__).with_name("schema.sql")
CREATE_TABLES = re.findall(
    r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+.*?;",
    SCHEMA_PATH.read_text(encoding="utf-8"),
    flags=re.IGNORECASE | re.DOTALL,
)

if not CREATE_TABLES:
    raise RuntimeError("No CREATE TABLE statements found in schema.sql")

for attempt in range(12):
    connection = None
    try:
        connection = get_connection(connection_timeout=10)
        cursor = connection.cursor()
        for statement in CREATE_TABLES:
            cursor.execute(statement)
        connection.commit()
        cursor.close()
        run_archive_migration(connection, DB_CONFIG["database"])
        connection.close()
        break
    except mysql.connector.Error:
        if connection is not None and connection.is_connected():
            connection.close()
        if attempt == 11:
            raise
        time.sleep(5)
