-- MindAnchor: seed a demo user for reviewers (run AFTER 004_cleanup or on a fresh DB)
-- Credentials: demo_user@demo.com / demo1234
-- This user is pre-verified so it bypasses OTP when the backend detects the demo email.

INSERT INTO users (id, email, password_hash, display_name, email_verified_at, created_at)
VALUES (
  'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee',
  'demo_user@demo.com',
  '$2b$12$.Bge5kzd74YaICrXkl56.eIAROyAKR6w7KWzbyFAiyuWdUWeSGfDq',
  'Demo Reviewer',
  now(),
  now()
)
ON CONFLICT (email) DO UPDATE
  SET password_hash   = EXCLUDED.password_hash,
      display_name    = EXCLUDED.display_name,
      email_verified_at = EXCLUDED.email_verified_at;

INSERT INTO auth_identities (user_id, provider, provider_user_id)
VALUES (
  'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee',
  'email',
  'demo_user@demo.com'
)
ON CONFLICT (provider, provider_user_id) DO NOTHING;
