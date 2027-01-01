"""Copy the local development database into a NEW Docker demo database.

This helper never writes to the source database. It refuses a nonempty target,
keeps the source dump private in a temporary directory, and restores in one
transaction. Run before starting the Docker backend.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose", "--env-file", ".env.docker", "-f", "compose.demo.yaml"]


def run(command, **kwargs):
    return subprocess.run(command, cwd=ROOT, check=True, **kwargs)


def compose(*args, **kwargs):
    return run([*COMPOSE, *args], **kwargs)


def find_pg_dump():
    found = shutil.which("pg_dump")
    if found:
        return found
    windows = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "PostgreSQL" / "16" / "bin" / "pg_dump.exe"
    if windows.is_file():
        return str(windows)
    return "pg_dump"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pg-dump", default=find_pg_dump())
    parser.add_argument("--source-host", default="127.0.0.1")
    parser.add_argument("--source-port", default="5432")
    parser.add_argument("--source-user", default="exam_erp_user")
    parser.add_argument("--source-db", default="examination_grading_db")
    args = parser.parse_args()
    if not (ROOT / ".env.docker").exists():
        raise SystemExit("Private .env.docker is missing. Run the Stage 15 installer first.")
    compose("version")
    run([args.pg_dump, "--version"])
    print("Starting only the separate Docker PostgreSQL container.")
    compose("up", "-d", "--wait", "db")
    running = compose("ps", "--status", "running", "-q", "backend", capture_output=True, text=True).stdout.strip()
    if running:
        raise SystemExit("Docker backend is already running. Restore is intended for a new demo database only.")
    sql = "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE';"
    target_check = compose(
        "exec", "-T", "db", "sh", "-c",
        'export PGPASSWORD="$POSTGRES_PASSWORD"; exec psql -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Atc "$1"',
        "sh", sql, capture_output=True, text=True,
    ).stdout.strip()
    if target_check != "0":
        raise SystemExit("Docker target is not empty. Nothing was overwritten. Keep its data or use a separately named fresh deployment.")

    folder = Path(tempfile.mkdtemp(prefix="exam-erp-private-demo-"))
    archive = folder / "development-copy.dump"
    print("Creating a read-only source database dump. Enter the existing PostgreSQL password when prompted.")
    run([
        args.pg_dump, "-h", args.source_host, "-p", args.source_port, "-U", args.source_user,
        "-d", args.source_db, "-W", "--format=custom", "--no-owner", "--no-privileges",
        "--file", str(archive),
    ])
    print("Local private archive created:", archive)
    print("Restoring into the empty Docker database. The original database remains unchanged.")
    remote_archive = "/tmp/exam-erp-development-copy.dump"
    try:
        with archive.open("rb") as source:
            compose("exec", "-T", "db", "sh", "-c", "umask 077; cat > " + remote_archive, stdin=source)
        compose(
            "exec", "-T", "db", "sh", "-c",
            'export PGPASSWORD="$DB_PASSWORD"; exec pg_restore -h 127.0.0.1 -U "$DB_USER" -d "$POSTGRES_DB" '
            "--no-owner --no-privileges --single-transaction --exit-on-error " + remote_archive,
        )
    finally:
        subprocess.run([*COMPOSE, "exec", "-T", "db", "rm", "-f", remote_archive], cwd=ROOT, check=False)
    print("Database copy restored successfully.")
    print("Keep the local dump private; it contains demonstration records and password hashes.")
    print("Now start the full stack with docker compose --env-file .env.docker -f compose.demo.yaml up -d --build --wait.")


if __name__ == "__main__":
    main()
