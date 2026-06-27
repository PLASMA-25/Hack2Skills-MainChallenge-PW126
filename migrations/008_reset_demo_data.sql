-- MindAnchor: wipe demo user's DATA but keep the account itself
-- Run this to reset the demo user to a fresh state

DELETE FROM chat_messages
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM session_todos
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM study_subjects
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM analysis_snapshots
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM daily_plans
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM mood_snapshots
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM journal_entries
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM wellness_sessions
  WHERE user_id = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee';
