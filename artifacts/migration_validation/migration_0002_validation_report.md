# Migration 0002 Validation Report

Generated at: 2026-05-04T17:50:51.746835+00:00
Execution backend: `docker`
Backend description: `Docker compose via /usr/bin/docker`

## CLEAN Result

- status: `failure`
- migration return code: `None`
- duration seconds: `None`
- migration log: `None`

## FAILURE Result

- status: `failure_validation_issue`
- migration return code: `None`
- rollback verified: `None`
- migration log: `None`

## Schema Equivalence

- status: `MISMATCH`
- mismatches:
  - P1 harness failure: Command failed (2): /usr/bin/docker compose -f /mnt/c/Users/rayne/Documents/Codex/2026-04-25/you-are-a-senior-software-architect/docker-compose.migration-validation.yml -p migration0002 exec -T db psql -X -v ON_ERROR_STOP=1 -U marine_user -d postgres -c CREATE DATABASE marine_monitoring_clean;
psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed: FATAL:  the database system is shutting down


### Schema Diff Detail
- `missing_tables`: `0`
- `unexpected_tables`: `0`
- `column_mismatches`: `0`
- `constraint_mismatches`: `0`
- `index_mismatches`: `0`
- `view_mismatches`: `0`

## Data Integrity

- status: `ISSUES`
- CLEAN observations_missing_dataset: `n/a`
- CLEAN dataset_methodology_cross_tenant rows: `0`
- CLEAN dataset_creator_cross_tenant rows: `0`
- CLEAN observation_dataset_cross_tenant rows: `0`
- CLEAN ingestion_job_dataset_cross_tenant rows: `0`
- FAILURE precheck violation rows: `0`

## Row Counts

| Table | CLEAN Before | CLEAN After | FAILURE Before | FAILURE After |
| --- | ---: | ---: | ---: | ---: |
| organizations | 0 | 0 | 0 | 0 |
| roles | 0 | 0 | 0 | 0 |
| users | 0 | 0 | 0 | 0 |
| methodologies | 0 | 0 | 0 | 0 |
| datasets | 0 | 0 | 0 | 0 |
| ingestion_jobs | 0 | 0 | 0 | 0 |
| observations | 0 | 0 | 0 | 0 |

## Performance Concerns

- CLEAN lock samples: `0`
- CLEAN waiting lock samples: `0`
- FAILURE lock samples: `0`
- FAILURE waiting lock samples: `0`
- `UPDATE observations SET dataset_id = ... WHERE dataset_id IS NULL` is still the hottest write step and will be expensive on large hypertables.
- `ALTER TABLE observations ALTER COLUMN dataset_id SET NOT NULL` forces a full scan and may hold a stronger lock than routine DML.
- `VALIDATE CONSTRAINT` on large tables will scan existing rows; expect longer runtime on production-sized tenants.
- `CREATE INDEX IF NOT EXISTS ix_observations_org_dataset_time` is not concurrent inside the migration transaction.

## Final Verdict

**NOT SAFE**

## Issues
- P1 harness failure: Command failed (2): /usr/bin/docker compose -f /mnt/c/Users/rayne/Documents/Codex/2026-04-25/you-are-a-senior-software-architect/docker-compose.migration-validation.yml -p migration0002 exec -T db psql -X -v ON_ERROR_STOP=1 -U marine_user -d postgres -c CREATE DATABASE marine_monitoring_clean;
psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed: FATAL:  the database system is shutting down

- P1 harness failure: Command failed (2): /usr/bin/docker compose -f /mnt/c/Users/rayne/Documents/Codex/2026-04-25/you-are-a-senior-software-architect/docker-compose.migration-validation.yml -p migration0002 exec -T db psql -X -v ON_ERROR_STOP=1 -U marine_user -d postgres -c CREATE DATABASE marine_monitoring_clean;
psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed: FATAL:  the database system is shutting down

