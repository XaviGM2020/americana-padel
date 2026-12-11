create table if not exists public.padel_results (
    match_id text primary key,
    score_a integer,
    score_b integer,
    updated_at timestamptz not null default now(),
    constraint score_a_nonnegative check (score_a is null or score_a >= 0),
    constraint score_b_nonnegative check (score_b is null or score_b >= 0)
);

alter table public.padel_results enable row level security;

drop policy if exists "Public can read padel results" on public.padel_results;
create policy "Public can read padel results"
on public.padel_results for select to anon, authenticated using (true);

drop policy if exists "Public can insert padel results" on public.padel_results;
create policy "Public can insert padel results"
on public.padel_results for insert to anon, authenticated with check (true);

drop policy if exists "Public can update padel results" on public.padel_results;
create policy "Public can update padel results"
on public.padel_results for update to anon, authenticated using (true) with check (true);

drop policy if exists "Public can delete padel results" on public.padel_results;
create policy "Public can delete padel results"
on public.padel_results for delete to anon, authenticated using (true);

grant select, insert, update, delete on public.padel_results to anon, authenticated;
