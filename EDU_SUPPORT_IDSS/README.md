# EDU-SUPPORT IDSS — Working Web Application

**A runnable educational prototype based on the assignment:** *Critical Analysis and Design of an Intelligent Decision Support System for Supporting At-Risk University Students.*

The app demonstrates the report's **data management → interpretable model → approved support rules → human adviser → tracked intervention → audit** pipeline. It uses **fictional students** and a **logistic regression classifier trained only on synthetic labels**. It is **not clinically, educationally, or statistically validated** and should never be used for decisions about real students without appropriate institutional review, model validation, security hardening, and authorization.

## 1. Run locally (Windows, macOS, Linux)

Requires **Python 3.10+**. Open a terminal or Windows PowerShell in this project folder:

```bash
python -m pip install -r requirements.txt
python run.py
```

On Windows, use `py` instead of `python` if needed.

Open **http://127.0.0.1:8000** in your browser.

### Demo accounts

- Advisor username: `advisor`
- Administrator username: `admin`
- Default demo password: `DemoPass!2026`

Override the seed password on first launch with `IDSS_DEMO_PASSWORD` (do so before creating the database). The default password is intentionally public, **suitable only for a local learning demonstration**. Do not expose the demo server on the internet. The web server is configured to bind to `127.0.0.1`.

On Windows PowerShell, if activating a virtual environment is restricted, use these commands *without activation*:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

To reset fictional demo records, stop the app, then remove **only the file** `edu_support_demo.sqlite3` from the project folder. The app will reinitialize demo users and fictitious records at next launch. **Do not run the reset step against an institution's database.**

## 2. Features

- **Academic-support dashboard** with sample risk distribution, priority worklist, search and risk filters.
- **Student profiles** with attendance, average assessments, missed assignments, recent LMS activity, course progress, and timestamps.
- **Interpretability**: logistic model contributions shown as *associations in the demo model*, not causal explanations.
- **Human review**: suggested supportive options; only an authenticated adviser can approve and log an intervention.
- **Follow-up tracking**: record action, rationale, due date, adviser, and completion.
- **Insufficient-evidence handling**: missing inputs result in `Insufficient data`, not an imputed zero.
- **What-if explorer** for experimenting with synthetic indicators without changing a student record.
- **Role-specific interface**: `advisor` can manage cases; `admin` can also see programme aggregates and audit history.
- **Server-side access checks**, signed sessions, CSRF tokens for state-changing requests, prepared ORM queries, HTML escaping, and audit events (not a replacement for production-grade security controls).

## 3. What is actually implemented?

| Assignment architecture component | Application feature |
|---|---|
| Data sources / database | Synthetic student records stored in SQLAlchemy database tables; manual indicators |
| Model base | Logistic regression fit to synthetic pseudo-labels, re-trained deterministically at startup |
| Knowledge base | Transparent condition-based *support suggestions* in `model.py` |
| Intelligent decision engine | Input validation → synthetic risk → explanation → supportive options |
| User interface | FastAPI + Jinja templates, responsive CSS, small JavaScript sandbox |
| Decision oversight | Explicit adviser action, signed-in identity, notes and audit events |
| Evaluation | Automated workflow tests; **no** real-world accuracy or fairness validation |

The four risk labels (**Low**, **Moderate**, **High**, **Insufficient data**) and **35% / 65% cutoff points** are illustrative display rules, not institutionally calibrated thresholds. The classification target is hypothetical; an actual deployment must prospectively define the outcome and validate against temporally held-out cohorts, including subgroup fairness. See `docs/PRODUCTION_GAPS.md`.

## 4. Optional: Use SQL Server with SSMS 18

The app runs with **SQLite by default**, so you can start quickly without installing or configuring a database server. Because the code uses **SQLAlchemy**, it can *also* use Microsoft SQL Server (with its ODBC driver installed).

1. Install **Microsoft ODBC Driver 18 for SQL Server** on Windows, and verify your SQL Server instance is running.
2. Install the optional Python driver:

   ```powershell
   py -m pip install pyodbc
   ```

3. In **SSMS 18**, run `sqlserver/Create_Demo_Database.sql` to create the dedicated `EDU_SUPPORT_DEMO` database. Do not connect to a production student database.
4. From PowerShell in the project folder, configure the instance name:

   ```powershell
   $env:IDSS_SQLSERVER_SERVER = '.\SQLEXPRESS'
   $env:IDSS_SQLSERVER_DB = 'EDU_SUPPORT_DEMO'
   py run.py
   ```

   Adjust the server name to match your installed SQL Server instance. For a default instance, `localhost` may be correct. By default, this uses **Windows Authentication**. Optional SQL Server authentication uses `IDSS_SQLSERVER_USER` and `IDSS_SQLSERVER_PASSWORD` environment variables.

5. Refresh the `EDU_SUPPORT_DEMO` database in SSMS Object Explorer. The app will create its tables when it first starts.

**Important:** SQL Server support uses the same SQLAlchemy models but cannot be independently end-to-end tested in this environment without your running SQL Server and ODBC driver. The tested out-of-the-box path is SQLite.

## 5. Test the app

From the project folder:

```bash
python -m pytest -q
```

Tests use a separate temporary SQLite database so your demo database is not modified.

## 6. Structure

```text
EDU_SUPPORT_IDSS/
├── app.py                 # HTTP routes, access checks, forms and audit events
├── database.py            # Database models (SQLite / SQL Server)
├── model.py               # Synthetic classifier, explanations, recommendation rules
├── seed.py                # Fictional student and demo account creation
├── run.py                 # Local development server
├── requirements.txt
├── templates/             # Login, dashboard, student cases, sandbox, admin report
├── static/                # Polished, responsive CSS and interactive JavaScript
├── sqlserver/             # Dedicated SQL Server database creation script
├── docs/                  # Architecture and production limitations
└── tests/                 # Automated integration tests
```

## 7. Important educational and security boundaries

- Only fictional data should be entered. **Never import real student personal records into this demo.**
- The model is **not trained on real university outcomes**; the apparent probabilities are illustrative outputs of synthetic model rules, not validated risk estimates.
- Suggestions are **not automated actions**. They must be reviewed by an advisor and students should not be punished or excluded on this basis.
- This local prototype is missing production SSO, access-policy reviews, external security assessment, monitoring, backups, audit retention controls, encryption at rest, and consent/notice workflows.
- Current authentication is intended for local demo use. Exposing it beyond `127.0.0.1` would be unsafe without significant hardening.

© 2026 — Educational demonstration.
