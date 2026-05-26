# Tenant Isolation Migration Strategy

This refactor changes both the API contract and the relational integrity model. For an existing environment, the safest rollout is phased rather than a single all-or-nothing migration.

## Goals

- Remove client-controlled tenant scoping from request payloads.
- Enforce tenant-safe references with composite foreign keys.
- Keep `datasets` as the required parent for all observations.

## Phase 1: Application Rollout

Deploy the application code first with these behavior changes:

- APIs derive tenant scope from the authenticated user.
- `organization_id` is no longer accepted in write payloads for tenant-scoped modules.
- Ingestion always creates or uses a tenant-scoped `dataset` before writing observations.

This phase should be deployed in compatibility mode while the database still has legacy single-column foreign keys.

## Phase 2: Data Validation

Before adding composite foreign keys, validate that all existing child rows already point to parents in the same organization.

Check at minimum:

- `monitoring_stations.organization_id = marine_sites.organization_id`
- `sensors.organization_id = monitoring_stations.organization_id`
- `datasets.organization_id = methodologies.organization_id` when `methodology_id` is not null
- `datasets.organization_id = users.organization_id` when `created_by_user_id` is not null
- `observations.organization_id = datasets/sensors/indicators/methodologies/units.organization_id`
- `ingestion_jobs.organization_id = datasets/users.organization_id` when linked
- `alert_rules` and `alert_events` match the organizations of all referenced entities

Any mismatches should be corrected before enabling strict constraints.

## Phase 3: Add Composite Uniqueness

Add `(organization_id, id)` unique constraints to every tenant-owned parent table that will be referenced by composite foreign keys.

Examples:

- `users`
- `roles`
- `methodologies`
- `units`
- `indicators`
- `marine_sites`
- `monitoring_stations`
- `sensors`
- `datasets`
- `ingestion_jobs`
- `alert_rules`

These constraints enable foreign keys of the form `(organization_id, entity_id)`.

## Phase 4: Add Composite Foreign Keys

Add new composite foreign keys as `NOT VALID`, validate them after the fact, then remove the old single-column foreign keys.

Examples:

```sql
ALTER TABLE monitoring_stations
ADD CONSTRAINT fk_monitoring_stations_site_tenant
FOREIGN KEY (organization_id, site_id)
REFERENCES marine_sites (organization_id, id)
ON DELETE CASCADE
NOT VALID;

ALTER TABLE observations
ADD CONSTRAINT fk_observations_dataset_tenant
FOREIGN KEY (organization_id, dataset_id)
REFERENCES datasets (organization_id, id)
ON DELETE RESTRICT
NOT VALID;
```

Then:

```sql
ALTER TABLE monitoring_stations VALIDATE CONSTRAINT fk_monitoring_stations_site_tenant;
ALTER TABLE observations VALIDATE CONSTRAINT fk_observations_dataset_tenant;
```

Repeat for sensors, indicators, units, methodologies, jobs, alert rules, and alert events.

## Phase 5: Tighten Ingestion Guarantees

- Ensure `observations.dataset_id` is `NOT NULL`.
- Keep `data_points` as a compatibility view over `observations` if downstream consumers still use it.
- Add service-level validation that the authenticated user belongs to the dataset organization when user persistence is fully wired.

## Phase 6: Cleanup

- Remove any old code paths that still expect tenant IDs in request bodies.
- Drop superseded single-column foreign keys after all composite constraints validate successfully.
- Regenerate an Alembic revision that matches the new ORM metadata exactly.

## Operational Notes

- Prefer adding indexes before validating new composite foreign keys on large tables.
- For Timescale-backed `observations`, schedule validation during a quieter period because tenant-wide scans can be expensive.
- Roll out alerting and analytics constraints after ingestion constraints, because they depend on the ingestion side being clean first.
