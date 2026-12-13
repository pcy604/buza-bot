-- Supabase BUZA_ALARM(hkmfcdfhkxxqwssanrkk) 전면 잠금 — 2026-12-13
--
-- 이 프로젝트의 모든 표는 **service_role 전용**이다. 정책(policy)을 만들지 않는다 —
-- service_role 은 RLS 를 통과하고, anon·authenticated 는 통과하지 못한다.
-- `vaults` 가 이미 이 방식이었다(RLS on + anon GRANT 회수). 나머지를 거기에 맞춘다.
--
-- 왜 지금
--   ① `social_posts` 만 RLS 가 꺼진 채였다(2026-11-12 생성 · sql/social_posts.sql 에 alter 가 빠졌다).
--      공개(anon) 키만 있으면 SNS 초안·발행 기록 60행을 **누구나 읽고 고칠 수 있었다.**
--   ② 나머지 15개 표는 RLS 는 켜져 있는데 anon 에게 GRANT 가 남아 있었다. RLS 가 막아 주지만
--      SELECT 가 **200 + 빈 배열**로 돌아온다 — 막힌 게 아니라 '없다'로 보인다.
--      이 조용한 빈손이 실제로 사고를 냈다: stock-dashboard live-plan 이 11-23~12-13 내내
--      `⬇️ 원장 내려받기 0/7개` 를 찍고 초록불로 지나갔다(원인은 잘못된 키였다).
--      GRANT 를 회수하면 같은 상황에서 42501 로 **시끄럽게** 실패한다.
--   ③ public 스키마의 기본 권한(ALTER DEFAULT PRIVILEGES)이 anon 에게 전부 주도록 돼 있어,
--      새 표를 만들 때마다 ①이 되풀이된다. 그 기본값을 바꾼다.
--
-- ⚠️ 적용 전 반드시 확인 — 이 프로젝트에 붙는 모든 코드가 service_role(또는 sb_secret_) 키를 쓰는가.
--    anon·publishable 키를 쓰는 곳이 하나라도 있으면 그곳이 즉시 멈춘다.
--    점검됨(2026-12-13): buza-bot config.SUPABASE_KEY · stock-dashboard st.secrets[store].key ·
--    GitHub Actions secrets.SUPABASE_KEY. Edge Function 0개 · 정책 0개 · anon 사용처 0곳.
--
-- 실행: Supabase → SQL Editor 에 통째로 붙여넣기(또는 MCP apply_migration). 다시 실행해도 안전.

-- ── ① 표: RLS 켜고 anon·authenticated GRANT 회수 ──────────────────────────────
do $$
declare t text;
begin
  foreach t in array array[
    -- buza-bot
    'users', 'subscriptions', 'channels', 'analyses', 'deliveries', 'bot_state',
    'state_files', 'social_posts',
    -- stock-dashboard
    'portfolios', 'vaults', 'voc', 'strategies', 'usage_events',
    'gov_items', 'gov_kpi_weekly', 'gov_audit'
  ]
  loop
    if to_regclass('public.' || t) is null then
      raise notice '건너뜀(없는 표): %', t;
      continue;
    end if;
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on table public.%I from anon, authenticated', t);
  end loop;
end $$;

-- 시퀀스도 같이 — bigserial 표의 nextval 권한이 anon 에게 남아 있을 이유가 없다.
do $$
declare s text;
begin
  for s in select sequencename from pg_sequences where schemaname = 'public'
  loop
    execute format('revoke all on sequence public.%I from anon, authenticated', s);
  end loop;
end $$;

-- ── ② 함수: 트리거 전용 함수를 외부에서 못 부르게 + search_path 고정 ──────────
--   gov_audit_fn 은 SECURITY DEFINER 인데 anon 이 /rest/v1/rpc/gov_audit_fn 으로 부를 수 있었다.
--   (트리거 함수라 직접 호출하면 어차피 오류지만, 공격 표면은 없는 쪽이 낫다.)
--   트리거 발화 시점에는 EXECUTE 권한을 다시 보지 않으므로 회수해도 트리거는 그대로 돈다.
--   ⚠️ `public` 을 빼면 안 된다(실측 2026-12-13). 함수는 **PUBLIC 에도** EXECUTE 가 있어
--      (ACL 의 `=X/postgres`) anon·authenticated 만 회수하면
--      `has_function_privilege('anon', …, 'EXECUTE')` 가 그대로 true 다 — 구멍이 안 닫힌다.
--      표·시퀀스에는 PUBLIC 항목이 없어 ①처럼 두 역할만 회수하면 된다.
revoke all on function public.gov_audit_fn()   from public, anon, authenticated;
revoke all on function public.gov_touch_fn()   from public, anon, authenticated;
revoke all on function public.gov_audit_lock() from public, anon, authenticated;

--   search_path 가 고정돼 있지 않으면 호출자가 스키마를 바꿔치기할 수 있다(0011 린트).
alter function public.gov_touch_fn()   set search_path = public, pg_temp;
alter function public.gov_audit_lock() set search_path = public, pg_temp;
--   gov_audit_fn 은 docs/sql/gov.sql 에서 이미 `set search_path = public` 로 만든다.

-- ── ③ 재발 방지: 앞으로 만드는 표도 기본이 '잠김' ────────────────────────────
--   지금 기본값은 anon=arwdDxtm — 새 표를 만드는 순간 ①의 구멍이 다시 생긴다.
--   ⚠️ ALTER DEFAULT PRIVILEGES 는 **그 명령을 실행한 역할이 만든 객체**에만 걸린다.
--      SQL Editor·MCP 는 postgres 로 붙으므로 postgres 가 만드는 표를 덮는다.
--      supabase_admin 이 만드는 객체(대시보드 Table Editor 일부·확장)는 여기서 못 덮는다 —
--      **새 표를 만들면 ④의 확인 쿼리를 한 번 돌릴 것.**
alter default privileges in schema public revoke all on tables    from anon, authenticated;
alter default privileges in schema public revoke all on sequences from anon, authenticated;

-- ── ④ 확인 — 아래가 0행이어야 한다 ───────────────────────────────────────────
--   (SQL Editor 에서 위를 돌린 뒤 이 select 만 따로 실행)
-- select c.relname,
--        c.relrowsecurity as rls,
--        has_table_privilege('anon', c.oid, 'SELECT') as anon_select
--   from pg_class c join pg_namespace n on n.oid = c.relnamespace
--  where n.nspname = 'public' and c.relkind = 'r'
--    and (not c.relrowsecurity or has_table_privilege('anon', c.oid, 'SELECT'));
