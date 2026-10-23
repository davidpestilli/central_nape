-- Fluxogramas por versao de codigo (acesso via Django service role)

create table if not exists public.fluxogramas (
  id uuid primary key default gen_random_uuid(),
  version_id text not null,
  flow_key text not null check (flow_key in ('enderecos', 'obitos')),
  status text not null default 'rascunho' check (status in ('rascunho', 'publicado')),
  definition jsonb,
  layout jsonb not null default '{"nodes":{},"edges":{},"mapNodes":{}}'::jsonb,
  revision integer not null default 1,
  schema_version integer not null default 1,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (version_id, flow_key)
);

create table if not exists public.fluxograma_publicacoes (
  id uuid primary key default gen_random_uuid(),
  fluxograma_id uuid not null references public.fluxogramas(id) on delete cascade,
  version_id text not null,
  flow_key text not null,
  definition jsonb not null,
  schema_version integer not null,
  published_at timestamptz not null default now()
);

create index if not exists fluxograma_publicacoes_fluxograma_id_idx
  on public.fluxograma_publicacoes (fluxograma_id, published_at desc);

create or replace function public.set_fluxogramas_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

drop trigger if exists fluxogramas_updated_at on public.fluxogramas;
create trigger fluxogramas_updated_at
  before update on public.fluxogramas
  for each row execute function public.set_fluxogramas_updated_at();

alter table public.fluxogramas enable row level security;
alter table public.fluxograma_publicacoes enable row level security;
