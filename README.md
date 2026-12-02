# project_gotcha

Payroll fraud auditor: upload a payroll CSV, score every employee against fraud rules, review flagged cases, and pay verified staff through Squad with maker-checker approval. FastAPI + Supabase backend, Next.js frontend.

Work in progress. The full setup and deployment guide arrives with the deployment step.

## Layout

```
backend/            FastAPI app (app/), tests/
supabase/migrations SQL schema
scripts/            maintenance helpers
```

## Backend, local

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env        # fill in SUPABASE_URL and SUPABASE_SERVICE_KEY
.venv/bin/pytest
.venv/bin/uvicorn app.main:app --reload
curl localhost:8000/api/health
```

## Database

Apply `supabase/migrations/0001_init.sql` to your Supabase project (SQL editor, or `supabase db push` with the CLI).

The browser roles (`anon`, `authenticated`) have no access to any table: the backend uses the service-role key, and the frontend uses Supabase only for sign-in. `audit_log` rejects updates and deletes.

## Token verification mode

Supabase projects sign access tokens either with asymmetric signing keys (current default) or a legacy shared HS256 secret. Check yours:

```bash
python3 scripts/check_jwt_mode.py https://<project-ref>.supabase.co
```

- **Asymmetric**: nothing to set; the backend verifies tokens against the project's public JWKS.
- **Legacy HS256**: set `SUPABASE_JWT_SECRET` in `backend/.env`, or migrate under Dashboard → Project Settings → JWT Keys.
