-- 소셜 발행 큐 + 이미지 공개 버킷 (2026-11-12). Supabase SQL Editor 또는 MCP apply_migration 으로 1회 실행.
create table if not exists social_posts (
  id            bigserial primary key,
  content_slug  text not null,
  platform      text not null check (platform in ('threads','x','instagram','naver','reels','youtube')),   -- 2026-11-30 쇼츠(릴스·유튜브) 추가 — 운영 DB 에도 적용함
  payload       jsonb not null,            -- {texts:[], images:[], note}
  status        text not null default 'draft' check (status in ('draft','approved','published','failed')),
  external_id   text,                      -- 게시 후 플랫폼 ID
  error         text,
  created_at    timestamptz default now(),
  published_at  timestamptz
);
create index if not exists social_posts_status on social_posts(status);
-- 2026-12-13 — **이 두 줄이 빠져 있었다.** 11-12 생성 뒤 한 달 동안 공개(anon) 키만으로
--   초안·발행 기록을 읽고 고칠 수 있었다(이 프로젝트에서 RLS 가 꺼진 유일한 표였다).
--   정책은 만들지 않는다 → service_role 전용. 프로젝트 전체 점검은 sql/rls_lockdown.sql.
alter table social_posts enable row level security;
revoke all on table social_posts from anon, authenticated;
insert into storage.buckets (id, name, public) values ('social','social', true) on conflict (id) do nothing;
