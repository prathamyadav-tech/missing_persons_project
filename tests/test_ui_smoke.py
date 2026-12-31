"""
tests/test_ui_smoke.py
End-to-end UI smoke test using Streamlit AppTest with an in-memory mock DB layer.
Verifies widget keys, role-gated buttons, archive -> vanish -> admin toggle -> restore ->
permanent delete flow, matching dashboard close-both flow, and Home Audit Log tab.
Does NOT touch any real MySQL database.
"""
import datetime
import sys
import types
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class FakeStore:
    def __init__(self):
        self.missing_persons = [
            {
                "id": 1,
                "name": "Aarav Fiction",
                "age": 28,
                "gender": "Male",
                "last_seen_location": "Central Station",
                "last_seen_date": datetime.date(2026, 2, 1),
                "photo_path": None,
                "height_cm": 175,
                "distinguishing_marks": "Small scar on chin",
                "clothing_description": "Grey hoodie",
                "reported_by": "PS Test Station",
                "status": "Open",
                "is_archived": 0,
                "archived_at": None,
                "archived_by": None,
                "archive_reason": None,
                "created_at": datetime.datetime(2026, 2, 2, 10, 0),
            }
        ]
        self.unidentified_bodies = [
            {
                "id": 10,
                "approx_age": 29,
                "gender": "Male",
                "found_location": "River Park",
                "found_date": datetime.date(2026, 2, 3),
                "photo_path": None,
                "height_cm": 174,
                "distinguishing_marks": "Scar on chin",
                "clothing_description": "Dark hoodie",
                "reported_by": "City Mortuary",
                "status": "Open",
                "is_archived": 0,
                "archived_at": None,
                "archived_by": None,
                "archive_reason": None,
                "created_at": datetime.datetime(2026, 2, 3, 12, 0),
            }
        ]
        self.matches = [
            {
                "id": 100,
                "missing_person_id": 1,
                "unidentified_body_id": 10,
                "text_score": 82.0,
                "face_score": 78.0,
                "final_score": 80.0,
                "confirmed": False,
                "created_at": datetime.datetime(2026, 2, 4, 9, 0),
            }
        ]
        self.audit_log = []
        self.users = [
            {
                "id": 1,
                "username": "admin_demo",
                "name": "Admin User",
                "role": "admin",
                "active": True,
                "created_at": datetime.datetime(2026, 1, 1, 9, 0),
            }
        ]

    def _rows(self, table):
        if table == "missing_persons":
            return self.missing_persons
        if table == "unidentified_bodies":
            return self.unidentified_bodies
        raise ValueError(f"Invalid table name: '{table}'.")

    def _df(self, rows, status=None, include_archived=False):
        out = [
            r
            for r in rows
            if (include_archived or not r["is_archived"])
            and (status is None or r["status"] == status)
        ]
        if not out:
            return pd.DataFrame()
        return pd.DataFrame(out)

    def fetch_missing_persons(self, status=None, include_archived=False):
        return self._df(self.missing_persons, status, include_archived)

    def fetch_unidentified_bodies(self, status=None, include_archived=False):
        return self._df(self.unidentified_bodies, status, include_archived)

    def fetch_all_missing_persons_as_dicts(self, status=None, include_archived=False):
        return [
            dict(r)
            for r in self.missing_persons
            if (include_archived or not r["is_archived"])
            and (status is None or r["status"] == status)
        ]

    def fetch_all_unidentified_bodies_as_dicts(self, status=None, include_archived=False):
        return [
            dict(r)
            for r in self.unidentified_bodies
            if (include_archived or not r["is_archived"])
            and (status is None or r["status"] == status)
        ]

    def fetch_all_saved_matches(self, confirmed=None, include_archived=False):
        rows = []
        for m in self.matches:
            mp = next((x for x in self.missing_persons if x["id"] == m["missing_person_id"]), None)
            ub = next((x for x in self.unidentified_bodies if x["id"] == m["unidentified_body_id"]), None)
            if not mp or not ub:
                continue
            if confirmed is not None and bool(m["confirmed"]) != bool(confirmed):
                continue
            if not include_archived and (mp["is_archived"] or ub["is_archived"]):
                continue
            rows.append(
                {
                    "match_id": m["id"],
                    "text_score": m["text_score"],
                    "face_score": m["face_score"],
                    "final_score": m["final_score"],
                    "confirmed": int(bool(m["confirmed"])),
                    "created_at": m["created_at"],
                    "missing_person_id": mp["id"],
                    "missing_name": mp["name"],
                    "missing_age": mp["age"],
                    "missing_gender": mp["gender"],
                    "missing_photo": mp["photo_path"],
                    "mp_archived": mp["is_archived"],
                    "unidentified_body_id": ub["id"],
                    "body_age": ub["approx_age"],
                    "body_gender": ub["gender"],
                    "found_location": ub["found_location"],
                    "body_photo": ub["photo_path"],
                    "ub_archived": ub["is_archived"],
                }
            )
        return pd.DataFrame(rows) if rows else pd.DataFrame()

    def confirm_match(self, match_id):
        for m in self.matches:
            if m["id"] == match_id:
                m["confirmed"] = True
                for mp in self.missing_persons:
                    if mp["id"] == m["missing_person_id"]:
                        mp["status"] = "Matched"
                for ub in self.unidentified_bodies:
                    if ub["id"] == m["unidentified_body_id"]:
                        ub["status"] = "Matched"

    def archive_record(self, table, record_id, username, role, reason):
        role = str(role).lower()
        allowed = {"missing_persons": {"police", "admin"}, "unidentified_bodies": {"hospital", "admin"}}
        if table not in allowed:
            raise ValueError(f"Invalid table name: '{table}'.")
        if role not in allowed[table]:
            raise PermissionError(f"Role '{role}' cannot archive '{table}'.")
        for r in self._rows(table):
            if r["id"] == record_id:
                r["is_archived"] = 1
                r["archived_at"] = datetime.datetime(2026, 2, 5, 14, 0)
                r["archived_by"] = username
                r["archive_reason"] = reason
                self.audit_log.insert(
                    0,
                    {
                        "id": len(self.audit_log) + 1,
                        "action": "archive",
                        "table_name": table,
                        "record_id": record_id,
                        "username": username,
                        "reason": reason,
                        "created_at": datetime.datetime(2026, 2, 5, 14, 0),
                    },
                )
                return {"archived": True, "table": table, "record_id": record_id}
        raise LookupError("Not found")

    def restore_record(self, table, record_id, username, role):
        if str(role).lower() != "admin":
            raise PermissionError("Admin only")
        for r in self._rows(table):
            if r["id"] == record_id:
                r["is_archived"] = 0
                r["archived_at"] = None
                r["archived_by"] = None
                r["archive_reason"] = None
                self.audit_log.insert(
                    0,
                    {
                        "id": len(self.audit_log) + 1,
                        "action": "restore",
                        "table_name": table,
                        "record_id": record_id,
                        "username": username,
                        "reason": "Restored from archive",
                        "created_at": datetime.datetime(2026, 2, 5, 14, 5),
                    },
                )
                return {"restored": True, "table": table, "record_id": record_id}
        raise LookupError("Not found")

    def delete_record_permanently(self, table, record_id, username, role):
        if str(role).lower() != "admin":
            raise PermissionError("Admin only")
        rows = self._rows(table)
        before = len(rows)
        fk = "missing_person_id" if table == "missing_persons" else "unidentified_body_id"
        matches_before = len(self.matches)
        self.matches = [m for m in self.matches if m[fk] != record_id]
        matches_deleted = matches_before - len(self.matches)
        rows[:] = [r for r in rows if r["id"] != record_id]
        if len(rows) == before:
            raise LookupError("Not found")
        self.audit_log.insert(
            0,
            {
                "id": len(self.audit_log) + 1,
                "action": "delete",
                "table_name": table,
                "record_id": record_id,
                "username": username,
                "reason": "Permanent delete",
                "created_at": datetime.datetime(2026, 2, 5, 14, 10),
            },
        )
        return {
            "deleted": True,
            "table": table,
            "record_id": record_id,
            "matches_deleted": matches_deleted,
            "photo_deleted": False,
            "photo_refused": False,
        }

    def fetch_audit_log(self, limit=100):
        return pd.DataFrame(self.audit_log[:limit]) if self.audit_log else pd.DataFrame()

    def fetch_all_users(self):
        return pd.DataFrame(self.users)


@pytest.fixture
def fake_db(monkeypatch):
    store = FakeStore()

    fake_db_config = types.ModuleType("db_config")
    fake_db_config.DB_CONFIG = {}
    monkeypatch.setitem(sys.modules, "db_config", fake_db_config)

    fake_database = types.ModuleType("database")
    fake_database.ARCHIVE_REASONS = [
        "Person found alive",
        "Person found deceased and identified",
        "Body identified and claimed",
        "Entered by mistake or duplicate",
        "Other",
    ]
    fake_database.fetch_missing_persons = store.fetch_missing_persons
    fake_database.fetch_unidentified_bodies = store.fetch_unidentified_bodies
    fake_database.fetch_all_missing_persons_as_dicts = store.fetch_all_missing_persons_as_dicts
    fake_database.fetch_all_unidentified_bodies_as_dicts = store.fetch_all_unidentified_bodies_as_dicts
    fake_database.fetch_all_saved_matches = store.fetch_all_saved_matches
    fake_database.confirm_match = store.confirm_match
    fake_database.save_match = lambda *args, **kwargs: 101
    fake_database.archive_record = store.archive_record
    fake_database.restore_record = store.restore_record
    fake_database.delete_record_permanently = store.delete_record_permanently
    fake_database.fetch_audit_log = store.fetch_audit_log
    fake_database.fetch_all_users = store.fetch_all_users
    fake_database.get_user_by_username = lambda u: None
    fake_database.create_user = lambda *a, **kw: 2
    fake_database.update_user_status = lambda *a, **kw: None
    fake_database.insert_missing_person = lambda d: 2
    fake_database.insert_unidentified_body = lambda d: 11
    monkeypatch.setitem(sys.modules, "database", fake_database)

    # Stub deepface/matching so Matching_Dashboard loads instantaneously without TF weights
    fake_matching = types.ModuleType("matching")
    fake_matching.find_top_matches_for_missing_person = lambda mp, ubs, top_n=5: []
    monkeypatch.setitem(sys.modules, "matching", fake_matching)

    return store


def _set_session(at: AppTest, username: str, role: str, name: str):
    at.session_state["logged_in"] = True
    at.session_state["user_id"] = 1
    at.session_state["username"] = username
    at.session_state["role"] = role
    at.session_state["name"] = name


def test_police_close_then_admin_restore_and_delete(fake_db):
    # 1. Police logs into View Records and closes MP-1
    at = AppTest.from_file(str(PROJECT_ROOT / "pages" / "3_View_Records.py"), default_timeout=15)
    _set_session(at, "officer_demo", "police", "Inspector Demo")
    at.run()
    assert not at.exception

    # Police should NOT see "Show archived records" toggle or UB close button
    assert not any(t.key == "show_archived_mp" for t in at.toggle)
    assert not any(b.key == "archive_btn_unidentified_bodies_10" for b in at.button)

    # Police close button starts disabled until checkbox is checked
    close_btn = next(b for b in at.button if b.key == "archive_btn_missing_persons_1")
    assert close_btn.disabled is True

    cb = next(c for c in at.checkbox if c.key == "archive_confirm_missing_persons_1")
    cb.check().run()
    assert not at.exception

    close_btn = next(b for b in at.button if b.key == "archive_btn_missing_persons_1")
    assert close_btn.disabled is False
    close_btn.click().run()
    assert not at.exception

    # Record vanished from active missing persons list
    assert fake_db.missing_persons[0]["is_archived"] == 1
    assert not any(b.key == "archive_btn_missing_persons_1" for b in at.button)

    # 2. Admin toggles archived, restores, then permanently deletes
    at_admin = AppTest.from_file(str(PROJECT_ROOT / "pages" / "3_View_Records.py"), default_timeout=15)
    _set_session(at_admin, "admin_demo", "admin", "Admin User")
    at_admin.run()
    assert not at_admin.exception

    toggle_mp = next(t for t in at_admin.toggle if t.key == "show_archived_mp")
    toggle_mp.set_value(True).run()
    assert not at_admin.exception

    restore_btn = next(b for b in at_admin.button if b.key == "restore_btn_missing_persons_1")
    restore_btn.click().run()
    assert not at_admin.exception
    assert fake_db.missing_persons[0]["is_archived"] == 0

    # Permanent delete button disabled until DELETE typed
    del_btn = next(b for b in at_admin.button if b.key == "perm_delete_btn_missing_persons_1")
    assert del_btn.disabled is True

    del_input = next(ti for ti in at_admin.text_input if ti.key == "perm_delete_input_missing_persons_1")
    del_input.set_value("DELETE").run()
    assert not at_admin.exception

    del_btn = next(b for b in at_admin.button if b.key == "perm_delete_btn_missing_persons_1")
    assert del_btn.disabled is False
    del_btn.click().run()
    assert not at_admin.exception
    assert fake_db.missing_persons == []
    assert fake_db.matches == []
    assert [a["action"] for a in fake_db.audit_log] == ["delete", "restore", "archive"]


def test_matching_dashboard_confirm_and_close_both_admin(fake_db):
    at = AppTest.from_file(str(PROJECT_ROOT / "pages" / "4_Matching_Dashboard.py"), default_timeout=15)
    _set_session(at, "admin_demo", "admin", "Admin User")
    at.run()
    assert not at.exception

    confirm_btn = next(b for b in at.button if b.key == "confirm_q_100")
    confirm_btn.click().run()
    assert not at.exception
    assert fake_db.matches[0]["confirmed"] is True

    close_both_btn = next(b for b in at.button if b.key == "close_both_banner_100")
    close_both_btn.click().run()
    assert not at.exception
    assert fake_db.missing_persons[0]["is_archived"] == 1
    assert fake_db.unidentified_bodies[0]["is_archived"] == 1
    assert fake_db.missing_persons[0]["archive_reason"] == "Body identified and claimed"
    assert fake_db.unidentified_bodies[0]["archive_reason"] == "Body identified and claimed"


def test_home_admin_audit_log_tab_and_all_pages_render(fake_db):
    fake_db.archive_record("missing_persons", 1, "officer_demo", "police", "Person found alive")

    for role in ("admin", "police", "hospital"):
        at_home = AppTest.from_file(str(PROJECT_ROOT / "Home.py"), default_timeout=15)
        _set_session(at_home, f"{role}_demo", role, f"{role.title()} User")
        at_home.run()
        assert not at_home.exception

        if role == "admin":
            assert any(t.label == "Audit Log" for t in at_home.tabs)
        else:
            assert not any(t.label == "Audit Log" for t in at_home.tabs)

    for page_name, role in [
        ("1_Police_Form.py", "police"),
        ("1_Police_Form.py", "admin"),
        ("2_Hospital_Form.py", "hospital"),
        ("2_Hospital_Form.py", "admin"),
        ("3_View_Records.py", "hospital"),
        ("4_Matching_Dashboard.py", "police"),
        ("4_Matching_Dashboard.py", "hospital"),
    ]:
        at_page = AppTest.from_file(str(PROJECT_ROOT / "pages" / page_name), default_timeout=15)
        _set_session(at_page, f"{role}_demo", role, f"{role.title()} User")
        at_page.run()
        assert not at_page.exception, f"Exception on {page_name} as {role}: {at_page.exception}"
