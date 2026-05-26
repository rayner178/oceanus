BEGIN;

ALTER TABLE observations
ADD CONSTRAINT chk_observations_value_type_integrity CHECK (
    (value_type = 'numeric' AND numeric_value IS NOT NULL AND text_value IS NULL AND boolean_value IS NULL AND json_value IS NULL) OR
    (value_type = 'text' AND text_value IS NOT NULL AND numeric_value IS NULL AND boolean_value IS NULL AND json_value IS NULL) OR
    (value_type = 'boolean' AND boolean_value IS NOT NULL AND numeric_value IS NULL AND text_value IS NULL AND json_value IS NULL) OR
    (value_type = 'json' AND json_value IS NOT NULL AND numeric_value IS NULL AND text_value IS NULL AND boolean_value IS NULL)
);

COMMIT;
