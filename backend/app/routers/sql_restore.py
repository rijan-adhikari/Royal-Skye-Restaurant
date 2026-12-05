from __future__ import annotations

import io
import os
import re

import psycopg2
import sqlparse
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.engine import make_url

from app import models
from app.deps import require_roles

router = APIRouter(prefix="/api/admin/restore/sql", tags=["database restore"])
ADMIN = (models.RoleName.admin,)
MAX_SQL_BYTES = 10 * 1024 * 1024
REQUIRED_TABLES = {"users", "orders", "bills", "payments"}


def _read_sql_backup(backup_file: UploadFile) -> tuple[str, dict]:
    if not backup_file.filename or not backup_file.filename.lower().endswith(".sql"):
        raise HTTPException(415, "Upload a plain PostgreSQL .sql backup file")
    raw = backup_file.file.read(MAX_SQL_BYTES + 1)
    if not raw:
        raise HTTPException(400, "The selected SQL file is empty")
    if len(raw) > MAX_SQL_BYTES:
        raise HTTPException(413, "SQL backup exceeds the 10 MB upload limit")
    try:
        script = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(415, "The SQL backup must be UTF-8 text")
    if "PostgreSQL database dump" not in script[:4096] or "Dumped by pg_dump" not in script[:4096]:
        raise HTTPException(415, "This file does not look like a plain pg_dump SQL export")

    created = set(re.findall(
        r'(?im)^\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:public\.)?"?([a-zA-Z0-9_]+)"?\s*\(',
        script,
    ))
    copy_tables = set(re.findall(
        r'(?im)^\s*COPY\s+public\."?([a-zA-Z0-9_]+)"?\s*\(',
        script,
    ))
    missing = sorted(REQUIRED_TABLES - created)
    if missing:
        raise HTTPException(422, "The backup is missing required tables: " + ", ".join(missing))
    if not copy_tables:
        raise HTTPException(422, "The SQL backup contains no PostgreSQL COPY data sections")
    return script, {
        "archive_format": "PostgreSQL plain SQL",
        "size_bytes": len(raw),
        "table_count": len(created),
        "tables": sorted(created)[:80],
        "copy_table_count": len(copy_tables),
    }


def _restore_connection():
    raw_url = os.environ.get("RESTORE_DATABASE_URL", "").strip()
    if not raw_url:
        raise HTTPException(503, "The dedicated Neon restore database is not configured")
    url = make_url(raw_url)
    if not url.host or not url.database or not url.username:
        raise HTTPException(503, "The Neon restore database connection is incomplete")
    if url.drivername.startswith("postgresql+"):
        url = url.set(drivername="postgresql")
    try:
        return psycopg2.connect(url.render_as_string(hide_password=False))
    except Exception:
        raise HTTPException(503, "Could not connect to the Neon restore database")


def _ensure_target_empty(connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*)
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relkind IN ('r', 'p', 'S', 'v', 'm', 'f')
        """)
        object_count = cursor.fetchone()[0]
        cursor.execute("""
            SELECT COUNT(*)
            FROM pg_type t
            JOIN pg_namespace n ON n.oid = t.typnamespace
            WHERE n.nspname = 'public' AND t.typtype IN ('e', 'd')
        """)
        custom_type_count = cursor.fetchone()[0]
    if object_count or custom_type_count:
        raise HTTPException(
            409,
            "The Neon production database is not empty. Import was stopped without changing it. "
            "Do not overwrite existing production data.",
        )


def _execute_statement(cursor, statement: str) -> None:
    clean = re.sub(r"(?m)^\s*--.*?$", "", statement).strip()
    if not clean:
        return
    upper = clean.upper()
    allowed = (
        upper.startswith("SET ")
        or upper.startswith("SELECT PG_CATALOG.SET_CONFIG")
        or upper.startswith("SELECT PG_CATALOG.SETVAL")
        or upper.startswith("CREATE TYPE ")
        or upper.startswith("CREATE TABLE ")
        or upper.startswith("CREATE SEQUENCE ")
        or upper.startswith("CREATE INDEX ")
        or upper.startswith("CREATE UNIQUE INDEX ")
        or upper.startswith("ALTER TABLE ")
        or upper.startswith("ALTER SEQUENCE ")
        or upper.startswith("COMMENT ON ")
    )
    if not allowed:
        raise ValueError("The SQL backup contains an unsupported statement")
    cursor.execute(clean)


def _apply_plain_dump(connection, script: str) -> None:
    sql_buffer: list[str] = []
    lines = script.splitlines(keepends=True)
    index = 0

    def flush_sql(cursor):
        if not sql_buffer:
            return
        chunk = "".join(sql_buffer)
        sql_buffer.clear()
        for statement in sqlparse.split(chunk):
            _execute_statement(cursor, statement)

    with connection.cursor() as cursor:
        while index < len(lines):
            line = lines[index]
            stripped = line.strip()
            if stripped.startswith("\\restrict ") or stripped.startswith("\\unrestrict "):
                index += 1
                continue

            copy_match = re.match(r"^\s*(COPY\s+.+?\s+FROM\s+stdin;)\s*$", line, re.IGNORECASE)
            if copy_match:
                flush_sql(cursor)
                copy_sql = copy_match.group(1)
                data_lines: list[str] = []
                index += 1
                while index < len(lines) and lines[index].strip() != r"\.":
                    data_lines.append(lines[index])
                    index += 1
                if index >= len(lines):
                    raise ValueError("A COPY data section is missing its terminator")
                cursor.copy_expert(copy_sql, io.StringIO("".join(data_lines)))
                index += 1
                continue

            if stripped.startswith("\\"):
                raise ValueError("The SQL backup contains an unsupported psql command")
            sql_buffer.append(line)
            index += 1

        flush_sql(cursor)


def _row_counts(connection) -> dict[str, int]:
    tables = (
        "bills", "orders", "payments", "expenses", "customers", "users",
        "payroll_entries", "payroll_payments", "cash_drawer_shifts",
        "cash_drawer_entries", "balance_transactions",
    )
    result: dict[str, int] = {}
    with connection.cursor() as cursor:
        for table in tables:
            cursor.execute(f'SELECT COUNT(*) FROM public."{table}"')
            result[table] = int(cursor.fetchone()[0])
    return result


@router.post("/preview")
def preview_sql_restore(backup_file: UploadFile = File(...), user=Depends(require_roles(*ADMIN))):
    _, manifest = _read_sql_backup(backup_file)
    return {
        "ok": True,
        "filename": backup_file.filename,
        **manifest,
        "message": "SQL backup validated. No database records were changed.",
    }


@router.post("")
def restore_plain_sql(
    backup_file: UploadFile = File(...),
    confirmation: str = Form(...),
    user=Depends(require_roles(*ADMIN)),
):
    if confirmation != "RESTORE ROYAL SKYE DATABASE":
        raise HTTPException(400, "Type the exact restore confirmation phrase")

    script, manifest = _read_sql_backup(backup_file)
    connection = _restore_connection()
    try:
        _ensure_target_empty(connection)
        _apply_plain_dump(connection, script)
        counts = _row_counts(connection)
        connection.commit()
        return {
            "ok": True,
            "message": "SQL backup imported into the empty Neon production database.",
            "filename": backup_file.filename,
            "size_bytes": manifest["size_bytes"],
            "table_count": manifest["table_count"],
            "row_counts": counts,
        }
    except HTTPException:
        connection.rollback()
        raise
    except Exception:
        connection.rollback()
        raise HTTPException(
            422,
            "SQL restore failed and was rolled back. The Neon production database was not partially imported.",
        )
    finally:
        connection.close()
