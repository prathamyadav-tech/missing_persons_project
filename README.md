# Missing Persons ↔ Unidentified Bodies Matching Platform

A Streamlit prototype that connects two records that are normally kept apart: missing-person reports (police) and unidentified-remains records (hospitals and mortuaries). It ranks possible pairs using descriptive fields and face similarity, and a human reviewer makes every final decision.

> **Prototype notice:** use fictional records and photos only. The face score is an investigative lead, never an identification decision.

## The problem

- About 8.68 lakh people were reported missing in India in 2023, and only about 53% were traced.
- Roughly 50,000 unidentified bodies are found each year, and most are never identified.
- Missing-person records sit with the police and unidentified-body records sit with hospitals, so the two are rarely compared.
- Aadhaar biometric data cannot be used for this kind of search, so this project does not use it.

(Figures come from the project's research notes; verify them against your sources before citing.)

## Our approach

- Police and hospitals create **new** records with a photo and a physical description. No Aadhaar, fingerprint or iris data is collected.
- Matching combines a **text score** (age, gender, location, marks, clothing) and a **face score** (DeepFace) into one similarity percentage.
- The system only **suggests** the top candidates. A reviewer confirms or dismisses each pair (human in the loop).

## Features

- Role-based login (police, hospital, admin) with hashed passwords
- Missing-person intake form and unidentified-remains intake form with photo upload
- Searchable case archive
- Matching dashboard: top candidates with score, side-by-side photos and a field-by-field comparison
- Verification queue with confirm and dismiss actions
- Admin panel for user management

## Tech stack

| Layer | Technology |
|---|---|
| UI | Streamlit, custom CSS |
| Backend | Python 3.11 |
| Database | MySQL (`mysql-connector-python`) |
| Text matching | RapidFuzz |
| Face matching | DeepFace (TensorFlow, tf-keras, OpenCV) |
| Auth | Werkzeug password hashing |

## Local setup

1. Install MySQL and initialize the database:

   ```bash
   mysql -u root -p < schema.sql
   ```

2. Set `DB_HOST`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` in your environment. The application intentionally has no built-in database password fallback.
3. Install Python dependencies from `requirements.txt` in a Python 3.11 environment.
4. Run `streamlit run Home.py` and create the first administrator with `python create_admin.py`.

## Project structure

- `Home.py`: sign-in, role dashboard, and admin user management.
- `pages/1_Police_Form.py`: missing-person intake.
- `pages/2_Hospital_Form.py`: unidentified-remains intake.
- `pages/3_View_Records.py`: searchable case archive.
- `pages/4_Matching_Dashboard.py`: candidate ranking and human verification queue.
- `matching.py`: fuzzy descriptive scoring plus DeepFace photo comparison.
- `database.py`, `db_config.py`, `schema.sql`: MySQL access, environment configuration, and tables.
- `auth.py`, `style.py`: session/role helpers and shared interface styling.
- `create_admin.py`, `ensure_schema.py`: first-admin and schema setup scripts.

## Free deployment (demo, fictional data only)

This setup costs nothing. Free plans change often, so check each provider's current limits.

**App: Hugging Face Spaces** (Streamlit or Docker SDK). Its free CPU tier has enough RAM for DeepFace, but the app sleeps after a period of inactivity and wakes on the next visit.
**Database: a free MySQL-compatible host** such as TiDB Cloud Serverless or Aiven free MySQL.

1. Create the free database, then run `schema.sql` against it.
2. Set these as secrets in the Space (Settings → Variables and secrets): `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`. Cloud MySQL usually requires an SSL connection.
3. Push the repository to the Space. Use Python 3.11 and `opencv-python-headless` on the server.
4. Free hosts reset their disk on restart, so uploaded photos in `uploads/` are not permanent. For a demo, re-add records after a restart, or store images in the database or an external image host.
5. Create the first administrator with `python create_admin.py` against the cloud database, using a unique password of at least 12 characters.
6. Sign in and use fictional records and photos only. The first DeepFace comparison may download model files.

## Optional paid staging on Render

`render.yaml` defines a Docker web service and a private MySQL service, each with a persistent disk. The listed plans (2 CPU / 4 GB RAM web service, 512 MB MySQL) cost roughly $95/month in total at the time of writing. Review the charges on Render's confirmation screen before applying the Blueprint. The `ensure_schema.py` pre-deploy step creates any missing tables. Back up the database and app disk, and test a restore before relying on it.

## Responsible use

This is a prototype, not a production-security or compliance certification. Before using real names, case details, or face photos, review role-level data access, audit logging, retention and deletion, protected backups, hosting region, and applicable data-handling requirements. Face matching can be wrong and must always be confirmed by trained staff and independent verification (for example forensic or family identification).