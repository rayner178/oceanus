BEGIN;

CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE organizations (
    id UUID PRIMARY KEY,
    slug VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    country_code VARCHAR(2),
    timezone VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL,
    settings JSONB,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE roles (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_roles_org_id UNIQUE (organization_id, id),
    CONSTRAINT uq_roles_org_name UNIQUE (organization_id, name)
);

CREATE TABLE users (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_users_org_id UNIQUE (organization_id, id),
    CONSTRAINT uq_users_org_email UNIQUE (organization_id, email)
);

CREATE TABLE user_roles (
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL,
    role_id UUID NOT NULL,
    CONSTRAINT fk_user_roles_user_tenant
        FOREIGN KEY (organization_id, user_id)
        REFERENCES users (organization_id, id)
        ON DELETE CASCADE,
    CONSTRAINT fk_user_roles_role_tenant
        FOREIGN KEY (organization_id, role_id)
        REFERENCES roles (organization_id, id)
        ON DELETE CASCADE,
    PRIMARY KEY (organization_id, user_id, role_id)
);

CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL,
    token_jti VARCHAR(255) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_refresh_tokens_org_id UNIQUE (organization_id, id),
    CONSTRAINT fk_refresh_tokens_user_tenant
        FOREIGN KEY (organization_id, user_id)
        REFERENCES users (organization_id, id)
        ON DELETE CASCADE
);

CREATE TABLE methodologies (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    code VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    version VARCHAR(50),
    description TEXT,
    attributes JSONB,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_methodologies_org_id UNIQUE (organization_id, id),
    CONSTRAINT uq_methodologies_org_code UNIQUE (organization_id, code)
);

CREATE TABLE units (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    code VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    symbol VARCHAR(50) NOT NULL,
    dimension VARCHAR(100) NOT NULL,
    attributes JSONB,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_units_org_id UNIQUE (organization_id, id),
    CONSTRAINT uq_units_org_code UNIQUE (organization_id, code)
);

CREATE TABLE indicators (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    methodology_id UUID,
    default_unit_id UUID,
    code VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    domain VARCHAR(100) NOT NULL,
    value_type VARCHAR(30) NOT NULL,
    description TEXT,
    validation_rules JSONB,
    attributes JSONB,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_indicators_org_id UNIQUE (organization_id, id),
    CONSTRAINT uq_indicators_org_code UNIQUE (organization_id, code),
    CONSTRAINT fk_indicators_methodology_tenant
        FOREIGN KEY (organization_id, methodology_id)
        REFERENCES methodologies (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_indicators_default_unit_tenant
        FOREIGN KEY (organization_id, default_unit_id)
        REFERENCES units (organization_id, id)
        ON DELETE SET NULL
);

CREATE TABLE marine_sites (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    code VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    region VARCHAR(255) NOT NULL,
    latitude NUMERIC(10, 7) NOT NULL,
    longitude NUMERIC(10, 7) NOT NULL,
    attributes JSONB,
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_marine_sites_org_id UNIQUE (organization_id, id),
    CONSTRAINT uq_marine_sites_org_code UNIQUE (organization_id, code)
);

CREATE TABLE monitoring_stations (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    site_id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    station_type VARCHAR(100) NOT NULL,
    latitude NUMERIC(10, 7) NOT NULL,
    longitude NUMERIC(10, 7) NOT NULL,
    deployed_at TIMESTAMPTZ,
    status VARCHAR(50) NOT NULL,
    CONSTRAINT uq_monitoring_stations_org_id UNIQUE (organization_id, id),
    CONSTRAINT fk_monitoring_stations_site_tenant
        FOREIGN KEY (organization_id, site_id)
        REFERENCES marine_sites (organization_id, id)
        ON DELETE CASCADE
);

CREATE TABLE sensors (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    station_id UUID NOT NULL,
    sensor_type VARCHAR(100) NOT NULL,
    serial_number VARCHAR(120) UNIQUE,
    status VARCHAR(50) NOT NULL,
    installed_at TIMESTAMPTZ,
    calibration_due_at TIMESTAMPTZ,
    configuration JSONB,
    CONSTRAINT uq_sensors_org_id UNIQUE (organization_id, id),
    CONSTRAINT fk_sensors_station_tenant
        FOREIGN KEY (organization_id, station_id)
        REFERENCES monitoring_stations (organization_id, id)
        ON DELETE CASCADE
);

-- datasets exists before migration, but still has legacy single-column foreign keys.
CREATE TABLE datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    methodology_id UUID NULL REFERENCES methodologies(id) ON DELETE SET NULL,
    created_by_user_id UUID NULL REFERENCES users(id) ON DELETE SET NULL,
    code VARCHAR(100) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT NULL,
    source_type VARCHAR(100) NOT NULL DEFAULT 'manual',
    status VARCHAR(50) NOT NULL DEFAULT 'draft',
    collection_start_at TIMESTAMPTZ NULL,
    collection_end_at TIMESTAMPTZ NULL,
    attributes JSONB NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_datasets_org_id UNIQUE (organization_id, id),
    CONSTRAINT uq_datasets_org_code UNIQUE (organization_id, code)
);

CREATE INDEX ix_datasets_org_status
    ON datasets (organization_id, status);

CREATE TABLE ingestion_jobs (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    dataset_id UUID NULL REFERENCES datasets(id) ON DELETE SET NULL,
    source_type VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ NULL,
    records_received BIGINT NOT NULL DEFAULT 0,
    records_persisted BIGINT NOT NULL DEFAULT 0,
    error_message TEXT NULL,
    requested_by_user_id UUID NULL,
    CONSTRAINT uq_ingestion_jobs_org_id UNIQUE (organization_id, id),
    CONSTRAINT fk_ingestion_jobs_requested_by_user_tenant
        FOREIGN KEY (organization_id, requested_by_user_id)
        REFERENCES users (organization_id, id)
        ON DELETE SET NULL
);

CREATE TABLE observations (
    id BIGSERIAL PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    dataset_id UUID NULL REFERENCES datasets(id) ON DELETE RESTRICT,
    sensor_id UUID NOT NULL,
    indicator_id UUID NOT NULL,
    methodology_id UUID NULL,
    unit_id UUID NULL,
    observed_at TIMESTAMPTZ NOT NULL,
    value_type VARCHAR(30) NOT NULL,
    numeric_value NUMERIC(18, 6),
    text_value TEXT,
    boolean_value BOOLEAN,
    json_value JSONB,
    quality_flag VARCHAR(50),
    ingest_source VARCHAR(100) NOT NULL,
    payload JSONB,
    CONSTRAINT fk_observations_sensor_tenant
        FOREIGN KEY (organization_id, sensor_id)
        REFERENCES sensors (organization_id, id)
        ON DELETE CASCADE,
    CONSTRAINT fk_observations_indicator_tenant
        FOREIGN KEY (organization_id, indicator_id)
        REFERENCES indicators (organization_id, id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_observations_methodology_tenant
        FOREIGN KEY (organization_id, methodology_id)
        REFERENCES methodologies (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_observations_unit_tenant
        FOREIGN KEY (organization_id, unit_id)
        REFERENCES units (organization_id, id)
        ON DELETE SET NULL
);

CREATE INDEX ix_observations_observed_at
    ON observations (observed_at);

CREATE INDEX ix_observations_org_time
    ON observations (organization_id, observed_at);

CREATE INDEX ix_observations_org_dataset_time
    ON observations (organization_id, dataset_id, observed_at);

CREATE INDEX ix_observations_org_indicator_time
    ON observations (organization_id, indicator_id, observed_at);

SELECT create_hypertable('observations', 'observed_at', if_not_exists => TRUE);

CREATE TABLE indicator_aggregations (
    id BIGSERIAL PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    site_id UUID NULL,
    station_id UUID NULL,
    sensor_id UUID NULL,
    indicator_id UUID NOT NULL,
    unit_id UUID NULL,
    aggregation_type VARCHAR(50) NOT NULL,
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    value NUMERIC(14, 4) NOT NULL,
    generated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT fk_indicator_aggregations_site_tenant
        FOREIGN KEY (organization_id, site_id)
        REFERENCES marine_sites (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_indicator_aggregations_station_tenant
        FOREIGN KEY (organization_id, station_id)
        REFERENCES monitoring_stations (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_indicator_aggregations_sensor_tenant
        FOREIGN KEY (organization_id, sensor_id)
        REFERENCES sensors (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_indicator_aggregations_indicator_tenant
        FOREIGN KEY (organization_id, indicator_id)
        REFERENCES indicators (organization_id, id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_indicator_aggregations_unit_tenant
        FOREIGN KEY (organization_id, unit_id)
        REFERENCES units (organization_id, id)
        ON DELETE SET NULL
);

CREATE INDEX ix_indicator_aggregations_lookup
    ON indicator_aggregations (organization_id, indicator_id, window_start, window_end);

CREATE TABLE alert_rules (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    indicator_id UUID NOT NULL,
    unit_id UUID NULL,
    operator VARCHAR(10) NOT NULL,
    threshold NUMERIC(14, 4) NOT NULL,
    site_id UUID NULL,
    station_id UUID NULL,
    sensor_id UUID NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_by_user_id UUID NULL,
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT uq_alert_rules_org_id UNIQUE (organization_id, id),
    CONSTRAINT fk_alert_rules_indicator_tenant
        FOREIGN KEY (organization_id, indicator_id)
        REFERENCES indicators (organization_id, id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_alert_rules_unit_tenant
        FOREIGN KEY (organization_id, unit_id)
        REFERENCES units (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_alert_rules_site_tenant
        FOREIGN KEY (organization_id, site_id)
        REFERENCES marine_sites (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_alert_rules_station_tenant
        FOREIGN KEY (organization_id, station_id)
        REFERENCES monitoring_stations (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_alert_rules_sensor_tenant
        FOREIGN KEY (organization_id, sensor_id)
        REFERENCES sensors (organization_id, id)
        ON DELETE SET NULL,
    CONSTRAINT fk_alert_rules_created_by_user_tenant
        FOREIGN KEY (organization_id, created_by_user_id)
        REFERENCES users (organization_id, id)
        ON DELETE SET NULL
);

CREATE TABLE alert_events (
    id UUID PRIMARY KEY,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    rule_id UUID NOT NULL,
    indicator_id UUID NOT NULL,
    sensor_id UUID NULL,
    triggered_at TIMESTAMPTZ NOT NULL,
    observed_value NUMERIC(14, 4) NOT NULL,
    severity VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    context JSONB,
    CONSTRAINT fk_alert_events_rule_tenant
        FOREIGN KEY (organization_id, rule_id)
        REFERENCES alert_rules (organization_id, id)
        ON DELETE CASCADE,
    CONSTRAINT fk_alert_events_indicator_tenant
        FOREIGN KEY (organization_id, indicator_id)
        REFERENCES indicators (organization_id, id)
        ON DELETE RESTRICT,
    CONSTRAINT fk_alert_events_sensor_tenant
        FOREIGN KEY (organization_id, sensor_id)
        REFERENCES sensors (organization_id, id)
        ON DELETE SET NULL
);

CREATE INDEX ix_alert_events_triggered_at
    ON alert_events (triggered_at);

COMMIT;
