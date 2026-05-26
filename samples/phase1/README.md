# Phase 1 Validation Fixtures

## Credentials

### SuperAdmin

```text
organization_slug: platform-ops
email: superadmin@platform.local
password: ChangeMe123!
```

### Ocean Watch Admin

```text
organization_slug: ocean-watch
email: admin@oceanwatch.local
password: ChangeMe123!
```

## Seed Script

Run inside the API container or the Python environment after migrations:

```bash
python scripts/dev/seed_phase1_demo.py
```

## Sample CSV

Use this file for ingestion validation:

```text
samples/phase1/ocean_watch_temperature_sample.csv
```

## Expected Seeded References

```text
Indicator code: WATER_TEMP
Methodology code: OW-TEMP-METHOD
Sensor serial number: OW-TEMP-001
Default analytics indicator id: 55555555-5555-5555-5555-555555555555
```
