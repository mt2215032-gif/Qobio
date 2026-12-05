DELETE FROM analysis_runs WHERE kind IN ('customers', 'associations', 'reorder');
ALTER TABLE analysis_runs DROP CONSTRAINT analysis_runs_kind_check;
ALTER TABLE analysis_runs ADD CONSTRAINT analysis_runs_kind_check
    CHECK (kind IN ('overview', 'forecast', 'scenario'));
