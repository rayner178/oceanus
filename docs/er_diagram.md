# Multi-Tenant ER Diagram

The diagram below focuses on the core cross-NGO entities requested for the current system. `data_points` is the logical environmental measurement layer, backed by tenant-scoped time-series storage.

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ USERS : owns
    ORGANIZATIONS ||--o{ METHODOLOGIES : defines
    ORGANIZATIONS ||--o{ INDICATORS : defines
    ORGANIZATIONS ||--o{ DATASETS : owns
    ORGANIZATIONS ||--o{ DATA_POINTS : scopes

    USERS ||--o{ DATASETS : creates
    METHODOLOGIES ||--o{ INDICATORS : standardizes
    METHODOLOGIES ||--o{ DATASETS : applied_in
    INDICATORS ||--o{ DATA_POINTS : measures
    DATASETS ||--o{ DATA_POINTS : contains

    ORGANIZATIONS {
        uuid id PK
        varchar slug UK
        varchar name
        varchar country_code
        varchar timezone
        varchar status
    }

    USERS {
        uuid id PK
        uuid organization_id FK
        varchar email
        varchar full_name
        boolean is_active
    }

    METHODOLOGIES {
        uuid id PK
        uuid organization_id FK
        varchar code
        varchar name
        varchar version
    }

    INDICATORS {
        uuid id PK
        uuid organization_id FK
        uuid methodology_id FK
        uuid default_unit_id FK
        varchar code
        varchar name
        varchar domain
        varchar value_type
    }

    DATASETS {
        uuid id PK
        uuid organization_id FK
        uuid methodology_id FK
        uuid created_by_user_id FK
        varchar code
        varchar name
        varchar source_type
        varchar status
    }

    DATA_POINTS {
        bigint id PK
        uuid organization_id FK
        uuid dataset_id FK
        uuid indicator_id FK
        uuid methodology_id FK
        uuid unit_id FK
        timestamptz observed_at
        varchar value_type
    }
```

## Notes

- `organizations` is the tenant boundary.
- `datasets` groups a coherent submission, import, survey, or field campaign.
- `data_points` stores the individual measurements inside a dataset.
- `methodologies` define collection standards, while `indicators` define what is being measured.
