-- MindAnchor: add gender column to wellness_sessions

ALTER TABLE wellness_sessions ADD COLUMN IF NOT EXISTS gender TEXT;
