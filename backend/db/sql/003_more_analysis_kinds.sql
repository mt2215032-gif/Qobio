-- Customer segments, products bought together and the reorder optimiser are
-- stored as analysis runs, like the existing overview/forecast/scenario runs.
ALTER TABLE analysis_runs DROP CONSTRAINT analysis_runs_kind_check;
ALTER TABLE analysis_runs ADD CONSTRAINT analysis_runs_kind_check
    CHECK (kind IN ('overview', 'forecast', 'scenario', 'customers', 'associations', 'reorder'));
