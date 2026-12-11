create table public.projects (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    name text not null check (char_length(name) between 1 and 100),
    snapshot jsonb not null check (octet_length(snapshot::text) <= 512000),
    created_at timestamptz not null default now()
);
create index projects_owner_created_idx on public.projects (owner_id, created_at desc);
alter table public.projects enable row level security;
revoke all on public.projects from anon, authenticated;
grant select, insert on public.projects to authenticated;
create policy read_own_projects on public.projects for select to authenticated
    using ((select auth.uid()) = owner_id);
create policy create_own_projects on public.projects for insert to authenticated
    with check ((select auth.uid()) = owner_id);
