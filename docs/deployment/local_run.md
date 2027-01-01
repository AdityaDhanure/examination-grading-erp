# Local deployment and demonstration guide

Stack: FastAPI, PostgreSQL, SQLAlchemy/Alembic and React/Vite. Run this guide from the repository root on Windows. The existing development database and manually prepared demonstration records are preserved.

## Existing installation

1. Confirm PostgreSQL is running and backend/.env remains configured.
2. From backend, activate the existing virtual environment if desired, or use the explicit executable:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

3. Use another terminal from the repository root:

```powershell
cd frontend
npm.cmd run build
npm.cmd run preview -- --host 127.0.0.1 --port 5173 --strictPort
```

The preview command serves the compiled frontend for a local demonstration. It is not an Internet-facing production web server. If port 5173 is busy, stop the other Vite instance rather than changing the port without updating the allowed CORS origin.

4. Open http://127.0.0.1:5173. API docs: http://127.0.0.1:8000/docs. Health: /api/v1/health and /api/v1/health/database.

## Fresh machine (separate demonstration database)

- Install a compatible Python, Node.js/npm and PostgreSQL.
- Create an application-owned database/role using the project setup procedure.
- Copy backend/.env.example to backend/.env. Set the actual DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD and a new random JWT_SECRET_KEY. Keep .env out of Git. Configure CORS_ORIGINS to match the frontend origin.
- In backend: create a virtual environment with python -m venv .venv, install requirements.txt, then run python -m alembic upgrade head using that environment.
- Run python -m scripts.seed_auth to create the administrator. Optionally run python -m scripts.seed_academic for demonstration academic data on the fresh database.
- In frontend: npm.cmd ci (when package-lock.json is present), then npm.cmd run build and npm.cmd run preview using port 5173.
- No real student credentials or manually created production data should be embedded in a public repository.

## Internet deployment

This local build/preview setup is for academic demonstration. A hosted deployment requires a real HTTPS reverse proxy/web host, a private PostgreSQL instance, secrets configured outside source control, backup policy, and frontend API/CORS configuration. Choose the hosting target separately before applying infrastructure changes.
