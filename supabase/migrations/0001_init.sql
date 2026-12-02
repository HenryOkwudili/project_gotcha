-- project_gotcha initial schema.
--
-- Access model: the backend talks to Postgres with the service-role key. RLS is
-- enabled on every table with no policies, and anon/authenticated lose their
-- default grants, so the browser's Supabase client can do nothing but auth.

-- ---------------------------------------------------------------------------
-- Helpers
-- ---------------------------------------------------------------------------

create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

-- ---------------------------------------------------------------------------
-- Roles (assigned by an admin through SQL or the admin endpoint; never self-assigned)
-- ---------------------------------------------------------------------------

create table public.user_roles (
  user_id    uuid not null references auth.users (id) on delete cascade,
  role       text not null check (role in ('auditor', 'approver', 'admin')),
  granted_by uuid references auth.users (id) on delete set null,
  granted_at timestamptz not null default now(),
  primary key (user_id, role)
);

-- ---------------------------------------------------------------------------
-- Uploads (one per payroll CSV; doubles as the analysis job row)
-- ---------------------------------------------------------------------------

create table public.uploads (
  id               uuid primary key default gen_random_uuid(),
  filename         text not null,
  total_rows       integer not null default 0 check (total_rows >= 0),
  status           text not null default 'queued'
                   check (status in ('queued', 'processing', 'completed', 'failed')),
  error            text,           -- generic message only, never row data
  attempts         integer not null default 0 check (attempts >= 0),
  lease_expires_at timestamptz,
  created_by       uuid references auth.users (id) on delete set null,
  created_at       timestamptz not null default now(),
  completed_at     timestamptz
);

create index uploads_created_at_idx on public.uploads (created_at desc);
create index uploads_recovery_idx on public.uploads (status, lease_expires_at)
  where status in ('queued', 'processing');

-- ---------------------------------------------------------------------------
-- Employees (one row per CSV row; scores filled in by the analysis job)
-- ---------------------------------------------------------------------------

create table public.employees (
  id              uuid primary key default gen_random_uuid(),
  upload_id       uuid not null references public.uploads (id) on delete cascade,
  row_number      integer not null,          -- 1-based CSV data row, for error reports
  employee_ref    text,                      -- the CSV's own id column, if present
  name            text not null,
  ministry        text not null,
  salary          numeric(14, 2) not null check (salary >= 0),
  bank_account    text not null,             -- full number: read only by the payout executor
  bank_name       text,
  bank_code       text not null,
  biometric_id    text,
  attendance_rate numeric(5, 2),
  employment_date date,

  -- analysis output
  fraud_score     numeric(5, 2) check (fraud_score between 0 and 100),
  classification  text check (classification in ('VERIFIED', 'REVIEW_REQUIRED', 'HIGH_RISK')),
  red_flags       jsonb not null default '[]'::jsonb,
  rules           text[] not null default '{}',

  -- human review
  review_status   text not null default 'OPEN'
                  check (review_status in ('OPEN', 'CONFIRMED_GHOST', 'CLEARED', 'ESCALATED')),
  review_note     text,
  reviewed_by     uuid references auth.users (id) on delete set null,
  reviewed_at     timestamptz,

  unique (upload_id, row_number)
);

create unique index employees_upload_ref_uniq on public.employees (upload_id, employee_ref)
  where employee_ref is not null;
create index employees_upload_class_idx on public.employees (upload_id, classification);
create index employees_upload_score_idx on public.employees (upload_id, fraud_score desc);
create index employees_upload_review_idx on public.employees (upload_id, review_status);

-- ---------------------------------------------------------------------------
-- Analysis results (one per upload; upserted so re-runs are safe)
-- ---------------------------------------------------------------------------

create table public.analysis_results (
  id                        uuid primary key default gen_random_uuid(),
  upload_id                 uuid not null unique references public.uploads (id) on delete cascade,
  total_employees           integer not null,
  flagged_count             integer not null,  -- classification <> 'VERIFIED'
  estimated_loss            numeric(16, 2) not null default 0,
  classification_counts     jsonb not null default '{}'::jsonb,
  fraud_breakdown           jsonb not null default '{}'::jsonb,
  ministry_breakdown        jsonb not null default '[]'::jsonb,
  analysis_duration_seconds numeric(10, 3),
  processed_at              timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- Payouts
-- ---------------------------------------------------------------------------

create table public.payout_previews (
  id           uuid primary key default gen_random_uuid(),
  upload_id    uuid not null references public.uploads (id) on delete cascade,
  created_by   uuid not null references auth.users (id),
  employee_ids uuid[] not null,
  total_kobo   bigint not null check (total_kobo >= 0),
  hash         text not null,
  created_at   timestamptz not null default now(),
  expires_at   timestamptz not null default (now() + interval '15 minutes'),
  consumed_at  timestamptz,
  consumed_by  uuid references auth.users (id)
);

create index payout_previews_upload_idx on public.payout_previews (upload_id, created_at desc);

create table public.payouts (
  id                    uuid primary key default gen_random_uuid(),
  -- restrict: money records outlive the upload they came from
  upload_id             uuid not null references public.uploads (id) on delete restrict,
  employee_id           uuid not null references public.employees (id) on delete restrict,
  preview_id            uuid references public.payout_previews (id) on delete set null,
  transaction_reference text not null unique,
  amount_kobo           bigint not null check (amount_kobo > 0),
  status                text not null default 'pending'
                        check (status in ('pending', 'success', 'failed', 'reversed')),
  mode                  text not null check (mode in ('mock', 'live')),
  executed_by           uuid references auth.users (id) on delete set null,
  squad_response        jsonb,           -- redacted before storing
  created_at            timestamptz not null default now(),
  updated_at            timestamptz not null default now(),
  unique (upload_id, employee_id)        -- an employee is paid at most once per upload
);

create index payouts_pending_idx on public.payouts (status) where status = 'pending';

create trigger payouts_set_updated_at
  before update on public.payouts
  for each row execute function public.set_updated_at();

-- ---------------------------------------------------------------------------
-- Audit log (append-only)
-- ---------------------------------------------------------------------------

create table public.audit_log (
  id          bigint generated always as identity primary key,
  actor_id    uuid references auth.users (id) on delete set null,  -- null = system / webhook
  action      text not null,   -- upload.created, employee.reviewed, payout.previewed, ...
  target_type text not null,
  target_id   text,
  before      jsonb,           -- changed fields only, account numbers masked
  after       jsonb,
  created_at  timestamptz not null default now()
);

create index audit_log_target_idx on public.audit_log (target_type, target_id, created_at desc);
create index audit_log_created_idx on public.audit_log (created_at desc);

create or replace function public.audit_log_append_only()
returns trigger
language plpgsql
as $$
begin
  raise exception 'audit_log is append-only';
end;
$$;

create trigger audit_log_no_update
  before update or delete on public.audit_log
  for each row execute function public.audit_log_append_only();

create trigger audit_log_no_truncate
  before truncate on public.audit_log
  for each statement execute function public.audit_log_append_only();

-- ---------------------------------------------------------------------------
-- Job claim: atomically take an upload for analysis.
-- Succeeds only if the upload is queued, or processing with an expired lease,
-- and has attempts left. Returns no row when someone else holds it.
-- ---------------------------------------------------------------------------

create or replace function public.claim_upload(
  p_upload_id     uuid,
  p_lease_seconds integer,
  p_max_attempts  integer
)
returns setof public.uploads
language sql
as $$
  update public.uploads
     set status = 'processing',
         attempts = attempts + 1,
         lease_expires_at = now() + make_interval(secs => p_lease_seconds),
         error = null
   where id = p_upload_id
     and attempts < p_max_attempts
     and (status = 'queued'
          or (status = 'processing' and lease_expires_at < now()))
  returning *;
$$;

-- ---------------------------------------------------------------------------
-- Lock down: RLS on, no policies, no grants for browser roles.
-- ---------------------------------------------------------------------------

alter table public.user_roles       enable row level security;
alter table public.uploads          enable row level security;
alter table public.employees        enable row level security;
alter table public.analysis_results enable row level security;
alter table public.payout_previews  enable row level security;
alter table public.payouts          enable row level security;
alter table public.audit_log        enable row level security;

revoke all on public.user_roles, public.uploads, public.employees, public.analysis_results,
              public.payout_previews, public.payouts, public.audit_log
  from anon, authenticated;

revoke update, delete, truncate on public.audit_log from service_role;

revoke execute on function public.claim_upload(uuid, integer, integer) from public, anon, authenticated;
grant execute on function public.claim_upload(uuid, integer, integer) to service_role;
