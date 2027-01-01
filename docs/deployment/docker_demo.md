# Reproducible local Docker deployment

The deployment consists of a PostgreSQL 16 database with a persistent named volume, a FastAPI backend with Alembic migrations, and an Nginx frontend serving the React production build. Only the frontend port is published, on 127.0.0.1:8080 by default. Database credentials and the JWT secret are saved in a private, ignored .env.docker file and generated on the target machine.

## Prerequisites
Docker Desktop running with Linux containers and Docker Compose. The source repository has backend/requirements.txt, backend/alembic, backend/app, backend/scripts, frontend/package.json and frontend/package-lock.json.

## Recommended path: use existing development demonstration records

From the project root, before starting the Docker backend:

```powershell
.\backend\.venv\Scripts\python.exe docker\clone_demo_database.py
docker compose --env-file .env.docker -f compose.demo.yaml up -d --build --wait
docker compose --env-file .env.docker -f compose.demo.yaml ps
Invoke-RestMethod "http://127.0.0.1:8080/api/v1/health/database"
```

The helper asks for the local PostgreSQL password using pg_dump, creates a private archive and copies it only into the empty Docker database. It does not alter the source database. The existing development login passwords remain usable in the clone; the JWT secret is different, so log in again. Keep the temporary archive private, because it contains data and password hashes.

The helper refuses an already initialized target; it does not drop tables or automatically reset volumes. Do not rerun the clone once imported.

## Alternative: fresh demonstration data

Skip the clone helper if a clean demo is preferred.

```powershell
docker compose --env-file .env.docker -f compose.demo.yaml up -d --build --wait
docker compose --env-file .env.docker -f compose.demo.yaml exec backend python -m scripts.seed_auth
docker compose --env-file .env.docker -f compose.demo.yaml exec backend python -m scripts.seed_academic
```

The normal starting commands automatically migrate the new database. The seed scripts are intended for a fresh demonstration database. Existing manually prepared examinations, marks and results are not copied by this option.

## Access and verification
- Application: http://127.0.0.1:8080
- API docs: http://127.0.0.1:8080/docs
- Health: http://127.0.0.1:8080/api/v1/health
- Database health: http://127.0.0.1:8080/api/v1/health/database

Verify the four roles, a published timetable, marks workflow, existing PDF downloads, reports and audit history using the final acceptance checklist.

## Stop and restart safely

```powershell
docker compose --env-file .env.docker -f compose.demo.yaml down
docker compose --env-file .env.docker -f compose.demo.yaml up -d --wait
```

The named database volume remains across normal down/up. Do not use `down -v` on a demonstration database you want to retain. Do not manually rotate the database password in .env.docker after its volume has been initialized; the role password must be changed in PostgreSQL as well.

## Troubleshooting

```powershell
docker compose --env-file .env.docker -f compose.demo.yaml logs --tail 80 db backend frontend
```

If 8080 is occupied, edit ERP_DEMO_PORT in .env.docker, then access the matching port. Do not expose the demo to the public Internet. A hosted service requires TLS, private DB networking, secret management, production hardening, backups and separate review. The local deployment uses a single backend instance that runs Alembic at startup.

No source credentials, private .env.docker values, generated database dumps or personal data should be committed or shared.
