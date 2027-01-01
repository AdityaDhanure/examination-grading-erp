# Stage 15 — Deployment

## Input to AI
Package the current ERP for a reproducible local Docker demonstration without modifying the existing Windows PostgreSQL database. Include separate credentials, persistent storage, restricted application role, migration startup, same-origin frontend/API routing, an optional non-destructive copy helper and a project summary.

## Design decisions
- Docker Compose with PostgreSQL 16, Python 3.12 backend and a Node 24 build/Nginx frontend.
- Only loopback frontend port is exposed; database and backend are internal.
- Separate generated private secrets; source environment stays untouched.
- Startup migrates one backend instance. Optional source clone restores only to an empty demo database in one transaction.
- No new application business logic, migrations or data alterations made by the source installer.
- Verify build/runtime on the user's Docker Desktop before claiming deployment passed.
