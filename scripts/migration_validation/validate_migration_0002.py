from __future__ import annotations

import argparse
import csv
import io
import json
import logging
import os
import random
import shutil
import subprocess
import sys
import threading
import time
import uuid
from contextlib import nullcontext
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from importlib.util import find_spec
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

try:
    import psycopg  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - optional dependency in local mode
    psycopg = None


ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS_DIR = ROOT / "artifacts" / "migration_validation"
COMPOSE_FILE = ROOT / "docker-compose.migration-validation.yml"
LEGACY_SCHEMA_FILE = ROOT / "scripts" / "migration_validation" / "legacy_pre_0002_schema.sql"
TARGET_MIGRATION_FILE = ROOT / "migrations" / "sql" / "20260425_0002_datasets_and_data_points.sql"
LOG_FILE = ARTIFACTS_DIR / "harness.log"

POSTGRES_SERVICE = "db"
TOOLING_SERVICE = "tooling"
PROJECT_NAME = "migration0002"

DB_CLEAN = "marine_monitoring_clean"
DB_FAILURE = "marine_monitoring_failure"
DB_REFERENCE = "marine_monitoring_reference"
IGNORED_TABLES = {"alembic_version"}


PRECHECK_QUERIES = {
    "dataset_methodology_cross_tenant": """
        SELECT d.id, d.organization_id, d.methodology_id, m.organization_id AS referenced_organization_id
        FROM datasets d
        JOIN methodologies m ON m.id = d.methodology_id
        WHERE d.methodology_id IS NOT NULL
          AND d.organization_id <> m.organization_id
        ORDER BY d.id
        LIMIT 50
    """,
    "dataset_creator_cross_tenant": """
        SELECT d.id, d.organization_id, d.created_by_user_id, u.organization_id AS referenced_organization_id
        FROM datasets d
        JOIN users u ON u.id = d.created_by_user_id
        WHERE d.created_by_user_id IS NOT NULL
          AND d.organization_id <> u.organization_id
        ORDER BY d.id
        LIMIT 50
    """,
    "observation_dataset_cross_tenant": """
        SELECT o.id, o.organization_id, o.dataset_id, d.organization_id AS referenced_organization_id
        FROM observations o
        JOIN datasets d ON d.id = o.dataset_id
        WHERE o.dataset_id IS NOT NULL
          AND o.organization_id <> d.organization_id
        ORDER BY o.id
        LIMIT 50
    """,
    "ingestion_job_dataset_cross_tenant": """
        SELECT j.id, j.organization_id, j.dataset_id, d.organization_id AS referenced_organization_id
        FROM ingestion_jobs j
        JOIN datasets d ON d.id = j.dataset_id
        WHERE j.dataset_id IS NOT NULL
          AND j.organization_id <> d.organization_id
        ORDER BY j.id
        LIMIT 50
    """,
    "observations_missing_dataset": """
        SELECT COUNT(*) AS missing_dataset_count
        FROM observations
        WHERE dataset_id IS NULL
    """,
}


POSTCHECK_QUERIES = {
    **PRECHECK_QUERIES,
    "validated_constraints": """
        SELECT conname, convalidated
        FROM pg_constraint
        WHERE conname IN (
            'uq_users_org_id',
            'uq_methodologies_org_id',
            'uq_datasets_org_id',
            'fk_datasets_methodology_tenant',
            'fk_datasets_created_by_user_tenant',
            'fk_observations_dataset_tenant',
            'fk_ingestion_jobs_dataset_tenant'
        )
        ORDER BY conname
    """,
}


ROW_COUNT_QUERIES = {
    "organizations": "SELECT COUNT(*) AS count FROM organizations",
    "roles": "SELECT COUNT(*) AS count FROM roles",
    "users": "SELECT COUNT(*) AS count FROM users",
    "methodologies": "SELECT COUNT(*) AS count FROM methodologies",
    "datasets": "SELECT COUNT(*) AS count FROM datasets",
    "ingestion_jobs": "SELECT COUNT(*) AS count FROM ingestion_jobs",
    "observations": "SELECT COUNT(*) AS count FROM observations",
}


SCHEMA_QUERIES = {
    "tables": """
        SELECT table_name, table_type
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_name <> 'alembic_version'
        ORDER BY table_name
    """,
    "columns": """
        SELECT
            table_name,
            column_name,
            ordinal_position,
            data_type,
            udt_name,
            is_nullable,
            COALESCE(column_default, '') AS column_default,
            COALESCE(character_maximum_length::text, '') AS character_maximum_length,
            COALESCE(numeric_precision::text, '') AS numeric_precision,
            COALESCE(numeric_scale::text, '') AS numeric_scale,
            COALESCE(datetime_precision::text, '') AS datetime_precision
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name <> 'alembic_version'
        ORDER BY table_name, ordinal_position
    """,
    "constraints": r"""
        SELECT
            cls.relname AS table_name,
            con.conname,
            con.contype,
            con.convalidated,
            regexp_replace(pg_get_constraintdef(con.oid, true), '\s+', ' ', 'g') AS definition
        FROM pg_constraint con
        JOIN pg_class cls ON cls.oid = con.conrelid
        JOIN pg_namespace nsp ON nsp.oid = cls.relnamespace
        WHERE nsp.nspname = 'public'
          AND cls.relname <> 'alembic_version'
        ORDER BY cls.relname, con.conname
    """,
    "indexes": r"""
        SELECT
            tablename AS table_name,
            indexname,
            regexp_replace(indexdef, '\s+', ' ', 'g') AS indexdef
        FROM pg_indexes
        WHERE schemaname = 'public'
          AND tablename <> 'alembic_version'
        ORDER BY tablename, indexname
    """,
    "views": r"""
        SELECT
            table_name AS view_name,
            regexp_replace(view_definition, '\s+', ' ', 'g') AS view_definition
        FROM information_schema.views
        WHERE table_schema = 'public'
        ORDER BY table_name
    """,
}


def now_utc() -> datetime:
    return datetime.now(UTC)


def sql_literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, uuid.UUID):
        return f"'{value}'"
    if isinstance(value, datetime):
        return f"'{value.isoformat()}'"
    if isinstance(value, dict):
        encoded = json.dumps(value, separators=(",", ":")).replace("'", "''")
        return f"'{encoded}'::jsonb"
    text = str(value).replace("'", "''")
    return f"'{text}'"


def make_uuid(namespace: str) -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, namespace)


def normalize_whitespace(value: str) -> str:
    return " ".join(value.split())


def configure_logging() -> logging.Logger:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("migration_validation")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")

    file_handler = logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger


@dataclass
class CommandResult:
    command: list[str]
    returncode: int
    stdout: str


@dataclass
class SchemaDiff:
    status: str
    mismatches: list[str] = field(default_factory=list)
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class EnvironmentResult:
    name: str
    database: str
    prechecks: dict[str, list[dict[str, str]]] = field(default_factory=dict)
    postchecks: dict[str, list[dict[str, str]]] = field(default_factory=dict)
    row_counts_before: dict[str, int] = field(default_factory=dict)
    row_counts_after: dict[str, int] = field(default_factory=dict)
    migration_returncode: int | None = None
    migration_duration_seconds: float | None = None
    migration_log: Path | None = None
    lock_samples_path: Path | None = None
    rollback_verified: bool | None = None
    success: bool = False
    issues: list[str] = field(default_factory=list)


class LockSampler(threading.Thread):
    def __init__(
        self,
        backend: "ExecutionBackend",
        database: str,
        appname: str,
        output_path: Path,
        logger: logging.Logger,
    ) -> None:
        super().__init__(daemon=True)
        self.backend = backend
        self.database = database
        self.appname = appname
        self.output_path = output_path
        self.logger = logger
        self._stop_event = threading.Event()
        self.rows: list[dict[str, str]] = []
        self.errors: list[str] = []

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        query = f"""
            SELECT
                NOW() AS sampled_at,
                a.pid,
                a.state,
                COALESCE(a.wait_event_type, '') AS wait_event_type,
                COALESCE(a.wait_event, '') AS wait_event,
                l.mode,
                l.granted,
                COALESCE(c.relname, '') AS relation_name
            FROM pg_stat_activity a
            JOIN pg_locks l ON l.pid = a.pid
            LEFT JOIN pg_class c ON c.oid = l.relation
            WHERE a.application_name = '{self.appname}'
            ORDER BY sampled_at, relation_name, l.mode
        """
        while not self._stop_event.is_set():
            try:
                self.rows.extend(self.backend.query_csv(self.database, query))
            except Exception as exc:  # pragma: no cover - depends on live backend
                message = f"Lock sampling failed: {exc}"
                self.errors.append(message)
                self.logger.warning(message)
            time.sleep(0.5)

        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with self.output_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "sampled_at",
                    "pid",
                    "state",
                    "wait_event_type",
                    "wait_event",
                    "mode",
                    "granted",
                    "relation_name",
                ],
            )
            writer.writeheader()
            writer.writerows(self.rows)


class ExecutionBackend:
    name: str

    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def describe(self) -> str:
        raise NotImplementedError

    def start(self) -> None:
        raise NotImplementedError

    def stop(self, keep_environment: bool) -> None:
        raise NotImplementedError

    def psql(
        self,
        database: str,
        *,
        sql: str | None = None,
        sql_file: Path | None = None,
        check: bool = True,
        appname: str | None = None,
    ) -> CommandResult:
        raise NotImplementedError

    def query_csv(self, database: str, sql: str) -> list[dict[str, str]]:
        raise NotImplementedError

    def recreate_database(self, database: str) -> None:
        raise NotImplementedError

    def apply_reference_schema(self, database: str) -> None:
        raise NotImplementedError

    def is_available(self) -> tuple[bool, str]:
        raise NotImplementedError


class DockerBackend(ExecutionBackend):
    name = "docker"

    def __init__(self, logger: logging.Logger) -> None:
        super().__init__(logger)
        self.docker_path = shutil.which("docker")

    def describe(self) -> str:
        return f"Docker compose via {self.docker_path}"

    def is_available(self) -> tuple[bool, str]:
        if self.docker_path is None:
            return False, "docker not found on PATH"
        try:
            result = self.run_command([self.docker_path, "version"], check=False)
        except RuntimeError as exc:
            return False, str(exc)
        if result.returncode != 0:
            return False, result.stdout.strip() or "docker version failed"
        return True, "docker available"

    def run_command(
        self,
        command: list[str],
        *,
        input_text: str | None = None,
        input_file: Path | None = None,
        check: bool = True,
        env: dict[str, str] | None = None,
    ) -> CommandResult:
        context_manager = input_file.open("r", encoding="utf-8") if input_file else nullcontext(None)
        try:
            with context_manager as handle:
                completed = subprocess.run(
                    command,
                    cwd=ROOT,
                    input=input_text,
                    stdin=handle,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    check=False,
                    env=env,
                )
        except FileNotFoundError as exc:  # pragma: no cover - environment dependent
            raise RuntimeError(f"Required executable was not found: {command[0]}") from exc

        result = CommandResult(command=command, returncode=completed.returncode, stdout=completed.stdout)
        if check and result.returncode != 0:
            raise RuntimeError(f"Command failed ({result.returncode}): {' '.join(command)}\n{result.stdout}")
        return result

    def compose(self, *args: str, check: bool = True) -> CommandResult:
        command = [self.docker_path or "docker", "compose", "-f", str(COMPOSE_FILE), "-p", PROJECT_NAME, *args]
        self.logger.info("Running docker compose command: %s", " ".join(command))
        return self.run_command(command, check=check)

    def start(self) -> None:
        self.logger.info("Starting Docker validation backend.")
        self.compose("up", "-d", POSTGRES_SERVICE)
        self.wait_for_postgres()

    def stop(self, keep_environment: bool) -> None:
        if keep_environment or self.docker_path is None:
            return
        self.logger.info("Stopping Docker validation backend.")
        self.compose("down", "-v", check=False)

    def wait_for_postgres(self) -> None:
        deadline = time.time() + 180
        while time.time() < deadline:
            result = self.compose("exec", "-T", POSTGRES_SERVICE, "pg_isready", "-U", "marine_user", "-d", "postgres", check=False)
            if result.returncode == 0:
                self.logger.info("Docker PostgreSQL is healthy.")
                return
            time.sleep(2)
        raise TimeoutError("Docker PostgreSQL did not become healthy in time.")

    def psql(
        self,
        database: str,
        *,
        sql: str | None = None,
        sql_file: Path | None = None,
        check: bool = True,
        appname: str | None = None,
    ) -> CommandResult:
        command = [
            self.docker_path or "docker",
            "compose",
            "-f",
            str(COMPOSE_FILE),
            "-p",
            PROJECT_NAME,
            "exec",
            "-T",
        ]
        if appname:
            command.extend(["-e", f"PGAPPNAME={appname}"])
        command.extend(
            [
                POSTGRES_SERVICE,
                "psql",
                "-X",
                "-v",
                "ON_ERROR_STOP=1",
                "-U",
                "marine_user",
                "-d",
                database,
            ]
        )
        if sql is not None:
            command.extend(["-c", sql])
            self.logger.info("Executing psql command on %s.", database)
            return self.run_command(command, check=check)
        if sql_file is None:
            raise ValueError("Either sql or sql_file is required.")
        self.logger.info("Executing SQL file %s on %s.", sql_file, database)
        return self.run_command(command, input_file=sql_file, check=check)

    def query_csv(self, database: str, sql: str) -> list[dict[str, str]]:
        command = [
            self.docker_path or "docker",
            "compose",
            "-f",
            str(COMPOSE_FILE),
            "-p",
            PROJECT_NAME,
            "exec",
            "-T",
            POSTGRES_SERVICE,
            "psql",
            "-X",
            "--csv",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "marine_user",
            "-d",
            database,
            "-c",
            sql,
        ]
        result = self.run_command(command, check=True)
        return list(csv.DictReader(io.StringIO(result.stdout)))

    def recreate_database(self, database: str) -> None:
        self.logger.info("Recreating Docker database %s.", database)
        self.psql("postgres", sql=f"DROP DATABASE IF EXISTS {database} WITH (FORCE);")
        self.psql("postgres", sql=f"CREATE DATABASE {database};")

    def apply_reference_schema(self, database: str) -> None:
        self.logger.info("Applying Alembic reference schema to %s via Docker tooling.", database)
        alembic_url = f"postgresql+psycopg://marine_user:marine_password@db:5432/{database}"
        database_url = f"postgresql+asyncpg://marine_user:marine_password@db:5432/{database}"
        self.compose("build", TOOLING_SERVICE)
        command = [
            self.docker_path or "docker",
            "compose",
            "-f",
            str(COMPOSE_FILE),
            "-p",
            PROJECT_NAME,
            "run",
            "--rm",
            "-e",
            f"ALEMBIC_DATABASE_URL={alembic_url}",
            "-e",
            f"DATABASE_URL={database_url}",
            TOOLING_SERVICE,
            "alembic",
            "upgrade",
            "head",
        ]
        self.run_command(command, check=True)


class LocalBackend(ExecutionBackend):
    name = "local"

    def __init__(self, logger: logging.Logger) -> None:
        super().__init__(logger)
        self.host = os.getenv("MIGRATION_VALIDATION_PGHOST", os.getenv("PGHOST", "localhost"))
        self.port = int(os.getenv("MIGRATION_VALIDATION_PGPORT", os.getenv("PGPORT", "5432")))
        self.user = os.getenv("MIGRATION_VALIDATION_PGUSER", os.getenv("PGUSER", "postgres"))
        self.password = os.getenv("MIGRATION_VALIDATION_PGPASSWORD", os.getenv("PGPASSWORD", "postgres"))
        self.maintenance_db = os.getenv("MIGRATION_VALIDATION_PGDATABASE", os.getenv("PGDATABASE", "postgres"))
        self.psql_path = os.getenv("MIGRATION_VALIDATION_PSQL_PATH") or shutil.which("psql")
        self.alembic_executable = shutil.which("alembic")
        self.alembic_module_available = find_spec("alembic") is not None
        self.psycopg_available = psycopg is not None

    def describe(self) -> str:
        return f"Local PostgreSQL {self.user}@{self.host}:{self.port}/{self.maintenance_db}"

    def is_available(self) -> tuple[bool, str]:
        if self.psycopg_available:
            try:
                with self.connect(self.maintenance_db, autocommit=True):
                    return True, "local PostgreSQL reachable via psycopg"
            except Exception as exc:  # pragma: no cover - environment dependent
                self.logger.warning("Local psycopg probe failed: %s", exc)
        if self.psql_path:
            result = self.run_psql_command(self.maintenance_db, sql="SELECT 1;", check=False)
            if result.returncode == 0:
                return True, "local PostgreSQL reachable via psql"
            return False, result.stdout.strip() or "local psql connectivity failed"
        return False, "local PostgreSQL not reachable; psycopg/psql unavailable"

    def start(self) -> None:
        self.logger.info("Using local PostgreSQL validation backend.")

    def stop(self, keep_environment: bool) -> None:
        self.logger.info("Local PostgreSQL backend does not manage lifecycle; nothing to stop.")

    def connect(self, database: str, *, autocommit: bool = False):
        if psycopg is None:  # pragma: no cover - optional dependency
            raise RuntimeError("psycopg is not installed.")
        conn = psycopg.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            dbname=database,
            autocommit=autocommit,
        )
        return conn

    def run_psql_command(
        self,
        database: str,
        *,
        sql: str | None = None,
        sql_file: Path | None = None,
        check: bool = True,
        appname: str | None = None,
    ) -> CommandResult:
        if not self.psql_path:
            raise RuntimeError("psql is not available for local execution.")
        env = os.environ.copy()
        env.update(
            {
                "PGHOST": self.host,
                "PGPORT": str(self.port),
                "PGUSER": self.user,
                "PGPASSWORD": self.password,
                "PGDATABASE": database,
            }
        )
        if appname:
            env["PGAPPNAME"] = appname
        command = [
            self.psql_path,
            "-X",
            "-v",
            "ON_ERROR_STOP=1",
            "-d",
            database,
        ]
        if sql is not None:
            command.extend(["-c", sql])
        context_manager = sql_file.open("r", encoding="utf-8") if sql_file else nullcontext(None)
        try:
            with context_manager as handle:
                completed = subprocess.run(
                    command,
                    cwd=ROOT,
                    stdin=handle,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    check=False,
                    env=env,
                )
        except FileNotFoundError as exc:  # pragma: no cover - environment dependent
            raise RuntimeError("psql was not found for local execution.") from exc

        result = CommandResult(command=command, returncode=completed.returncode, stdout=completed.stdout)
        if check and result.returncode != 0:
            raise RuntimeError(f"Command failed ({result.returncode}): {' '.join(command)}\n{result.stdout}")
        return result

    def psql(
        self,
        database: str,
        *,
        sql: str | None = None,
        sql_file: Path | None = None,
        check: bool = True,
        appname: str | None = None,
    ) -> CommandResult:
        if self.psql_path:
            self.logger.info("Executing local psql against %s.", database)
            return self.run_psql_command(database, sql=sql, sql_file=sql_file, check=check, appname=appname)

        if not self.psycopg_available:
            raise RuntimeError("Neither psql nor psycopg is available for local SQL execution.")

        self.logger.warning("psql is unavailable; falling back to psycopg execution for %s.", database)
        script = sql if sql is not None else sql_file.read_text(encoding="utf-8") if sql_file else None
        if script is None:
            raise ValueError("Either sql or sql_file is required.")
        try:
            with self.connect(database, autocommit=True) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(script)
            return CommandResult(command=["psycopg-execute"], returncode=0, stdout="Executed via psycopg")
        except Exception as exc:
            if check:
                raise RuntimeError(f"psycopg execution failed for {database}: {exc}") from exc
            return CommandResult(command=["psycopg-execute"], returncode=1, stdout=str(exc))

    def query_csv(self, database: str, sql: str) -> list[dict[str, str]]:
        if self.psycopg_available:
            with self.connect(database, autocommit=True) as conn:
                with conn.cursor() as cursor:
                    cursor.execute(sql)
                    columns = [description.name for description in cursor.description]
                    rows = cursor.fetchall()
            return [{column: "" if value is None else str(value) for column, value in zip(columns, row)} for row in rows]

        if not self.psql_path:
            raise RuntimeError("Neither psycopg nor psql is available for local querying.")

        env = os.environ.copy()
        env.update(
            {
                "PGHOST": self.host,
                "PGPORT": str(self.port),
                "PGUSER": self.user,
                "PGPASSWORD": self.password,
                "PGDATABASE": database,
            }
        )
        command = [
            self.psql_path,
            "-X",
            "--csv",
            "-v",
            "ON_ERROR_STOP=1",
            "-d",
            database,
            "-c",
            sql,
        ]
        completed = subprocess.run(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
            env=env,
        )
        if completed.returncode != 0:
            raise RuntimeError(f"Local psql query failed ({completed.returncode}): {completed.stdout}")
        return list(csv.DictReader(io.StringIO(completed.stdout)))

    def recreate_database(self, database: str) -> None:
        self.logger.info("Recreating local database %s.", database)
        if not self.psycopg_available:
            raise RuntimeError("Local database recreation requires psycopg.")
        with self.connect(self.maintenance_db, autocommit=True) as conn:
            with conn.cursor() as cursor:
                cursor.execute(f"DROP DATABASE IF EXISTS {database} WITH (FORCE);")
                cursor.execute(f"CREATE DATABASE {database};")

    def apply_reference_schema(self, database: str) -> None:
        self.logger.info("Applying Alembic reference schema to %s via local tooling.", database)
        alembic_url = self.alembic_url(database)
        database_url = self.async_database_url(database)
        env = os.environ.copy()
        env["ALEMBIC_DATABASE_URL"] = alembic_url
        env["DATABASE_URL"] = database_url

        if self.alembic_module_available:
            command = [sys.executable, "-m", "alembic", "upgrade", "head"]
        elif self.alembic_executable:
            command = [self.alembic_executable, "upgrade", "head"]
        else:
            raise RuntimeError("Alembic is not available locally; cannot build reference schema.")

        self.logger.info("Running Alembic command: %s", " ".join(command))
        completed = subprocess.run(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
            env=env,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                f"Alembic reference schema creation failed ({completed.returncode}):\n{completed.stdout}"
            )

    def alembic_url(self, database: str) -> str:
        return (
            f"postgresql+psycopg://{quote_plus(self.user)}:{quote_plus(self.password)}"
            f"@{self.host}:{self.port}/{database}"
        )

    def async_database_url(self, database: str) -> str:
        return (
            f"postgresql+asyncpg://{quote_plus(self.user)}:{quote_plus(self.password)}"
            f"@{self.host}:{self.port}/{database}"
        )


class MigrationValidationRunner:
    def __init__(self, keep_environment: bool) -> None:
        self.keep_environment = keep_environment
        self.logger = configure_logging()
        self.backend: ExecutionBackend | None = None

    def select_backend(self) -> None:
        candidates: list[ExecutionBackend] = [DockerBackend(self.logger), LocalBackend(self.logger)]
        errors: list[str] = []

        for candidate in candidates:
            available, message = candidate.is_available()
            self.logger.info("Backend probe [%s]: %s", candidate.name, message)
            if not available:
                errors.append(f"{candidate.name}: {message}")
                continue

            try:
                candidate.start()
            except Exception as exc:
                errors.append(f"{candidate.name}: start failed: {exc}")
                self.logger.error("Backend %s failed to start: %s", candidate.name, exc)
                try:
                    candidate.stop(keep_environment=False)
                except Exception as stop_exc:  # pragma: no cover - best effort cleanup
                    self.logger.warning("Backend %s cleanup failed: %s", candidate.name, stop_exc)
                continue

            self.backend = candidate
            self.logger.info("Selected execution backend: %s (%s)", candidate.name, candidate.describe())
            return

        raise RuntimeError(
            "No usable database execution backend was available. Attempts: " + " | ".join(errors)
        )

    def stop(self) -> None:
        if self.backend is not None:
            self.backend.stop(self.keep_environment)

    def require_backend(self) -> ExecutionBackend:
        if self.backend is None:
            raise RuntimeError("Execution backend has not been selected.")
        return self.backend

    def snapshot_row_counts(self, database: str) -> dict[str, int]:
        backend = self.require_backend()
        counts: dict[str, int] = {}
        for name, query in ROW_COUNT_QUERIES.items():
            rows = backend.query_csv(database, query)
            counts[name] = int(rows[0]["count"])
            self.logger.info("Row count [%s][%s] = %s", database, name, counts[name])
        return counts

    def run_checks(self, database: str, queries: dict[str, str], label: str) -> dict[str, list[dict[str, str]]]:
        backend = self.require_backend()
        results: dict[str, list[dict[str, str]]] = {}
        for name, query in queries.items():
            rows = backend.query_csv(database, query)
            self.logger.info("Check [%s][%s][%s] returned %s row(s).", database, label, name, len(rows))
            results[name] = rows
        return results

    def write_seed_sql(self, environment_name: str, failure: bool) -> Path:
        randomizer = random.Random(20260504 if not failure else 20260505)
        path = ARTIFACTS_DIR / f"{environment_name}_seed.sql"
        timestamp = datetime(2026, 5, 4, 12, 0, tzinfo=UTC)

        organizations: list[dict[str, object]] = []
        roles: list[dict[str, object]] = []
        users: list[dict[str, object]] = []
        user_roles: list[dict[str, object]] = []
        refresh_tokens: list[dict[str, object]] = []
        methodologies: list[dict[str, object]] = []
        units: list[dict[str, object]] = []
        indicators: list[dict[str, object]] = []
        sites: list[dict[str, object]] = []
        stations: list[dict[str, object]] = []
        sensors: list[dict[str, object]] = []
        datasets: list[dict[str, object]] = []
        jobs: list[dict[str, object]] = []
        observations: list[dict[str, object]] = []
        aggregations: list[dict[str, object]] = []
        alert_rules: list[dict[str, object]] = []
        alert_events: list[dict[str, object]] = []

        observation_id = 1
        aggregation_id = 1

        for org_index in range(4):
            org_id = make_uuid(f"org:{environment_name}:{org_index}")
            organizations.append(
                {
                    "id": org_id,
                    "slug": f"ngo-{org_index + 1}-{environment_name}",
                    "name": f"NGO {org_index + 1} {environment_name}",
                    "country_code": "DO",
                    "timezone": "America/Santo_Domingo",
                    "status": "active",
                    "settings": {"tier": "staging", "environment": environment_name},
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
            )

            org_roles = []
            org_users = []
            org_methodologies = []
            org_units = []
            org_indicators = []
            org_sensors = []
            org_datasets = []

            for role_index, role_name in enumerate(("admin", "scientist")):
                role = {
                    "id": make_uuid(f"role:{environment_name}:{org_index}:{role_index}"),
                    "organization_id": org_id,
                    "name": role_name,
                    "description": f"{role_name} role",
                    "created_at": timestamp,
                }
                roles.append(role)
                org_roles.append(role)

            for user_index in range(4):
                user_id = make_uuid(f"user:{environment_name}:{org_index}:{user_index}")
                user = {
                    "id": user_id,
                    "organization_id": org_id,
                    "email": f"user{user_index + 1}.org{org_index + 1}@example.org",
                    "full_name": f"User {user_index + 1} Org {org_index + 1}",
                    "password_hash": "not-a-real-hash",
                    "is_active": True,
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
                users.append(user)
                org_users.append(user)
                user_roles.append(
                    {
                        "organization_id": org_id,
                        "user_id": user_id,
                        "role_id": org_roles[user_index % len(org_roles)]["id"],
                    }
                )
                refresh_tokens.append(
                    {
                        "id": make_uuid(f"refresh:{environment_name}:{org_index}:{user_index}"),
                        "organization_id": org_id,
                        "user_id": user_id,
                        "token_jti": f"jti-{environment_name}-{org_index}-{user_index}",
                        "expires_at": timestamp + timedelta(days=7),
                        "revoked_at": None,
                        "created_at": timestamp,
                    }
                )

            for methodology_index in range(2):
                methodology = {
                    "id": make_uuid(f"methodology:{environment_name}:{org_index}:{methodology_index}"),
                    "organization_id": org_id,
                    "code": f"meth-{org_index + 1}-{methodology_index + 1}",
                    "name": f"Methodology {org_index + 1}-{methodology_index + 1}",
                    "version": "1.0",
                    "description": "Seeded methodology",
                    "attributes": {"source": "validation"},
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
                methodologies.append(methodology)
                org_methodologies.append(methodology)

            for unit_index in range(2):
                unit = {
                    "id": make_uuid(f"unit:{environment_name}:{org_index}:{unit_index}"),
                    "organization_id": org_id,
                    "code": f"unit-{org_index + 1}-{unit_index + 1}",
                    "name": f"Unit {org_index + 1}-{unit_index + 1}",
                    "symbol": "C" if unit_index == 0 else "ppt",
                    "dimension": "temperature" if unit_index == 0 else "salinity",
                    "attributes": {"source": "validation"},
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
                units.append(unit)
                org_units.append(unit)

            for indicator_index in range(3):
                indicator = {
                    "id": make_uuid(f"indicator:{environment_name}:{org_index}:{indicator_index}"),
                    "organization_id": org_id,
                    "methodology_id": org_methodologies[indicator_index % len(org_methodologies)]["id"],
                    "default_unit_id": org_units[indicator_index % len(org_units)]["id"],
                    "code": f"indicator-{org_index + 1}-{indicator_index + 1}",
                    "name": f"Indicator {org_index + 1}-{indicator_index + 1}",
                    "domain": "marine",
                    "value_type": "numeric",
                    "description": "Seeded indicator",
                    "validation_rules": {"min": 0, "max": 100},
                    "attributes": {"source": "validation"},
                    "is_active": True,
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
                indicators.append(indicator)
                org_indicators.append(indicator)

            site = {
                "id": make_uuid(f"site:{environment_name}:{org_index}"),
                "organization_id": org_id,
                "code": f"site-{org_index + 1}",
                "name": f"Site {org_index + 1}",
                "region": "Caribbean",
                "latitude": 18.4 + org_index,
                "longitude": -69.9 - org_index,
                "attributes": {"habitat": "reef"},
                "created_at": timestamp,
            }
            sites.append(site)

            for station_index in range(2):
                station = {
                    "id": make_uuid(f"station:{environment_name}:{org_index}:{station_index}"),
                    "organization_id": org_id,
                    "site_id": site["id"],
                    "name": f"Station {org_index + 1}-{station_index + 1}",
                    "station_type": "buoy",
                    "latitude": 18.4 + org_index + (station_index * 0.01),
                    "longitude": -69.9 - org_index - (station_index * 0.01),
                    "deployed_at": timestamp - timedelta(days=90),
                    "status": "active",
                }
                stations.append(station)
                for sensor_index in range(2):
                    sensor = {
                        "id": make_uuid(f"sensor:{environment_name}:{org_index}:{station_index}:{sensor_index}"),
                        "organization_id": org_id,
                        "station_id": station["id"],
                        "sensor_type": "water_quality",
                        "serial_number": f"SN-{org_index + 1}-{station_index + 1}-{sensor_index + 1}-{environment_name}",
                        "status": "active",
                        "installed_at": timestamp - timedelta(days=90),
                        "calibration_due_at": timestamp + timedelta(days=30),
                        "configuration": {"channel": sensor_index + 1},
                    }
                    sensors.append(sensor)
                    org_sensors.append(sensor)

            for dataset_index in range(2):
                dataset = {
                    "id": make_uuid(f"dataset:{environment_name}:{org_index}:{dataset_index}"),
                    "organization_id": org_id,
                    "methodology_id": org_methodologies[dataset_index % len(org_methodologies)]["id"],
                    "created_by_user_id": org_users[dataset_index % len(org_users)]["id"],
                    "code": f"dataset-{org_index + 1}-{dataset_index + 1}",
                    "name": f"Dataset {org_index + 1}-{dataset_index + 1}",
                    "description": "Seeded dataset",
                    "source_type": "manual",
                    "status": "published",
                    "collection_start_at": timestamp - timedelta(days=30),
                    "collection_end_at": timestamp - timedelta(days=1),
                    "attributes": {"campaign": f"campaign-{dataset_index + 1}"},
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
                datasets.append(dataset)
                org_datasets.append(dataset)

            for job_index in range(4):
                jobs.append(
                    {
                        "id": make_uuid(f"job:{environment_name}:{org_index}:{job_index}"),
                        "organization_id": org_id,
                        "dataset_id": org_datasets[job_index % len(org_datasets)]["id"] if job_index % 2 == 0 else None,
                        "source_type": "manual",
                        "status": "completed",
                        "started_at": timestamp - timedelta(hours=job_index + 1),
                        "completed_at": timestamp - timedelta(hours=job_index),
                        "records_received": 500,
                        "records_persisted": 500,
                        "error_message": None,
                        "requested_by_user_id": org_users[job_index % len(org_users)]["id"],
                    }
                )

            for org_observation_index in range(900):
                sensor = org_sensors[org_observation_index % len(org_sensors)]
                indicator = org_indicators[org_observation_index % len(org_indicators)]
                dataset_id = org_datasets[org_observation_index % len(org_datasets)]["id"]
                if org_observation_index % 5 == 0:
                    dataset_id = None

                observations.append(
                    {
                        "id": observation_id,
                        "organization_id": org_id,
                        "dataset_id": dataset_id,
                        "sensor_id": sensor["id"],
                        "indicator_id": indicator["id"],
                        "methodology_id": indicator["methodology_id"],
                        "unit_id": indicator["default_unit_id"],
                        "observed_at": timestamp - timedelta(minutes=org_observation_index),
                        "value_type": "numeric",
                        "numeric_value": round(10 + randomizer.random() * 25, 6),
                        "text_value": None,
                        "boolean_value": None,
                        "json_value": None,
                        "quality_flag": "verified" if org_observation_index % 3 == 0 else "raw",
                        "ingest_source": "seed",
                        "payload": {"source": "validation", "org_index": org_index},
                    }
                )
                observation_id += 1

            aggregations.append(
                {
                    "id": aggregation_id,
                    "organization_id": org_id,
                    "site_id": site["id"],
                    "station_id": stations[-1]["id"],
                    "sensor_id": org_sensors[0]["id"],
                    "indicator_id": org_indicators[0]["id"],
                    "unit_id": org_indicators[0]["default_unit_id"],
                    "aggregation_type": "avg",
                    "window_start": timestamp - timedelta(days=1),
                    "window_end": timestamp,
                    "value": round(10 + randomizer.random() * 25, 4),
                    "generated_at": timestamp,
                }
            )
            aggregation_id += 1

            rule = {
                "id": make_uuid(f"alert-rule:{environment_name}:{org_index}"),
                "organization_id": org_id,
                "name": f"Rule {org_index + 1}",
                "indicator_id": org_indicators[0]["id"],
                "unit_id": org_indicators[0]["default_unit_id"],
                "operator": ">",
                "threshold": 20.0,
                "site_id": site["id"],
                "station_id": stations[-1]["id"],
                "sensor_id": org_sensors[0]["id"],
                "is_enabled": True,
                "created_by_user_id": org_users[0]["id"],
                "created_at": timestamp,
            }
            alert_rules.append(rule)
            alert_events.append(
                {
                    "id": make_uuid(f"alert-event:{environment_name}:{org_index}"),
                    "organization_id": org_id,
                    "rule_id": rule["id"],
                    "indicator_id": org_indicators[0]["id"],
                    "sensor_id": org_sensors[0]["id"],
                    "triggered_at": timestamp,
                    "observed_value": 25.0,
                    "severity": "high",
                    "status": "open",
                    "context": {"source": "validation"},
                }
            )

        if failure:
            datasets[0]["methodology_id"] = methodologies[3]["id"]
            datasets[1]["created_by_user_id"] = users[9]["id"]
            observations[2]["dataset_id"] = datasets[3]["id"]
            jobs[0]["dataset_id"] = datasets[4]["id"]

        statements = ["BEGIN;"]
        for table, rows in (
            ("organizations", organizations),
            ("roles", roles),
            ("users", users),
            ("user_roles", user_roles),
            ("refresh_tokens", refresh_tokens),
            ("methodologies", methodologies),
            ("units", units),
            ("indicators", indicators),
            ("marine_sites", sites),
            ("monitoring_stations", stations),
            ("sensors", sensors),
            ("datasets", datasets),
            ("ingestion_jobs", jobs),
            ("observations", observations),
            ("indicator_aggregations", aggregations),
            ("alert_rules", alert_rules),
            ("alert_events", alert_events),
        ):
            statements.extend(self.insert_statement(table, rows, batch_size=1000 if table == "observations" else 250))
        statements.append("COMMIT;")

        path.write_text("\n".join(statements) + "\n", encoding="utf-8")
        self.logger.info("Wrote seed SQL for %s to %s.", environment_name, path)
        return path

    def insert_statement(self, table: str, rows: list[dict[str, object]], batch_size: int = 250) -> list[str]:
        if not rows:
            return []
        columns = list(rows[0].keys())
        statements: list[str] = []
        for start in range(0, len(rows), batch_size):
            chunk = rows[start : start + batch_size]
            values = [
                "(" + ", ".join(sql_literal(row[column]) for column in columns) + ")"
                for row in chunk
            ]
            statements.append(
                f"INSERT INTO {table} ({', '.join(columns)}) VALUES\n    " + ",\n    ".join(values) + ";"
            )
        return statements

    def seed_environment(self, database: str, environment_name: str, failure: bool) -> None:
        backend = self.require_backend()
        seed_path = self.write_seed_sql(environment_name, failure)
        self.logger.info("Seeding %s database %s.", environment_name, database)
        backend.psql(database, sql_file=seed_path)

    def run_environment(self, name: str, database: str, failure_expected: bool) -> EnvironmentResult:
        backend = self.require_backend()
        self.logger.info("Running validation environment %s on database %s.", name, database)

        result = EnvironmentResult(name=name, database=database)
        result.prechecks = self.run_checks(database, PRECHECK_QUERIES, "pre")
        result.row_counts_before = self.snapshot_row_counts(database)

        migration_log = ARTIFACTS_DIR / f"{name}_migration.log"
        lock_log = ARTIFACTS_DIR / f"{name}_locks.csv"
        result.migration_log = migration_log
        result.lock_samples_path = lock_log

        appname = f"migration_0002_{name}"
        sampler = LockSampler(backend, database, appname, lock_log, self.logger)
        start = time.perf_counter()
        sampler.start()
        try:
            migration = backend.psql(database, sql_file=TARGET_MIGRATION_FILE, check=False, appname=appname)
        finally:
            sampler.stop()
            sampler.join(timeout=10)

        result.migration_duration_seconds = round(time.perf_counter() - start, 3)
        result.migration_returncode = migration.returncode
        migration_log.write_text(migration.stdout, encoding="utf-8")
        self.logger.info("Migration %s finished with code %s in %.3fs.", name, migration.returncode, result.migration_duration_seconds)

        if sampler.errors:
            result.issues.extend(sampler.errors)

        if failure_expected:
            self.evaluate_failure_environment(result, migration)
            return result

        if migration.returncode != 0:
            result.issues.append("Migration failed in the CLEAN environment.")
            result.row_counts_after = self.snapshot_row_counts(database)
            return result

        result.row_counts_after = self.snapshot_row_counts(database)
        result.postchecks = self.run_checks(database, POSTCHECK_QUERIES, "post")
        self.validate_clean_environment(result)
        result.success = not result.issues
        return result

    def evaluate_failure_environment(self, result: EnvironmentResult, migration: CommandResult) -> None:
        if migration.returncode == 0:
            result.issues.append("Migration unexpectedly succeeded in the FAILURE environment.")
        else:
            if "Cannot enforce tenant-safe" not in migration.stdout:
                result.issues.append("Migration failed, but the error did not include the expected tenant-isolation failure message.")
            result.row_counts_after = self.snapshot_row_counts(result.database)
            result.rollback_verified = result.row_counts_after == result.row_counts_before
            if not result.rollback_verified:
                result.issues.append("Row counts changed after a failed migration; rollback was not clean.")
            backend = self.require_backend()
            constraints = backend.query_csv(
                result.database,
                """
                SELECT conname
                FROM pg_constraint
                WHERE conname IN (
                    'fk_datasets_methodology_tenant',
                    'fk_datasets_created_by_user_tenant',
                    'fk_observations_dataset_tenant',
                    'fk_ingestion_jobs_dataset_tenant'
                )
                ORDER BY conname
                """,
            )
            if constraints:
                result.issues.append("Composite constraints exist after FAILURE migration; expected transaction rollback.")
        result.success = not result.issues

    def validate_clean_environment(self, result: EnvironmentResult) -> None:
        missing_dataset_rows = result.postchecks.get("observations_missing_dataset", [])
        if missing_dataset_rows and int(missing_dataset_rows[0]["missing_dataset_count"]) != 0:
            result.issues.append("Observations still have NULL dataset_id after CLEAN migration.")

        for check_name in (
            "dataset_methodology_cross_tenant",
            "dataset_creator_cross_tenant",
            "observation_dataset_cross_tenant",
            "ingestion_job_dataset_cross_tenant",
        ):
            if result.postchecks.get(check_name):
                result.issues.append(f"Cross-tenant rows remained after CLEAN migration for check {check_name}.")

        validated_constraints = {row["conname"]: row["convalidated"] for row in result.postchecks.get("validated_constraints", [])}
        expected_constraints = {
            "uq_users_org_id",
            "uq_methodologies_org_id",
            "uq_datasets_org_id",
            "fk_datasets_methodology_tenant",
            "fk_datasets_created_by_user_tenant",
            "fk_observations_dataset_tenant",
            "fk_ingestion_jobs_dataset_tenant",
        }
        missing_constraints = expected_constraints.difference(validated_constraints)
        if missing_constraints:
            result.issues.append("Missing validated constraints after CLEAN migration: " + ", ".join(sorted(missing_constraints)))

        invalid_constraints = [
            name for name, value in validated_constraints.items() if value not in {"t", "true", "True"}
        ]
        if invalid_constraints:
            result.issues.append("Some composite constraints were not validated in CLEAN: " + ", ".join(sorted(invalid_constraints)))

        expected_dataset_count = result.row_counts_before["datasets"] + 4
        if result.row_counts_after.get("datasets") != expected_dataset_count:
            result.issues.append(
                f"Unexpected dataset count after CLEAN migration. Expected {expected_dataset_count}, found {result.row_counts_after.get('datasets')}."
            )

        for table in ("organizations", "roles", "users", "methodologies", "ingestion_jobs", "observations"):
            if result.row_counts_before.get(table) != result.row_counts_after.get(table):
                result.issues.append(
                    f"Row count changed unexpectedly for {table}: {result.row_counts_before.get(table)} -> {result.row_counts_after.get(table)}."
                )

    def snapshot_schema(self, database: str) -> dict[str, list[dict[str, str]]]:
        backend = self.require_backend()
        self.logger.info("Capturing schema snapshot for %s.", database)
        return {name: backend.query_csv(database, query) for name, query in SCHEMA_QUERIES.items()}

    def compare_schema(self, clean_db: str, reference_db: str) -> SchemaDiff:
        clean = self.snapshot_schema(clean_db)
        reference = self.snapshot_schema(reference_db)

        mismatches: list[str] = []
        detail: dict[str, Any] = {}

        clean_tables = {row["table_name"]: row["table_type"] for row in clean["tables"]}
        ref_tables = {row["table_name"]: row["table_type"] for row in reference["tables"]}
        missing_tables = sorted(set(ref_tables) - set(clean_tables))
        unexpected_tables = sorted(set(clean_tables) - set(ref_tables))
        if missing_tables:
            mismatches.append("P1 missing tables in CLEAN: " + ", ".join(missing_tables))
        if unexpected_tables:
            mismatches.append("P1 unexpected tables in CLEAN: " + ", ".join(unexpected_tables))
        detail["missing_tables"] = missing_tables
        detail["unexpected_tables"] = unexpected_tables

        clean_columns = {
            (row["table_name"], row["column_name"]): (
                row["data_type"],
                row["udt_name"],
                row["is_nullable"],
                row["column_default"],
                row["character_maximum_length"],
                row["numeric_precision"],
                row["numeric_scale"],
                row["datetime_precision"],
            )
            for row in clean["columns"]
        }
        ref_columns = {
            (row["table_name"], row["column_name"]): (
                row["data_type"],
                row["udt_name"],
                row["is_nullable"],
                row["column_default"],
                row["character_maximum_length"],
                row["numeric_precision"],
                row["numeric_scale"],
                row["datetime_precision"],
            )
            for row in reference["columns"]
        }
        column_mismatches = []
        for key in sorted(set(clean_columns) | set(ref_columns)):
            clean_value = clean_columns.get(key)
            ref_value = ref_columns.get(key)
            if clean_value != ref_value:
                column_mismatches.append({"column": key, "clean": clean_value, "reference": ref_value})
        if column_mismatches:
            mismatches.append(f"P1 column definition mismatches found: {len(column_mismatches)}")
        detail["column_mismatches"] = column_mismatches

        clean_constraints = {
            (row["table_name"], row["conname"]): (
                row["contype"],
                row["convalidated"],
                normalize_whitespace(row["definition"]),
            )
            for row in clean["constraints"]
        }
        ref_constraints = {
            (row["table_name"], row["conname"]): (
                row["contype"],
                row["convalidated"],
                normalize_whitespace(row["definition"]),
            )
            for row in reference["constraints"]
        }
        constraint_mismatches = []
        for key in sorted(set(clean_constraints) | set(ref_constraints)):
            if clean_constraints.get(key) != ref_constraints.get(key):
                constraint_mismatches.append(
                    {
                        "constraint": key,
                        "clean": clean_constraints.get(key),
                        "reference": ref_constraints.get(key),
                    }
                )
        if constraint_mismatches:
            mismatches.append(f"P1 constraint mismatches found: {len(constraint_mismatches)}")
        detail["constraint_mismatches"] = constraint_mismatches

        clean_indexes = {
            (row["table_name"], row["indexname"]): normalize_whitespace(row["indexdef"])
            for row in clean["indexes"]
        }
        ref_indexes = {
            (row["table_name"], row["indexname"]): normalize_whitespace(row["indexdef"])
            for row in reference["indexes"]
        }
        index_mismatches = []
        for key in sorted(set(clean_indexes) | set(ref_indexes)):
            if clean_indexes.get(key) != ref_indexes.get(key):
                index_mismatches.append({"index": key, "clean": clean_indexes.get(key), "reference": ref_indexes.get(key)})
        if index_mismatches:
            mismatches.append(f"P1 index mismatches found: {len(index_mismatches)}")
        detail["index_mismatches"] = index_mismatches

        clean_views = {
            row["view_name"]: normalize_whitespace(row["view_definition"])
            for row in clean["views"]
        }
        ref_views = {
            row["view_name"]: normalize_whitespace(row["view_definition"])
            for row in reference["views"]
        }
        view_mismatches = []
        for key in sorted(set(clean_views) | set(ref_views)):
            if clean_views.get(key) != ref_views.get(key):
                view_mismatches.append({"view": key, "clean": clean_views.get(key), "reference": ref_views.get(key)})
        if view_mismatches:
            mismatches.append(f"P1 view mismatches found: {len(view_mismatches)}")
        detail["view_mismatches"] = view_mismatches

        status = "MATCH" if not mismatches else "MISMATCH"
        self.logger.info("Schema equivalence status: %s", status)
        return SchemaDiff(status=status, mismatches=mismatches, detail=detail)

    def analyze_locks(self, lock_file: Path | None) -> dict[str, Any]:
        if lock_file is None or not lock_file.exists():
            return {"samples": 0}
        with lock_file.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        if not rows:
            return {"samples": 0}
        waiting = [row for row in rows if row["granted"] not in {"t", "true", "True"}]
        relation_counts: dict[str, int] = {}
        for row in rows:
            relation = row["relation_name"] or "<transaction>"
            relation_counts[relation] = relation_counts.get(relation, 0) + 1
        return {
            "samples": len(rows),
            "waiting_samples": len(waiting),
            "top_relations": sorted(relation_counts.items(), key=lambda item: item[1], reverse=True)[:5],
        }

    def render_report(self, clean: EnvironmentResult, failure: EnvironmentResult, schema_diff: SchemaDiff) -> str:
        backend_name = self.backend.name if self.backend is not None else "unavailable"
        backend_description = self.backend.describe() if self.backend is not None else "no backend selected"
        clean_status = "success" if clean.success else "failure"
        failure_status = "correct_failure" if failure.success else "failure_validation_issue"
        data_integrity_ok = clean.success and failure.success and not schema_diff.mismatches
        verdict = "SAFE" if data_integrity_ok and schema_diff.status == "MATCH" else "NOT SAFE"

        clean_lock = self.analyze_locks(clean.lock_samples_path)
        failure_lock = self.analyze_locks(failure.lock_samples_path)

        lines = [
            "# Migration 0002 Validation Report",
            "",
            f"Generated at: {now_utc().isoformat()}",
            f"Execution backend: `{backend_name}`",
            f"Backend description: `{backend_description}`",
            "",
            "## CLEAN Result",
            "",
            f"- status: `{clean_status}`",
            f"- migration return code: `{clean.migration_returncode}`",
            f"- duration seconds: `{clean.migration_duration_seconds}`",
            f"- migration log: `{clean.migration_log}`",
            "",
            "## FAILURE Result",
            "",
            f"- status: `{failure_status}`",
            f"- migration return code: `{failure.migration_returncode}`",
            f"- rollback verified: `{failure.rollback_verified}`",
            f"- migration log: `{failure.migration_log}`",
            "",
            "## Schema Equivalence",
            "",
            f"- status: `{schema_diff.status}`",
        ]
        if schema_diff.mismatches:
            lines.append("- mismatches:")
            for mismatch in schema_diff.mismatches:
                lines.append(f"  - {mismatch}")
        if schema_diff.status == "MISMATCH":
            lines.extend(["", "### Schema Diff Detail"])
            for key in ("missing_tables", "unexpected_tables", "column_mismatches", "constraint_mismatches", "index_mismatches", "view_mismatches"):
                value = schema_diff.detail.get(key, [])
                lines.append(f"- `{key}`: `{len(value) if isinstance(value, list) else 0}`")
                if isinstance(value, list):
                    for item in value[:10]:
                        lines.append(f"  - `{json.dumps(item, sort_keys=True, default=str)}`")

        lines.extend(
            [
                "",
                "## Data Integrity",
                "",
                f"- status: `{'OK' if data_integrity_ok else 'ISSUES'}`",
                f"- CLEAN observations_missing_dataset: `{self.safe_count(clean.postchecks, 'observations_missing_dataset', 'missing_dataset_count')}`",
                f"- CLEAN dataset_methodology_cross_tenant rows: `{len(clean.postchecks.get('dataset_methodology_cross_tenant', []))}`",
                f"- CLEAN dataset_creator_cross_tenant rows: `{len(clean.postchecks.get('dataset_creator_cross_tenant', []))}`",
                f"- CLEAN observation_dataset_cross_tenant rows: `{len(clean.postchecks.get('observation_dataset_cross_tenant', []))}`",
                f"- CLEAN ingestion_job_dataset_cross_tenant rows: `{len(clean.postchecks.get('ingestion_job_dataset_cross_tenant', []))}`",
                f"- FAILURE precheck violation rows: `{self.failure_violation_count(failure)}`",
                "",
                "## Row Counts",
                "",
                "| Table | CLEAN Before | CLEAN After | FAILURE Before | FAILURE After |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for table in ROW_COUNT_QUERIES:
            lines.append(
                f"| {table} | {clean.row_counts_before.get(table, 0)} | {clean.row_counts_after.get(table, 0)} | "
                f"{failure.row_counts_before.get(table, 0)} | {failure.row_counts_after.get(table, 0)} |"
            )

        lines.extend(
            [
                "",
                "## Performance Concerns",
                "",
                f"- CLEAN lock samples: `{clean_lock.get('samples', 0)}`",
                f"- CLEAN waiting lock samples: `{clean_lock.get('waiting_samples', 0)}`",
                f"- FAILURE lock samples: `{failure_lock.get('samples', 0)}`",
                f"- FAILURE waiting lock samples: `{failure_lock.get('waiting_samples', 0)}`",
                "- `UPDATE observations SET dataset_id = ... WHERE dataset_id IS NULL` is still the hottest write step and will be expensive on large hypertables.",
                "- `ALTER TABLE observations ALTER COLUMN dataset_id SET NOT NULL` forces a full scan and may hold a stronger lock than routine DML.",
                "- `VALIDATE CONSTRAINT` on large tables will scan existing rows; expect longer runtime on production-sized tenants.",
                "- `CREATE INDEX IF NOT EXISTS ix_observations_org_dataset_time` is not concurrent inside the migration transaction.",
                "",
                "## Final Verdict",
                "",
                f"**{verdict}**",
            ]
        )

        combined_issues = clean.issues + failure.issues + schema_diff.mismatches
        if combined_issues:
            lines.extend(["", "## Issues"])
            for issue in combined_issues:
                lines.append(f"- {issue}")

        return "\n".join(lines) + "\n"

    def safe_count(self, checks: dict[str, list[dict[str, str]]], check_name: str, field_name: str) -> str:
        rows = checks.get(check_name, [])
        if not rows:
            return "n/a"
        return rows[0].get(field_name, "n/a")

    def failure_violation_count(self, failure: EnvironmentResult) -> int:
        return sum(
            len(failure.prechecks.get(name, []))
            for name in (
                "dataset_methodology_cross_tenant",
                "dataset_creator_cross_tenant",
                "observation_dataset_cross_tenant",
                "ingestion_job_dataset_cross_tenant",
            )
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate migration 20260425_0002 in CLEAN and FAILURE environments.")
    parser.add_argument("--keep-environment", action="store_true", help="Leave managed infrastructure running after validation.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    runner = MigrationValidationRunner(keep_environment=args.keep_environment)
    report_path = ARTIFACTS_DIR / "migration_0002_validation_report.md"

    clean_result = EnvironmentResult(name="clean", database=DB_CLEAN)
    failure_result = EnvironmentResult(name="failure", database=DB_FAILURE)
    schema_diff = SchemaDiff(status="MISMATCH", mismatches=["P1 validation did not complete; schema comparison unavailable."])

    try:
        runner.select_backend()
        backend = runner.require_backend()

        for database in (DB_CLEAN, DB_FAILURE, DB_REFERENCE):
            backend.recreate_database(database)

        runner.logger.info("Applying Alembic reference schema.")
        backend.apply_reference_schema(DB_REFERENCE)

        runner.logger.info("Applying legacy baseline schema to CLEAN and FAILURE databases.")
        backend.psql(DB_CLEAN, sql_file=LEGACY_SCHEMA_FILE)
        backend.psql(DB_FAILURE, sql_file=LEGACY_SCHEMA_FILE)

        runner.seed_environment(DB_CLEAN, "clean", failure=False)
        runner.seed_environment(DB_FAILURE, "failure", failure=True)

        clean_result = runner.run_environment("clean", DB_CLEAN, failure_expected=False)
        failure_result = runner.run_environment("failure", DB_FAILURE, failure_expected=True)

        if clean_result.migration_returncode == 0:
            schema_diff = runner.compare_schema(DB_CLEAN, DB_REFERENCE)
        else:
            schema_diff = SchemaDiff(status="MISMATCH", mismatches=["P1 CLEAN migration failed; schema equivalence could not be trusted."])
    except Exception as exc:
        runner.logger.exception("Migration validation failed.")
        clean_result.issues.append(f"P1 harness failure: {exc}")
        schema_diff = SchemaDiff(status="MISMATCH", mismatches=[f"P1 harness failure: {exc}"])
    finally:
        report = runner.render_report(clean_result, failure_result, schema_diff)
        report_path.write_text(report, encoding="utf-8")
        print(report)
        runner.stop()

    verdict_safe = (
        clean_result.success
        and failure_result.success
        and schema_diff.status == "MATCH"
        and not schema_diff.mismatches
    )
    return 0 if verdict_safe else 1


if __name__ == "__main__":
    sys.exit(main())
