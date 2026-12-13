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

-- ══════════════════════════════════════════════════════════════════════
-- Lab ratings, verified showcase, cohorts and learner emails
-- ══════════════════════════════════════════════════════════════════════

-- ── Lab ratings ───────────────────────────────────────────────────────
-- Only a learner whose lab is verified can rate it, so every rating comes
-- from someone who finished the build. Comments are private: read them in
-- the Supabase dashboard (Table editor → lab_ratings).
create table if not exists public.lab_ratings (
  user_id uuid not null references auth.users(id) on delete cascade,
  lab_id text not null check (char_length(lab_id) <= 40),
  stars smallint not null check (stars between 1 and 5),
  comment text check (char_length(comment) <= 1000),
  updated_at timestamptz not null default now(),
  primary key (user_id, lab_id)
);
alter table public.lab_ratings enable row level security;
drop policy if exists "ratings read own" on public.lab_ratings;
create policy "ratings read own" on public.lab_ratings
  for select using (auth.uid() = user_id);
drop policy if exists "ratings write verified" on public.lab_ratings;
create policy "ratings write verified" on public.lab_ratings
  for insert with check (
    auth.uid() = user_id
    and exists (select 1 from public.lab_verifications v
                where v.user_id = auth.uid() and v.lab_id = lab_ratings.lab_id));
drop policy if exists "ratings update verified" on public.lab_ratings;
create policy "ratings update verified" on public.lab_ratings
  for update using (auth.uid() = user_id)
  with check (
    auth.uid() = user_id
    and exists (select 1 from public.lab_verifications v
                where v.user_id = auth.uid() and v.lab_id = lab_ratings.lab_id));
drop policy if exists "ratings delete own" on public.lab_ratings;
create policy "ratings delete own" on public.lab_ratings
  for delete using (auth.uid() = user_id);
revoke all on public.lab_ratings from anon;
grant select, insert, update, delete on public.lab_ratings to authenticated;

-- Public averages, only for labs with at least three ratings.
create or replace function public.get_lab_ratings()
returns table (lab_id text, average numeric, ratings int)
language sql
stable
security definer
set search_path = public
as $$
  select r.lab_id, round(avg(r.stars)::numeric, 1), count(*)::int
  from public.lab_ratings r
  group by r.lab_id
  having count(*) >= 3;
$$;
revoke all on function public.get_lab_ratings() from public;
grant execute on function public.get_lab_ratings() to anon, authenticated;

-- ── Verified showcase ─────────────────────────────────────────────────
-- Learners opt in twice: a public portfolio, and a listing on the showcase.
alter table public.profiles add column if not exists showcase boolean not null default false;
-- Learner emails: everyone gets them unless they opt out.
alter table public.profiles add column if not exists email_opt_out boolean not null default false;
grant update (full_name, handle, portfolio_public, showcase, email_opt_out) on public.profiles to authenticated;
-- The handle, portfolio and showcase settings are read on the dashboard.
grant select on public.profiles to authenticated;

create or replace function public.get_showcase(p_limit int default 60)
returns json
language sql
stable
security definer
set search_path = public
as $$
  with shown as (
    select p.id, p.handle, coalesce(nullif(p.full_name, ''), p.handle) as name,
      (select count(*) from public.lab_verifications v where v.user_id = p.id) as verified,
      (select count(*) from public.lab_verifications v where v.user_id = p.id and v.method = 'live') as live,
      (select max(v.verified_at) from public.lab_verifications v where v.user_id = p.id) as latest,
      (select coalesce(json_agg(json_build_object('lab_id', v.lab_id, 'method', v.method) order by v.verified_at desc), '[]'::json)
         from public.lab_verifications v where v.user_id = p.id) as labs,
      (select coalesce(json_agg(json_build_object('id', c.id, 'provider', c.provider, 'level', c.level) order by c.issued_at), '[]'::json)
         from public.certificates c where c.user_id = p.id) as certificates
    from public.profiles p
    where p.portfolio_public and p.showcase and p.handle is not null
  )
  select json_build_object(
    'builders', (select count(*) from shown where verified > 0),
    'verified_labs', (select coalesce(sum(verified), 0) from shown),
    'people', coalesce((
      select json_agg(json_build_object(
        'handle', s.handle, 'name', s.name, 'verified', s.verified, 'live', s.live,
        'latest', s.latest, 'labs', s.labs, 'certificates', s.certificates)
        order by s.latest desc)
      from (select * from shown where verified > 0
            order by latest desc limit least(greatest(coalesce(p_limit, 60), 1), 200)) s), '[]'::json)
  );
$$;
revoke all on function public.get_showcase(int) from public;
grant execute on function public.get_showcase(int) to anon, authenticated;

-- ── Cohorts (Teams plan) ──────────────────────────────────────────────
-- An instructor on the Teams plan creates a cohort and shares its join
-- code. Learners who join agree to share their name, email and lab
-- progress with that instructor. Everything goes through the functions
-- below; the tables themselves are not reachable through the API.
create table if not exists public.cohorts (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  name text not null check (char_length(name) between 3 and 80),
  join_code text not null unique check (join_code ~ '^[A-HJ-NP-Z2-9]{8}$'),
  created_at timestamptz not null default now()
);
create table if not exists public.cohort_members (
  cohort_id uuid not null references public.cohorts(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  joined_at timestamptz not null default now(),
  primary key (cohort_id, user_id)
);
create index if not exists cohort_members_user on public.cohort_members (user_id);
alter table public.cohorts enable row level security;
alter table public.cohort_members enable row level security;
revoke all on public.cohorts, public.cohort_members from anon, authenticated;

create or replace function public.cohort_new_code()
returns text
language sql
volatile
as $$
  select string_agg(substr('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', 1 + floor(random() * 32)::int, 1), '')
  from generate_series(1, 8);
$$;
revoke all on function public.cohort_new_code() from public, anon, authenticated;

-- True when the caller has an active Teams (premium) plan.
create or replace function public.has_teams_plan()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (
    select 1 from public.profiles p
    where p.id = auth.uid() and p.tier = 'premium'
      and (p.tier_expires_at is null or p.tier_expires_at > now()));
$$;
revoke all on function public.has_teams_plan() from public;
grant execute on function public.has_teams_plan() to authenticated;

create or replace function public.create_cohort(p_name text)
returns json
language plpgsql
volatile
security definer
set search_path = public
as $$
declare c public.cohorts;
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '28000'; end if;
  if not public.has_teams_plan() then raise exception 'cohorts need the Teams plan' using errcode = '42501'; end if;
  if (select count(*) from public.cohorts where owner_id = auth.uid()) >= 25 then
    raise exception 'you can run up to 25 cohorts' using errcode = '54000';
  end if;
  loop
    begin
      insert into public.cohorts (owner_id, name, join_code)
      values (auth.uid(), btrim(p_name), public.cohort_new_code())
      returning * into c;
      exit;
    exception when unique_violation then
      -- extremely rare: the random code was taken; try another
    end;
  end loop;
  return json_build_object('id', c.id, 'name', c.name, 'join_code', c.join_code, 'created_at', c.created_at);
end;
$$;
revoke all on function public.create_cohort(text) from public;
grant execute on function public.create_cohort(text) to authenticated;

create or replace function public.rename_cohort(p_cohort uuid, p_name text)
returns void
language sql
volatile
security definer
set search_path = public
as $$
  update public.cohorts set name = btrim(p_name) where id = p_cohort and owner_id = auth.uid();
$$;
revoke all on function public.rename_cohort(uuid, text) from public;
grant execute on function public.rename_cohort(uuid, text) to authenticated;

-- A new code stops the old invite link from working.
create or replace function public.rotate_cohort_code(p_cohort uuid)
returns text
language plpgsql
volatile
security definer
set search_path = public
as $$
declare code text;
begin
  loop
    begin
      update public.cohorts set join_code = public.cohort_new_code()
      where id = p_cohort and owner_id = auth.uid()
      returning join_code into code;
      return code;
    exception when unique_violation then
    end;
  end loop;
end;
$$;
revoke all on function public.rotate_cohort_code(uuid) from public;
grant execute on function public.rotate_cohort_code(uuid) to authenticated;

create or replace function public.delete_cohort(p_cohort uuid)
returns void
language sql
volatile
security definer
set search_path = public
as $$
  delete from public.cohorts where id = p_cohort and owner_id = auth.uid();
$$;
revoke all on function public.delete_cohort(uuid) from public;
grant execute on function public.delete_cohort(uuid) to authenticated;

-- What a learner sees before joining: the cohort's name and its instructor.
create or replace function public.peek_cohort(p_code text)
returns json
language sql
stable
security definer
set search_path = public
as $$
  select json_build_object(
    'name', c.name,
    'instructor', coalesce(nullif(p.full_name, ''), 'your instructor'),
    'member', exists (select 1 from public.cohort_members m where m.cohort_id = c.id and m.user_id = auth.uid()))
  from public.cohorts c join public.profiles p on p.id = c.owner_id
  where c.join_code = upper(btrim(p_code));
$$;
revoke all on function public.peek_cohort(text) from public;
grant execute on function public.peek_cohort(text) to authenticated;

create or replace function public.join_cohort(p_code text)
returns json
language plpgsql
volatile
security definer
set search_path = public
as $$
declare c public.cohorts;
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '28000'; end if;
  select * into c from public.cohorts where join_code = upper(btrim(p_code));
  if not found then raise exception 'no cohort has that code' using errcode = 'P0002'; end if;
  if (select count(*) from public.cohort_members where cohort_id = c.id) >= 500 then
    raise exception 'this cohort is full' using errcode = '54000';
  end if;
  insert into public.cohort_members (cohort_id, user_id) values (c.id, auth.uid())
  on conflict do nothing;
  return json_build_object('id', c.id, 'name', c.name);
end;
$$;
revoke all on function public.join_cohort(text) from public;
grant execute on function public.join_cohort(text) to authenticated;

-- A learner leaves, or the instructor removes a learner.
create or replace function public.leave_cohort(p_cohort uuid, p_user uuid default null)
returns void
language sql
volatile
security definer
set search_path = public
as $$
  delete from public.cohort_members m
  where m.cohort_id = p_cohort
    and m.user_id = coalesce(p_user, auth.uid())
    and (m.user_id = auth.uid()
         or exists (select 1 from public.cohorts c where c.id = p_cohort and c.owner_id = auth.uid()));
$$;
revoke all on function public.leave_cohort(uuid, uuid) from public;
grant execute on function public.leave_cohort(uuid, uuid) to authenticated;

-- The cohorts the caller runs (with codes and sizes) and the ones they joined.
create or replace function public.my_cohorts()
returns json
language sql
stable
security definer
set search_path = public
as $$
  select json_build_object(
    'teams', public.has_teams_plan(),
    'owned', coalesce((
      select json_agg(json_build_object('id', c.id, 'name', c.name, 'join_code', c.join_code,
        'created_at', c.created_at,
        'members', (select count(*) from public.cohort_members m where m.cohort_id = c.id))
        order by c.created_at desc)
      from public.cohorts c where c.owner_id = auth.uid()), '[]'::json),
    'joined', coalesce((
      select json_agg(json_build_object('id', c.id, 'name', c.name, 'joined_at', m.joined_at,
        'instructor', coalesce(nullif(p.full_name, ''), 'your instructor'))
        order by m.joined_at desc)
      from public.cohort_members m
      join public.cohorts c on c.id = m.cohort_id
      join public.profiles p on p.id = c.owner_id
      where m.user_id = auth.uid()), '[]'::json));
$$;
revoke all on function public.my_cohorts() from public;
grant execute on function public.my_cohorts() to authenticated;

-- The instructor's progress view: every learner, every lab they touched.
-- labs: { lab_id: { b: blocks done, c: checks passed, v: verified, at: last activity } }
create or replace function public.cohort_report(p_cohort uuid)
returns json
language sql
stable
security definer
set search_path = public, auth
as $$
  select json_build_object(
    'id', c.id, 'name', c.name, 'join_code', c.join_code, 'created_at', c.created_at,
    'members', coalesce((
      select json_agg(json_build_object(
        'user_id', m.user_id,
        'name', coalesce(nullif(p.full_name, ''), split_part(u.email, '@', 1)),
        'email', u.email,
        'joined_at', m.joined_at,
        'labs', coalesce((
          select json_object_agg(a.lab_id, json_build_object('b', a.blocks, 'c', a.checks, 'v', a.verified, 'at', a.at))
          from (
            select l.lab_id,
              (select count(*) from public.lab_progress x where x.user_id = m.user_id and x.lab_id = l.lab_id and x.done) as blocks,
              (select count(*) from public.lab_checks x where x.user_id = m.user_id and x.lab_id = l.lab_id and x.passed) as checks,
              exists (select 1 from public.lab_verifications x where x.user_id = m.user_id and x.lab_id = l.lab_id) as verified,
              greatest(
                (select max(x.updated_at) from public.lab_progress x where x.user_id = m.user_id and x.lab_id = l.lab_id),
                (select max(x.checked_at) from public.lab_checks x where x.user_id = m.user_id and x.lab_id = l.lab_id),
                (select max(x.verified_at) from public.lab_verifications x where x.user_id = m.user_id and x.lab_id = l.lab_id)) as at
            from (
              select lab_id from public.lab_progress where user_id = m.user_id
              union select lab_id from public.lab_checks where user_id = m.user_id
              union select lab_id from public.lab_verifications where user_id = m.user_id
            ) l
          ) a), '{}'::json))
        order by m.joined_at)
      from public.cohort_members m
      join public.profiles p on p.id = m.user_id
      join auth.users u on u.id = m.user_id
      where m.cohort_id = c.id), '[]'::json))
  from public.cohorts c
  where c.id = p_cohort and c.owner_id = auth.uid();
$$;
revoke all on function public.cohort_report(uuid) from public;
grant execute on function public.cohort_report(uuid) to authenticated;

-- ── Learner emails ────────────────────────────────────────────────────
-- Sent by the learner-emails Edge Function, run every hour by pg_cron (see
-- DEPLOY.md). email_log stops the same email going out twice.
create table if not exists public.email_log (
  user_id uuid not null references auth.users(id) on delete cascade,
  kind text not null check (kind in ('welcome', 'verified', 'certificate', 'nudge')),
  ref text not null default '',
  sent_at timestamptz not null default now(),
  primary key (user_id, kind, ref)
);
alter table public.email_log enable row level security;
revoke all on public.email_log from anon, authenticated;

-- Everything due right now, one row per email:
--   welcome      within 7 days of signing up (confirmed email only)
--   verified     labs verified since the last such email; at most one a day
--   certificate  each certificate, within 7 days of being issued
--   nudge        a lab started 3 to 14 days ago, quiet for 3 days and not
--                verified; one per lab ever, and at most one a week
-- Each person gets at most one of these per run.
create or replace function public.emails_due(p_limit int default 100)
returns table (user_id uuid, email text, name text, kind text, ref text, labs text[])
language sql
stable
security definer
set search_path = public, auth
as $$
  with people as (
    select u.id, u.email, coalesce(nullif(p.full_name, ''), split_part(u.email, '@', 1)) as name, u.created_at
    from auth.users u join public.profiles p on p.id = u.id
    where u.email is not null and u.email_confirmed_at is not null and not p.email_opt_out
  ),
  due as (
    select pe.id, 'welcome'::text as kind, ''::text as ref, null::text[] as labs, 1 as prio
    from people pe
    where pe.created_at > now() - interval '7 days'
      and not exists (select 1 from public.email_log e where e.user_id = pe.id and e.kind = 'welcome')
    union all
    select pe.id, 'certificate', c.id, null, 2
    from people pe join public.certificates c on c.user_id = pe.id
    where c.issued_at > now() - interval '7 days'
      and not exists (select 1 from public.email_log e where e.user_id = pe.id and e.kind = 'certificate' and e.ref = c.id)
    union all
    select pe.id, 'verified', to_char(now() at time zone 'utc', 'YYYY-MM-DD'), v.labs, 3
    from people pe
    cross join lateral (
      select array_agg(x.lab_id order by x.verified_at) as labs
      from public.lab_verifications x
      where x.user_id = pe.id
        and x.verified_at > greatest(now() - interval '3 days',
          coalesce((select max(e.sent_at) from public.email_log e where e.user_id = pe.id and e.kind = 'verified'), '-infinity'))
    ) v
    where v.labs is not null
      and not exists (select 1 from public.email_log e where e.user_id = pe.id and e.kind = 'verified'
                      and e.sent_at > now() - interval '20 hours')
    union all
    select pe.id, 'nudge', n.lab_id, array[n.lab_id], 4
    from people pe
    cross join lateral (
      select g.lab_id
      from public.lab_progress g
      where g.user_id = pe.id and g.done
        and not exists (select 1 from public.lab_verifications x where x.user_id = pe.id and x.lab_id = g.lab_id)
        and not exists (select 1 from public.email_log e where e.user_id = pe.id and e.kind = 'nudge' and e.ref = g.lab_id)
      group by g.lab_id
      having max(g.updated_at) between now() - interval '14 days' and now() - interval '3 days'
      order by max(g.updated_at) desc
      limit 1
    ) n
    where (select max(g.updated_at) from public.lab_progress g where g.user_id = pe.id) < now() - interval '3 days'
      and not exists (select 1 from public.email_log e where e.user_id = pe.id and e.kind = 'nudge'
                      and e.sent_at > now() - interval '7 days')
  )
  -- At most one email per person per run: the most important one.
  select f.id, f.email, f.name, f.kind, f.ref, f.labs
  from (
    select distinct on (d.id) pe.id, pe.email, pe.name, d.kind, d.ref, d.labs, d.prio, pe.created_at
    from due d join people pe on pe.id = d.id
    order by d.id, d.prio
  ) f
  order by f.prio, f.created_at
  limit least(greatest(coalesce(p_limit, 100), 1), 500);
$$;
revoke all on function public.emails_due(int) from public, anon, authenticated;
grant execute on function public.emails_due(int) to service_role;

-- ══════════════════════════════════════════════════════════════════════
-- Size limits (security review, December 2026)
-- Learners write their own notes, progress and screenshot records, so cap
-- their size and number: nobody can fill the database or storage. Limits are
-- far above real use. "not valid" means existing rows are not re-checked.
-- ══════════════════════════════════════════════════════════════════════
do $$ begin
  alter table public.lab_progress add constraint lab_progress_size
    check (lab_id ~ '^([a-z]+-)?lab-[0-9]{1,3}$' and char_length(block_key) <= 80) not valid;
exception when duplicate_object then null; end $$;

do $$ begin
  alter table public.lab_notes add constraint lab_notes_size
    check (lab_id ~ '^([a-z]+-)?lab-[0-9]{1,3}$' and char_length(title) <= 200 and char_length(body) <= 20000) not valid;
exception when duplicate_object then null; end $$;

do $$ begin
  alter table public.lab_screenshots add constraint lab_screenshots_size
    check (lab_id ~ '^([a-z]+-)?lab-[0-9]{1,3}$' and char_length(shot_key) <= 80 and char_length(file_name) <= 255
           and storage_path = user_id::text || '/' || lab_id || '/' || shot_key) not valid;
exception when duplicate_object then null; end $$;

-- At most 300 rows per learner per lab in each table (a lab has a few dozen).
create or replace function public.limit_rows_per_lab()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare n int;
begin
  execute format('select count(*) from public.%I where user_id = $1 and lab_id = $2', tg_table_name)
    into n using new.user_id, new.lab_id;
  if n >= 300 then
    raise exception 'too many % rows for this lab', tg_table_name using errcode = '54000';
  end if;
  return new;
end;
$$;
revoke all on function public.limit_rows_per_lab() from public, anon, authenticated;

drop trigger if exists lab_progress_limit on public.lab_progress;
create trigger lab_progress_limit before insert on public.lab_progress
  for each row execute function public.limit_rows_per_lab();
drop trigger if exists lab_notes_limit on public.lab_notes;
create trigger lab_notes_limit before insert on public.lab_notes
  for each row execute function public.limit_rows_per_lab();
drop trigger if exists lab_screenshots_limit on public.lab_screenshots;
create trigger lab_screenshots_limit before insert on public.lab_screenshots
  for each row execute function public.limit_rows_per_lab();

-- Screenshots: images only, at most 2 MB (the site uploads a resized JPEG).
update storage.buckets
   set file_size_limit = 2097152,
       allowed_mime_types = array['image/jpeg', 'image/png', 'image/webp']
 where id = 'screenshots';
