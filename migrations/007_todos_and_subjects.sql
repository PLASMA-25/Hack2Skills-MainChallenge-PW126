-- MindAnchor: study subjects + session todos

CREATE TABLE IF NOT EXISTS study_subjects (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wellness_session_id UUID NOT NULL REFERENCES wellness_sessions(id) ON DELETE CASCADE,
  subjects JSONB NOT NULL DEFAULT '[]',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (wellness_session_id)
);

CREATE TABLE IF NOT EXISTS session_todos (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wellness_session_id UUID NOT NULL REFERENCES wellness_sessions(id) ON DELETE CASCADE,
  title TEXT NOT NULL,
  completed BOOLEAN NOT NULL DEFAULT false,
  source TEXT NOT NULL DEFAULT 'ai' CHECK (source IN ('ai', 'user')),
  category TEXT NOT NULL DEFAULT 'study' CHECK (category IN ('study', 'wellness', 'break', 'other')),
  time_slot TEXT,
  todo_date DATE NOT NULL DEFAULT CURRENT_DATE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_session_todos_session_date
  ON session_todos(wellness_session_id, todo_date);
