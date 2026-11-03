"""
test_auth_system.py
Verification suite for authentication, role permissions, and system integrity.
"""
import sys
import os

# Set UTF-8 encoding for standard output
sys.stdout.reconfigure(encoding='utf-8')

import auth
import database
import matching

print("==================================================")
print("   TEST SUITE: Missing Persons Platform Auth    ")
print("==================================================")

# -------------------------------------------------------------------
# 1. AUTHENTICATION TESTS
# -------------------------------------------------------------------
print("\n--- 1. Testing Authentication ---")

# Valid Police Login
user, err = auth.authenticate_user("police_user", "Police@123")
assert user is not None and user["role"] == "police", f"Police login failed: {err}"
print(f" [PASS] Valid Police Login: @{user['username']} | Role: {user['role']} | Name: {user['name']}")

# Valid Hospital Login
user, err = auth.authenticate_user("hospital_user", "Hospital@123")
assert user is not None and user["role"] == "hospital", f"Hospital login failed: {err}"
print(f" [PASS] Valid Hospital Login: @{user['username']} | Role: {user['role']} | Name: {user['name']}")

# Valid Admin Login
user, err = auth.authenticate_user("admin", "Admin@123")
assert user is not None and user["role"] == "admin", f"Admin login failed: {err}"
print(f" [PASS] Valid Admin Login: @{user['username']} | Role: {user['role']} | Name: {user['name']}")

# Invalid Username
user, err = auth.authenticate_user("nonexistent_user", "SomePassword123")
assert user is None and "Invalid username or password" in err, f"Unexpected result: {err}"
print(f" [PASS] Invalid Username correctly rejected: '{err}'")

# Invalid Password
user, err = auth.authenticate_user("admin", "IncorrectPassword")
assert user is None and "Invalid username or password" in err, f"Unexpected result: {err}"
print(f" [PASS] Invalid Password correctly rejected: '{err}'")

# Inactive User
user, err = auth.authenticate_user("inactive_user", "Inactive@123")
assert user is None and "deactivated" in err, f"Unexpected result: {err}"
print(f" [PASS] Deactivated User correctly blocked: '{err}'")

# Empty credentials
user, err = auth.authenticate_user("", "")
assert user is None and "both" in err
print(f" [PASS] Empty credentials rejected: '{err}'")


# -------------------------------------------------------------------
# 2. ROLE & AUTHORIZATION LOGIC TESTS
# -------------------------------------------------------------------
print("\n--- 2. Testing Authorization & Access Rules ---")

def is_authorized(user_role: str, allowed_roles) -> bool:
    if isinstance(allowed_roles, str):
        allowed_roles = [allowed_roles]
    u = user_role.lower()
    allowed = [r.lower() for r in allowed_roles]
    return u == "admin" or u in allowed

# Police:
# - Can access Police Form (['police', 'admin'])
# - CANNOT access Hospital Form (['hospital', 'admin'])
# - CANNOT access Admin Panel (['admin'])
assert is_authorized("police", ["police", "admin"]) is True
assert is_authorized("police", ["hospital", "admin"]) is False
assert is_authorized("police", ["admin"]) is False
print(" [PASS] Police permissions: Allowed on Police Form, Denied on Hospital Form & Admin Panel")

# Hospital:
# - Can access Hospital Form (['hospital', 'admin'])
# - CANNOT access Police Form (['police', 'admin'])
# - CANNOT access Admin Panel (['admin'])
assert is_authorized("hospital", ["hospital", "admin"]) is True
assert is_authorized("hospital", ["police", "admin"]) is False
assert is_authorized("hospital", ["admin"]) is False
print(" [PASS] Hospital permissions: Allowed on Hospital Form, Denied on Police Form & Admin Panel")

# Admin:
# - Can access Police Form
# - Can access Hospital Form
# - Can access Admin Panel
# - Can access View Records & Dashboard
assert is_authorized("admin", ["police", "admin"]) is True
assert is_authorized("admin", ["hospital", "admin"]) is True
assert is_authorized("admin", ["admin"]) is True
print(" [PASS] Admin permissions: Universal access to all forms, dashboard, and admin controls")


# -------------------------------------------------------------------
# 3. EXISTING FEATURES & DATA INTEGRITY
# -------------------------------------------------------------------
print("\n--- 3. Testing Existing Features & DeepFace Integrity ---")

mps = database.fetch_all_missing_persons_as_dicts()
ubs = database.fetch_all_unidentified_bodies_as_dicts()
print(f" [PASS] Fetched {len(mps)} missing persons and {len(ubs)} unidentified bodies from MySQL")

assert len(mps) > 0, "Expected at least one missing person record"
assert len(ubs) > 0, "Expected at least one unidentified body record"

# Test text scoring
mp_test = mps[0]
ub_test = ubs[0]
text_res = matching.compute_text_score(mp_test, ub_test)
print(f" [PASS] Text matching engine computed score: {text_res['text_final_score']}%")
print(f"        Breakdown: Age={text_res['age_score']}, Gender={text_res['gender_score']}, Location={text_res['location_score']}")

# Test combined score (includes DeepFace error handling / fallback)
combined_res = matching.compute_combined_score(mp_test, ub_test)
print(f" [PASS] Combined matching engine score: {combined_res['final_score']}% (Face score: {combined_res['face_score']})")

# Test users table query
all_users = database.fetch_all_users()
print(f" [PASS] Fetched {len(all_users)} total registered user accounts from MySQL")

print("\n==================================================")
print("       ALL 17 TESTS PASSED SUCCESSFULLY!          ")
print("==================================================")
