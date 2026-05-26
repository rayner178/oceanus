BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Parent tables need tenant-aware uniqueness before composite foreign keys can be enforced.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'users'::regclass
          AND conname = 'uq_users_org_id'
    ) THEN
        ALTER TABLE users
            ADD CONSTRAINT uq_users_org_id UNIQUE (organization_id, id);
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'methodologies'::regclass
          AND conname = 'uq_methodologies_org_id'
    ) THEN
        ALTER TABLE methodologies
            ADD CONSTRAINT uq_methodologies_org_id UNIQUE (organization_id, id);
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    methodology_id UUID NULL,
    created_by_user_id UUID NULL,
    code VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT NULL,
    source_type VARCHAR(100) NOT NULL DEFAULT 'manual',
    status VARCHAR(50) NOT NULL DEFAULT 'draft',
    collection_start_at TIMESTAMPTZ NULL,
    collection_end_at TIMESTAMPTZ NULL,
    attributes JSONB NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Normalize the table shape in case datasets already exists from an earlier partial rollout.
ALTER TABLE datasets
    ADD COLUMN IF NOT EXISTS organization_id UUID,
    ADD COLUMN IF NOT EXISTS methodology_id UUID NULL,
    ADD COLUMN IF NOT EXISTS created_by_user_id UUID NULL,
    ADD COLUMN IF NOT EXISTS code VARCHAR(100),
    ADD COLUMN IF NOT EXISTS name VARCHAR(255),
    ADD COLUMN IF NOT EXISTS description TEXT NULL,
    ADD COLUMN IF NOT EXISTS source_type VARCHAR(100) NULL,
    ADD COLUMN IF NOT EXISTS status VARCHAR(50) NULL,
    ADD COLUMN IF NOT EXISTS collection_start_at TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS collection_end_at TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS attributes JSONB NULL,
    ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NULL;

ALTER TABLE datasets
    ALTER COLUMN source_type SET DEFAULT 'manual',
    ALTER COLUMN status SET DEFAULT 'draft',
    ALTER COLUMN created_at SET DEFAULT NOW(),
    ALTER COLUMN updated_at SET DEFAULT NOW();

UPDATE datasets
SET source_type = COALESCE(source_type, 'manual'),
    status = COALESCE(status, 'draft'),
    created_at = COALESCE(created_at, NOW()),
    updated_at = COALESCE(updated_at, created_at, NOW())
WHERE source_type IS NULL
   OR status IS NULL
   OR created_at IS NULL
   OR updated_at IS NULL;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM datasets
        WHERE organization_id IS NULL
           OR code IS NULL
           OR name IS NULL
    ) THEN
        RAISE EXCEPTION 'Datasets contains rows missing required tenant or identity columns. Fix NULL organization_id/code/name values before running migration 0002.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM (
            SELECT organization_id, code
            FROM datasets
            GROUP BY organization_id, code
            HAVING COUNT(*) > 1
        ) duplicates
    ) THEN
        RAISE EXCEPTION 'Datasets contains duplicate (organization_id, code) values. Resolve duplicates before running migration 0002.';
    END IF;
END $$;

ALTER TABLE datasets
    ALTER COLUMN organization_id SET NOT NULL,
    ALTER COLUMN code SET NOT NULL,
    ALTER COLUMN name SET NOT NULL,
    ALTER COLUMN source_type SET NOT NULL,
    ALTER COLUMN status SET NOT NULL,
    ALTER COLUMN created_at SET NOT NULL,
    ALTER COLUMN updated_at SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'datasets'::regclass
          AND conname = 'uq_datasets_org_id'
    ) THEN
        ALTER TABLE datasets
            ADD CONSTRAINT uq_datasets_org_id UNIQUE (organization_id, id);
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'datasets'::regclass
          AND conname = 'uq_datasets_org_code'
    ) THEN
        ALTER TABLE datasets
            ADD CONSTRAINT uq_datasets_org_code UNIQUE (organization_id, code);
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS ix_datasets_org_status
    ON datasets (organization_id, status);

-- Compatibility backfill for older observations that predate datasets.
ALTER TABLE observations
    ADD COLUMN IF NOT EXISTS dataset_id UUID NULL;

INSERT INTO datasets (
    organization_id,
    code,
    name,
    description,
    source_type,
    status
)
SELECT
    organizations.id,
    'legacy-default',
    'Legacy Default Dataset',
    'Backfilled dataset for pre-dataset observations.',
    'migration',
    'published'
FROM organizations
WHERE NOT EXISTS (
    SELECT 1
    FROM datasets
    WHERE datasets.organization_id = organizations.id
      AND datasets.code = 'legacy-default'
);

UPDATE observations
SET dataset_id = datasets.id
FROM datasets
WHERE observations.dataset_id IS NULL
  AND datasets.organization_id = observations.organization_id
  AND datasets.code = 'legacy-default';

-- Refuse to proceed if existing references already cross tenant boundaries.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM datasets d
        JOIN methodologies m ON m.id = d.methodology_id
        WHERE d.methodology_id IS NOT NULL
          AND d.organization_id <> m.organization_id
    ) THEN
        RAISE EXCEPTION 'Cannot enforce tenant-safe dataset methodology references: at least one dataset points to a methodology in another organization.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM datasets d
        JOIN users u ON u.id = d.created_by_user_id
        WHERE d.created_by_user_id IS NOT NULL
          AND d.organization_id <> u.organization_id
    ) THEN
        RAISE EXCEPTION 'Cannot enforce tenant-safe dataset creator references: at least one dataset points to a user in another organization.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM observations o
        JOIN datasets d ON d.id = o.dataset_id
        WHERE o.dataset_id IS NOT NULL
          AND o.organization_id <> d.organization_id
    ) THEN
        RAISE EXCEPTION 'Cannot enforce tenant-safe observation dataset references: at least one observation points to a dataset in another organization.';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM ingestion_jobs j
        JOIN datasets d ON d.id = j.dataset_id
        WHERE j.dataset_id IS NOT NULL
          AND j.organization_id <> d.organization_id
    ) THEN
        RAISE EXCEPTION 'Cannot enforce tenant-safe ingestion job dataset references: at least one ingestion job points to a dataset in another organization.';
    END IF;
END $$;

ALTER TABLE observations
    ALTER COLUMN dataset_id SET NOT NULL;

-- Add composite tenant-safe constraints first, validate them, then remove legacy single-column constraints.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'datasets'::regclass
          AND conname = 'fk_datasets_methodology_tenant'
    ) THEN
        ALTER TABLE datasets
            ADD CONSTRAINT fk_datasets_methodology_tenant
            FOREIGN KEY (organization_id, methodology_id)
            REFERENCES methodologies (organization_id, id)
            ON DELETE SET NULL
            NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'datasets'::regclass
          AND conname = 'fk_datasets_created_by_user_tenant'
    ) THEN
        ALTER TABLE datasets
            ADD CONSTRAINT fk_datasets_created_by_user_tenant
            FOREIGN KEY (organization_id, created_by_user_id)
            REFERENCES users (organization_id, id)
            ON DELETE SET NULL
            NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'observations'::regclass
          AND conname = 'fk_observations_dataset_tenant'
    ) THEN
        ALTER TABLE observations
            ADD CONSTRAINT fk_observations_dataset_tenant
            FOREIGN KEY (organization_id, dataset_id)
            REFERENCES datasets (organization_id, id)
            ON DELETE RESTRICT
            NOT VALID;
    END IF;
END $$;

ALTER TABLE datasets
    VALIDATE CONSTRAINT fk_datasets_methodology_tenant;

ALTER TABLE datasets
    VALIDATE CONSTRAINT fk_datasets_created_by_user_tenant;

ALTER TABLE observations
    VALIDATE CONSTRAINT fk_observations_dataset_tenant;

DO $$
DECLARE
    column_attnum SMALLINT;
    constraint_record RECORD;
BEGIN
    SELECT attnum
    INTO column_attnum
    FROM pg_attribute
    WHERE attrelid = 'datasets'::regclass
      AND attname = 'methodology_id'
      AND NOT attisdropped;

    FOR constraint_record IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'datasets'::regclass
          AND contype = 'f'
          AND conkey = ARRAY[column_attnum]
          AND conname <> 'fk_datasets_methodology_tenant'
    LOOP
        EXECUTE format('ALTER TABLE datasets DROP CONSTRAINT %I', constraint_record.conname);
    END LOOP;

    SELECT attnum
    INTO column_attnum
    FROM pg_attribute
    WHERE attrelid = 'datasets'::regclass
      AND attname = 'created_by_user_id'
      AND NOT attisdropped;

    FOR constraint_record IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'datasets'::regclass
          AND contype = 'f'
          AND conkey = ARRAY[column_attnum]
          AND conname <> 'fk_datasets_created_by_user_tenant'
    LOOP
        EXECUTE format('ALTER TABLE datasets DROP CONSTRAINT %I', constraint_record.conname);
    END LOOP;

    SELECT attnum
    INTO column_attnum
    FROM pg_attribute
    WHERE attrelid = 'observations'::regclass
      AND attname = 'dataset_id'
      AND NOT attisdropped;

    FOR constraint_record IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'observations'::regclass
          AND contype = 'f'
          AND conkey = ARRAY[column_attnum]
          AND conname <> 'fk_observations_dataset_tenant'
    LOOP
        EXECUTE format('ALTER TABLE observations DROP CONSTRAINT %I', constraint_record.conname);
    END LOOP;

    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'ingestion_jobs'
          AND column_name = 'dataset_id'
    ) THEN
        SELECT attnum
        INTO column_attnum
        FROM pg_attribute
        WHERE attrelid = 'ingestion_jobs'::regclass
          AND attname = 'dataset_id'
          AND NOT attisdropped;

        FOR constraint_record IN
            SELECT conname
            FROM pg_constraint
            WHERE conrelid = 'ingestion_jobs'::regclass
              AND contype = 'f'
              AND conkey = ARRAY[column_attnum]
              AND conname <> 'fk_ingestion_jobs_dataset_tenant'
        LOOP
            EXECUTE format('ALTER TABLE ingestion_jobs DROP CONSTRAINT %I', constraint_record.conname);
        END LOOP;
    END IF;
END $$;

-- If an upgraded database already has dataset links on ingestion_jobs, harden them too.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'ingestion_jobs'
          AND column_name = 'dataset_id'
    ) THEN
        IF NOT EXISTS (
            SELECT 1
            FROM pg_constraint
            WHERE conrelid = 'ingestion_jobs'::regclass
              AND conname = 'fk_ingestion_jobs_dataset_tenant'
        ) THEN
            ALTER TABLE ingestion_jobs
                ADD CONSTRAINT fk_ingestion_jobs_dataset_tenant
                FOREIGN KEY (organization_id, dataset_id)
                REFERENCES datasets (organization_id, id)
                ON DELETE SET NULL
                NOT VALID;
        END IF;

        ALTER TABLE ingestion_jobs
            VALIDATE CONSTRAINT fk_ingestion_jobs_dataset_tenant;
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS ix_observations_org_dataset_time
    ON observations (organization_id, dataset_id, observed_at);

CREATE OR REPLACE VIEW data_points AS
SELECT
    observations.id,
    observations.organization_id,
    observations.dataset_id,
    observations.sensor_id,
    observations.indicator_id,
    observations.methodology_id,
    observations.unit_id,
    observations.observed_at,
    observations.value_type,
    observations.numeric_value,
    observations.text_value,
    observations.boolean_value,
    observations.json_value,
    observations.quality_flag,
    observations.ingest_source,
    observations.payload
FROM observations;

COMMENT ON TABLE datasets IS
    'Tenant-scoped logical grouping for imports, campaigns, surveys, and external data submissions.';

COMMENT ON VIEW data_points IS
    'Logical measurement layer over the existing observations hypertable, kept for backward-compatible evolution.';

COMMIT;
