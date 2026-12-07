-- Upepo Labs schema. Safe to run more than once in the Supabase SQL editor:
-- tables are created only if missing, and each policy is dropped and recreated.

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  full_name text,
  tier text not null default 'free'
    check (tier in ('free', 'foundational', 'intermediate', 'expert', 'professional', 'premium')),
  -- Plans are stacked: each includes every pathway below it.
  -- free = Foundational labs 1-5 of each cloud; foundational, intermediate,
  -- expert, professional = that pathway and all below; premium = Teams (all).
  created_at timestamptz not null default now()
);

create table if not exists public.lab_progress (
  user_id uuid not null references auth.users(id) on delete cascade,
  lab_id text not null,
  block_key text not null,
  done boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key (user_id, lab_id, block_key)
);

create table if not exists public.lab_notes (
  user_id uuid not null references auth.users(id) on delete cascade,
  lab_id text not null,
  title text not null,
  body text not null default '',
  updated_at timestamptz not null default now(),
  primary key (user_id, lab_id, title)
);

create table if not exists public.lab_screenshots (
  user_id uuid not null references auth.users(id) on delete cascade,
  lab_id text not null,
  shot_key text not null,
  storage_path text not null,
  file_name text not null,
  updated_at timestamptz not null default now(),
  primary key (user_id, lab_id, shot_key)
);

create table if not exists public.payments (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  provider text not null default 'flutterwave',
  tx_ref text not null unique,
  plan text not null check (plan in ('foundational', 'intermediate', 'expert', 'professional', 'premium')),
  amount numeric not null,
  currency text not null,
  status text not null default 'pending' check (status in ('pending', 'successful', 'failed')),
  created_at timestamptz not null default now()
);

-- Create a profile row whenever someone signs up.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, full_name)
  values (new.id, coalesce(new.raw_user_meta_data->>'full_name', ''));
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

alter table public.profiles enable row level security;
alter table public.lab_progress enable row level security;
alter table public.lab_notes enable row level security;
alter table public.lab_screenshots enable row level security;
alter table public.payments enable row level security;

drop policy if exists "profiles read own" on public.profiles;
create policy "profiles read own" on public.profiles
  for select using (auth.uid() = id);

-- Learners may rename themselves but never change their own tier.
drop policy if exists "profiles update own" on public.profiles;
create policy "profiles update own" on public.profiles
  for update using (auth.uid() = id) with check (auth.uid() = id);
revoke update on public.profiles from authenticated, anon;
grant update (full_name) on public.profiles to authenticated;

drop policy if exists "progress own" on public.lab_progress;
create policy "progress own" on public.lab_progress
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "notes own" on public.lab_notes;
create policy "notes own" on public.lab_notes
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "screenshots own" on public.lab_screenshots;
create policy "screenshots own" on public.lab_screenshots
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Payments are written only by the server with the service role key.
drop policy if exists "payments read own" on public.payments;
create policy "payments read own" on public.payments
  for select using (auth.uid() = user_id);

-- Private bucket for screenshots. Files live under <user id>/<lab id>/<key>.
insert into storage.buckets (id, name, public)
values ('screenshots', 'screenshots', false)
on conflict (id) do nothing;

drop policy if exists "screenshots read own" on storage.objects;
create policy "screenshots read own" on storage.objects
  for select using (
    bucket_id = 'screenshots' and (storage.foldername(name))[1] = auth.uid()::text
  );

drop policy if exists "screenshots write own" on storage.objects;
create policy "screenshots write own" on storage.objects
  for insert with check (
    bucket_id = 'screenshots' and (storage.foldername(name))[1] = auth.uid()::text
  );

drop policy if exists "screenshots update own" on storage.objects;
create policy "screenshots update own" on storage.objects
  for update using (
    bucket_id = 'screenshots' and (storage.foldername(name))[1] = auth.uid()::text
  );

drop policy if exists "screenshots delete own" on storage.objects;
create policy "screenshots delete own" on storage.objects
  for delete using (
    bucket_id = 'screenshots' and (storage.foldername(name))[1] = auth.uid()::text
  );

-- To upgrade a learner after their payment is confirmed (run as the
-- project owner in the SQL editor, or from a server using the service role):
--   update public.profiles set tier = 'intermediate'   -- or foundational / expert / professional / premium
--   where id = (select id from auth.users where email = 'learner@example.com');

-- ── Migration for projects created before the four pathways ──────────
-- Run once if your profiles table still has the old three-value check.
alter table public.profiles drop constraint if exists profiles_tier_check;
alter table public.profiles add constraint profiles_tier_check
  check (tier in ('free', 'foundational', 'intermediate', 'expert', 'professional', 'premium'));
alter table public.payments drop constraint if exists payments_plan_check;
alter table public.payments add constraint payments_plan_check
  check (plan in ('foundational', 'intermediate', 'expert', 'professional', 'premium'));

-- ── Plan expiry (payments add 31 days at a time) ──────────────────────
-- NULL means no expiry: use it for plans you grant by hand.
alter table public.profiles add column if not exists tier_expires_at timestamptz;

-- ── "This step didn't work" reports from lab pages ────────────────────
create table if not exists public.lab_feedback (
  id bigint generated always as identity primary key,
  user_id uuid references auth.users(id) on delete set null,
  lab_id text not null check (char_length(lab_id) <= 40),
  block text not null check (char_length(block) <= 200),
  message text not null check (char_length(message) between 3 and 2000),
  contact text check (char_length(contact) <= 200),
  page_url text check (char_length(page_url) <= 300),
  created_at timestamptz not null default now()
);
alter table public.lab_feedback enable row level security;
-- Anyone may send a report; nobody can read reports through the API.
-- Read them in the Supabase dashboard (Table editor → lab_feedback).
drop policy if exists "feedback insert" on public.lab_feedback;
create policy "feedback insert" on public.lab_feedback
  for insert to anon, authenticated
  with check (user_id is null or user_id = auth.uid());
grant insert on public.lab_feedback to anon, authenticated;

-- ── "Notify me" waitlist for upcoming areas (security, AI, ...) ───────
create table if not exists public.waitlist (
  id bigint generated always as identity primary key,
  email text not null check (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$' and char_length(email) <= 200),
  topic text not null check (topic in ('security', 'kubernetes', 'ai', 'data', 'devops', 'apis', 'multicloud', 'salesforce', 'teams', 'other')),
  created_at timestamptz not null default now(),
  unique (email, topic)
);
alter table public.waitlist enable row level security;
drop policy if exists "waitlist insert" on public.waitlist;
create policy "waitlist insert" on public.waitlist
  for insert to anon, authenticated with check (true);
grant insert on public.waitlist to anon, authenticated;

-- ── Check My Work ─────────────────────────────────────────────────────
-- Written only by the verify-lab Edge Function (service role). Learners can
-- read their own rows. One row per check: the latest attempt.
create table if not exists public.lab_checks (
  user_id uuid not null references auth.users(id) on delete cascade,
  lab_id text not null check (char_length(lab_id) <= 40),
  check_id text not null check (char_length(check_id) <= 60),
  mode text not null check (mode in ('paste', 'live')),
  passed boolean not null,
  evidence text check (char_length(evidence) <= 4000),
  detail jsonb,
  checked_at timestamptz not null default now(),
  primary key (user_id, lab_id, check_id)
);
-- A lab is verified when every one of its checks has passed.
-- method = 'live' when the lab includes a check the server fetched itself.
create table if not exists public.lab_verifications (
  user_id uuid not null references auth.users(id) on delete cascade,
  lab_id text not null check (char_length(lab_id) <= 40),
  method text not null check (method in ('paste', 'live')),
  verified_at timestamptz not null default now(),
  primary key (user_id, lab_id)
);
alter table public.lab_checks enable row level security;
alter table public.lab_verifications enable row level security;
drop policy if exists "checks read own" on public.lab_checks;
create policy "checks read own" on public.lab_checks
  for select using (auth.uid() = user_id);
drop policy if exists "verifications read own" on public.lab_verifications;
create policy "verifications read own" on public.lab_verifications
  for select using (auth.uid() = user_id);
revoke insert, update, delete on public.lab_checks, public.lab_verifications from anon, authenticated;
grant select on public.lab_checks, public.lab_verifications to authenticated;

-- ── AI lab mentor: daily question allowance ───────────────────────────
-- Counted by the lab-mentor Edge Function (service role) through
-- mentor_take(). Learners can read their own count.
create table if not exists public.mentor_usage (
  user_id uuid not null references auth.users(id) on delete cascade,
  day date not null default (now() at time zone 'utc')::date,
  questions int not null default 0,
  primary key (user_id, day)
);
alter table public.mentor_usage enable row level security;
drop policy if exists "mentor usage read own" on public.mentor_usage;
create policy "mentor usage read own" on public.mentor_usage
  for select using (auth.uid() = user_id);
revoke insert, update, delete on public.mentor_usage from anon, authenticated;
grant select on public.mentor_usage to authenticated;

-- Adds one question for today if the learner is under the limit.
-- Returns the new count, or -1 when the limit is reached.
create or replace function public.mentor_take(p_user uuid, p_limit int)
returns int
language plpgsql
security definer
set search_path = public
as $$
declare n int;
begin
  insert into public.mentor_usage as m (user_id, day, questions)
  values (p_user, (now() at time zone 'utc')::date, 1)
  on conflict (user_id, day) do update
    set questions = m.questions + 1
    where m.questions < p_limit
  returning questions into n;
  return coalesce(n, -1);
end;
$$;
revoke all on function public.mentor_take(uuid, int) from public, anon, authenticated;
grant execute on function public.mentor_take(uuid, int) to service_role;

-- ── Public portfolio ──────────────────────────────────────────────────
-- A learner picks a handle and chooses whether their portfolio is public.
alter table public.profiles add column if not exists handle text;
alter table public.profiles add column if not exists portfolio_public boolean not null default false;
alter table public.profiles drop constraint if exists profiles_handle_check;
alter table public.profiles add constraint profiles_handle_check
  check (handle is null or handle ~ '^[a-z0-9](?:[a-z0-9-]{1,28}[a-z0-9])$');
create unique index if not exists profiles_handle_key on public.profiles (lower(handle));
grant update (full_name, handle, portfolio_public) on public.profiles to authenticated;

-- Anyone may read a public portfolio by handle: the learner's name and the
-- labs they verified. Nothing else about the account is exposed.
create or replace function public.get_portfolio(p_handle text)
returns json
language sql
stable
security definer
set search_path = public
as $$
  select json_build_object(
    'handle', p.handle,
    'name', coalesce(nullif(p.full_name, ''), p.handle),
    'member_since', p.created_at,
    'labs', coalesce((
      select json_agg(json_build_object(
        'lab_id', v.lab_id, 'method', v.method, 'verified_at', v.verified_at)
        order by v.verified_at)
      from public.lab_verifications v where v.user_id = p.id), '[]'::json)
  )
  from public.profiles p
  where lower(p.handle) = lower(p_handle) and p.portfolio_public;
$$;
revoke all on function public.get_portfolio(text) from public;
grant execute on function public.get_portfolio(text) to anon, authenticated;

-- ── Certificates ──────────────────────────────────────────────────────
-- Issued by the verify-lab function when a learner has verified all ten
-- Foundational labs of one cloud. Anyone with the ID can verify one.
create table if not exists public.certificates (
  id text primary key check (id ~ '^UPL-[A-Z]{2,5}-[A-Z]-[A-Z0-9]{8}$'),
  user_id uuid not null references auth.users(id) on delete cascade,
  provider text not null check (provider in ('aws', 'azure', 'gcp')),
  level text not null default 'foundational' check (level in ('foundational', 'intermediate', 'expert', 'professional')),
  issued_at timestamptz not null default now(),
  unique (user_id, provider, level)
);
alter table public.certificates enable row level security;
drop policy if exists "certificates read own" on public.certificates;
create policy "certificates read own" on public.certificates
  for select using (auth.uid() = user_id);
revoke insert, update, delete on public.certificates from anon, authenticated;
grant select on public.certificates to authenticated;

-- Public verification: the holder's name, what it is for, when, and the labs.
create or replace function public.get_certificate(p_id text)
returns json
language sql
stable
security definer
set search_path = public
as $$
  select json_build_object(
    'id', c.id,
    'provider', c.provider,
    'level', c.level,
    'issued_at', c.issued_at,
    'name', coalesce(nullif(p.full_name, ''), p.handle, 'Upepo Labs learner'),
    'handle', case when p.portfolio_public then p.handle end,
    'labs', coalesce((
      select json_agg(json_build_object('lab_id', v.lab_id, 'method', v.method, 'verified_at', v.verified_at) order by v.verified_at)
      from public.lab_verifications v
      where v.user_id = c.user_id and v.lab_id ~ (case c.provider when 'aws' then '^lab-' else '^' || c.provider || '-lab-' end)
    ), '[]'::json)
  )
  from public.certificates c
  join public.profiles p on p.id = c.user_id
  where c.id = upper(p_id);
$$;
revoke all on function public.get_certificate(text) from public;
grant execute on function public.get_certificate(text) to anon, authenticated;

-- Certificates also appear on the public portfolio.
create or replace function public.get_portfolio(p_handle text)
returns json
language sql
stable
security definer
set search_path = public
as $$
  select json_build_object(
    'handle', p.handle,
    'name', coalesce(nullif(p.full_name, ''), p.handle),
    'member_since', p.created_at,
    'labs', coalesce((
      select json_agg(json_build_object(
        'lab_id', v.lab_id, 'method', v.method, 'verified_at', v.verified_at)
        order by v.verified_at)
      from public.lab_verifications v where v.user_id = p.id), '[]'::json),
    'certificates', coalesce((
      select json_agg(json_build_object('id', c.id, 'provider', c.provider, 'level', c.level, 'issued_at', c.issued_at) order by c.issued_at)
      from public.certificates c where c.user_id = p.id), '[]'::json)
  )
  from public.profiles p
  where lower(p.handle) = lower(p_handle) and p.portfolio_public;
$$;
