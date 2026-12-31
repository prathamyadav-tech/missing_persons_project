"""
create_admin.py
Setup script to create an initial Admin account in MySQL.

Usage:
    Interactive prompt:
        python create_admin.py

    Command-line arguments:
        python create_admin.py --username <username> --password <password> --name "<Full Name>"
"""
import sys
import argparse
import getpass
from werkzeug.security import generate_password_hash
import database


def main():
    parser = argparse.ArgumentParser(description="Create an Admin account for Missing Persons Matching Platform.")
    parser.add_argument("--username", help="Admin username")
    parser.add_argument("--password", help="Admin password")
    parser.add_argument("--name", help="Admin full name")
    args = parser.parse_args()

    print("==================================================")
    print("  Missing Persons Matching Platform - Admin Setup ")
    print("==================================================")

    # 1. Gather Username
    username = args.username
    if not username:
        username = input("Enter Admin Username: ").strip()
    else:
        username = username.strip()

    if not username:
        print("[ERROR] Username cannot be empty.")
        sys.exit(1)

    # Check if user already exists
    existing = database.get_user_by_username(username)
    if existing:
        print(f"[ERROR] A user with username '{username}' already exists (Role: {existing['role']}).")
        sys.exit(1)

    # 2. Gather Password
    password = args.password
    if not password:
        # Prompt password securely
        try:
            password = getpass.getpass("Enter Admin Password: ")
            confirm = getpass.getpass("Confirm Admin Password: ")
            if password != confirm:
                print("[ERROR] Passwords do not match.")
                sys.exit(1)
        except (KeyboardInterrupt, EOFError):
            print("\nSetup cancelled.")
            sys.exit(1)

    if not password or len(password) < 12:
        print("[ERROR] Password must be at least 12 characters long.")
        sys.exit(1)

    # 3. Gather Name
    name = args.name
    if not name:
        name = input("Enter Admin Full Name (e.g. System Administrator): ").strip()
    else:
        name = name.strip()

    if not name:
        name = "Administrator"

    # 4. Hash and Insert
    password_hash = generate_password_hash(password)
    try:
        user_id = database.create_user(
            username=username,
            password_hash=password_hash,
            name=name,
            role="admin",
            active=True,
        )
        print("\n--------------------------------------------------")
        print(f"[SUCCESS] Admin account created successfully!")
        print(f"  User ID : {user_id}")
        print(f"  Username: {username}")
        print(f"  Name    : {name}")
        print(f"  Role    : admin")
        print("--------------------------------------------------")
        print("You can now start the application and log in:")
        print("  streamlit run Home.py")
        print("==================================================")
    except Exception as e:
        print(f"[ERROR] Failed to insert admin into database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
