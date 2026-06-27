# MindAnchor — Mental Wellness Tracker

Exam-prep mental wellness app with OTP + Google auth, MCP tool catalog, and a single FastAPI gateway.

## Stack

- **Backend:** FastAPI, shared MCP tools, Supabase Postgres
- **Frontend:** React + Vite
- **AI:** OpenAI `gpt-4o-mini` via structured outputs
- **Deploy:** Docker on Render (one URL)

## Setup

### 1. Supabase

Create a project and run migrations in order:

```bash
# In Supabase SQL editor
migrations/001_auth.sql
migrations/002_wellness.sql
migrations/003_panel_state.sql
```

### 2. Environment

Copy `.env.example` to `.env` and fill in:

- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`
- `AUTH_JWT_SECRET` (random 32+ chars)
- `OPENAI_API_KEY`
- `RESEND_API_KEY`, `AUTH_EMAIL_FROM` (for OTP email)
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` (optional)

### 3. Local dev

```bash
pip install -r requirements.txt
cd frontend && npm install && npm run dev

# Another terminal
PYTHONPATH=. uvicorn gateway.main:app --reload --port 8000
```

Open http://localhost:5173 (Vite proxies `/api` to backend).

### 4. Docker

```bash
docker build -t mindanchor .
docker run -p 8000:8000 --env-file .env mindanchor
```

### 5. Render

Connect repo, use `render.yaml`, set secret env vars in dashboard.

Update for production:

- `AUTH_OAUTH_CALLBACK_URL=https://your-app.onrender.com/api/auth/oauth/callback`
- `AUTH_FRONTEND_BASE_URL=https://your-app.onrender.com`
- `CORS_ORIGINS=https://your-app.onrender.com`

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/signup` | Register → OTP |
| POST | `/api/auth/login` | Login → OTP |
| POST | `/api/auth/verify-otp` | Verify → JWT |
| GET | `/api/auth/oauth/google` | Google OAuth URL |
| GET/POST | `/api/sessions` | List / create journeys (max 5) |
| POST | `/api/sessions/{id}/onboarding` | Onboarding + first check-in |
| GET | `/api/sessions/{id}/dashboard` | Dashboard data |
| POST | `/api/sessions/{id}/checkin` | Journal check-in |
| PATCH | `/api/sessions/{id}/mood` | Live mood panel |
| POST | `/api/sessions/{id}/chat` | Counselor chat |

## Safety

Crisis support: iCall **9152987821**, Kiran **1800-599-0019**. Not a substitute for professional care.

## MCP Tools

`analyze_journal`, `mood_engine`, `chat_mood_signal`, `detect_patterns`, `risk_assess`, `generate_activities`, `counselor_reply`
