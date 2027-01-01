# Examinations and Grading ERP

Academic software engineering project — Examinations and Grading Module,
VJTI M.Tech Computer Engineering.

A role-based application supporting the academic examination lifecycle:
master data, scheduling, eligibility, hall tickets, marks, grading,
result publication, grade cards, reporting and audit.

## Features by role

| Role | Demonstration functionality |
|---|---|
| ADMIN | Accounts, roles, status/password administration, academic master records, examination administration, reports and audit |
| EXAM_CELL | Examination and schedule planning, eligibility rules, hall tickets, marks review, grading schemes, result processing and analytics |
| FACULTY | Assigned courses, assessment marks, submission and reviewer feedback |
| STUDENT | Own timetable, eligibility, hall tickets, published results and grade-card PDF |

## Architecture

```mermaid
flowchart LR
    A[React and TypeScript] -->|REST API and JWT| B[FastAPI routers]
    B --> C[Services and repositories]
    C --> D[SQLAlchemy]
    D --> E[(PostgreSQL)]
    F[Alembic migrations] --> E
    C --> G[ReportLab PDFs and CSV]
```

Frontend: React, TypeScript, Vite. Backend: Python 3.12, FastAPI, Pydantic,
SQLAlchemy, Alembic. Database: PostgreSQL 16. Auth: Argon2id and signed JWT
with role-based and ownership checks. Tests: pytest and HTTP test client.
The initial migration includes 25 application tables; Alembic tracks its
own separate version table.

## Run locally (Windows PowerShell)

Prerequisites: Python, PostgreSQL, Node.js/npm, Git, and the repository's
configured database. Previously configured development environments do not
need repeated dependency installation or seeding.

For a new checkout:
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```
Edit the private backend/.env with your database connection and a strong,
unique JWT secret; provision the PostgreSQL database and its login using
your local administrator. Do not overwrite an existing .env. Never commit
private credentials.

Then, from backend:
```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

From a second terminal, in frontend:
```powershell
npm.cmd ci
npm.cmd run dev
```

Open http://localhost:5173; Swagger: http://127.0.0.1:8000/docs.
For a fresh empty demonstration database only, initialize roles/admin using
`python -m scripts.seed_auth` and follow the academic seed instructions.
Use the virtual-environment Python. Do not reseed an existing dataset.

## Optional Docker demonstration
After Stage 15 configuration has been installed, open Docker Desktop. To retain
existing local demonstration records, use the optional database-copy helper
**before** starting the Docker backend, as described in
[the Docker guide](docs/deployment/docker_demo.md).

```powershell
docker compose --env-file .env.docker -f compose.demo.yaml up -d --build --wait
docker compose --env-file .env.docker -f compose.demo.yaml ps
```

Open http://127.0.0.1:8080. The Docker database is separate from the original
PostgreSQL database. Normal `down` preserves the database volume; do not use
`down -v` when retaining data. Local-only demonstration; no public hosting
or production readiness is claimed.

## Testing and release evidence

- [Final testing evidence](docs/testing/final_release_evidence.md)
- [Implementation requirements traceability matrix (24 rows)](docs/requirements/implementation_rtm.csv)
- [RTM interpretation and coverage gaps](docs/requirements/implementation_traceability.md)
- [Release checklist](docs/release/RELEASE_CHECKLIST.md)

To rerun checks when required, in backend:
```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```
In frontend:
```powershell
npm.cmd run build
npm.cmd run lint
```

Use the current evidence report, not an expected test count, for release claims.

## Documentation
- [Database ERD (PlantUML)](docs/diagrams/database_erd.puml)
- [Database schema SQL](docs/database/initial_migration.sql)
- [Schema verification](docs/database/schema_verification.txt)
- [Project summary](docs/PROJECT_SUMMARY.md)
- [Local run guide](docs/deployment/local_run.md)
- [Docker demonstration guide](docs/deployment/docker_demo.md)
- [AI-assisted development prompts](docs/ai-prompts/)
- [Manual acceptance checklist](docs/testing/final_acceptance_checklist.md)

## Scope and limitations

This is an academic implementation, not an official VJTI production system.
The four-role model consolidates some institutional responsibilities.
Question-paper approval and student revaluation are not established in this
demo. Cross-term CGPA, formal moderation, institutional verification of hall
tickets/transcripts and specialized accreditation reporting are not established.
Fee and attendance evidence is supplied to eligibility rules rather than
integrated with an institutional system. The project has not undergone a
production security audit or formal stakeholder acceptance. PDFs and reports
are demonstration outputs. See the RTM for the requirement-level distinction.

Use only authorized or synthetic student records. Do not publish private
credentials, API tokens, real personal information, or database backups.
