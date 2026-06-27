-- MindAnchor: wipe ALL user data EXCEPT the demo reviewer account
-- Order matters: delete child tables first to respect FK constraints.

DELETE FROM chat_messages
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM analysis_snapshots
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM daily_plans
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM mood_snapshots
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM journal_entries
  WHERE wellness_session_id IN (
    SELECT id FROM wellness_sessions WHERE user_id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
  );

DELETE FROM wellness_sessions
  WHERE user_id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee';

DELETE FROM email_otp_challenges;

DELETE FROM auth_sessions
  WHERE user_id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee';

DELETE FROM auth_identities
  WHERE user_id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee';

DELETE FROM users
  WHERE id != 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee';
