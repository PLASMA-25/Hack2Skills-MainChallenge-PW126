ALTER TABLE wellness_sessions
  ADD COLUMN IF NOT EXISTS panel_mood INT CHECK (panel_mood BETWEEN 1 AND 5),
  ADD COLUMN IF NOT EXISTS panel_stress INT CHECK (panel_stress BETWEEN 1 AND 5),
  ADD COLUMN IF NOT EXISTS panel_sleep_hours NUMERIC;
