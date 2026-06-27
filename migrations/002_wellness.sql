-- MindAnchor wellness tables

CREATE TABLE IF NOT EXISTS wellness_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title TEXT NOT NULL DEFAULT 'My wellness journey',
  display_name TEXT,
  age INT CHECK (age BETWEEN 13 AND 40),
  exam_type TEXT,
  days_to_exam INT,
  study_hours_per_day NUMERIC,
  initial_feeling TEXT,
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'archived')),
  onboarding_complete BOOLEAN NOT NULL DEFAULT false,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_wellness_sessions_user ON wellness_sessions(user_id);

CREATE TABLE IF NOT EXISTS journal_entries (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wellness_session_id UUID NOT NULL REFERENCES wellness_sessions(id) ON DELETE CASCADE,
  mood_score INT NOT NULL CHECK (mood_score BETWEEN 1 AND 5),
  stress_level INT NOT NULL CHECK (stress_level BETWEEN 1 AND 5),
  sleep_hours NUMERIC,
  journal_text TEXT NOT NULL,
  ai_tags TEXT[] DEFAULT '{}',
  instant_insight TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_journal_session ON journal_entries(wellness_session_id, created_at DESC);

CREATE TABLE IF NOT EXISTS mood_snapshots (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wellness_session_id UUID NOT NULL REFERENCES wellness_sessions(id) ON DELETE CASCADE,
  live_score NUMERIC NOT NULL CHECK (live_score BETWEEN 0 AND 100),
  factors JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_mood_snapshots_session ON mood_snapshots(wellness_session_id, created_at DESC);

CREATE TABLE IF NOT EXISTS daily_plans (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wellness_session_id UUID NOT NULL REFERENCES wellness_sessions(id) ON DELETE CASCADE,
  plan_date DATE NOT NULL DEFAULT CURRENT_DATE,
  activities JSONB NOT NULL DEFAULT '[]',
  schedule JSONB NOT NULL DEFAULT '[]',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (wellness_session_id, plan_date)
);

CREATE TABLE IF NOT EXISTS analysis_snapshots (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wellness_session_id UUID NOT NULL REFERENCES wellness_sessions(id) ON DELETE CASCADE,
  triggers JSONB NOT NULL DEFAULT '[]',
  patterns JSONB NOT NULL DEFAULT '[]',
  weekly_summary TEXT NOT NULL DEFAULT '',
  risk_level TEXT NOT NULL DEFAULT 'low',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chat_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wellness_session_id UUID NOT NULL REFERENCES wellness_sessions(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
  content TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_chat_session ON chat_messages(wellness_session_id, created_at ASC);
