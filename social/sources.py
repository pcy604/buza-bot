# -*- coding: utf-8 -*-
"""원천 데이터 한 곳 — 대시보드 종합 탭이 보는 것과 같은 파일을 읽어 정규화한다 (2026-11-30).

읽는 것 (stock_screener 저장소)
  results/market_report.json   지수·시장 폭·업종·테마·주도주·규칙 점검·재료 기사
  live/plan_public.json        실전 v1.9 지수 게이트(금요일 확정) · 매수 후보 — **금액 없는 공개본**
                               (2026-11-30 원본 plan_latest.json 은 매수 수량·금액 때문에 비공개로 갔다)
  results/kr_flow.json         외국인 누적 순매수 · 신용융자 잔고
  results/perf_latest.json     주간 52주 신고가·신저가 종목 수(한·미) — 대시보드 _hilo_weekly 와 같은 계산

왜 따로 뺐나
  `sihwang.py` 는 `market_report.json` 만 읽고, `shorts_v2.py` 는 narrative **문자열을
  정규식으로 되파싱**했다(`'🔺전선 +10.3%'` → 10.3). 같은 숫자가 `internals_kr.sectors[].ret`
  에 그대로 있는데도. 문자열 모양이 바뀌면 조용히 0건이 된다.
  → 숫자는 **구조화 필드에서만** 가져온다. narrative 문자열에 의존하는 곳은 아래 두 곳뿐이고
    하나뿐이고(`_intraday` — 장중 저점은 구조화 필드가 없다) 없으면 그 문장만 빠진다.

경로
  환경변수 `SCREENER_DIR` → 그 다음 형제 폴더 후보들. 저장소 이름이 환경마다 다르다
  (로컬 `stock_screener` · 클라우드 체크아웃 `stock-dashboard` · Actions `dash`).
"""
import json
import os
import re
from pathlib import Path

from . import cause_guard as CG

ROOT = Path(__file__).resolve().parent.parent
_CAND = ('stock_screener', 'stock-dashboard', 'dash')


def screener_dir() -> Path | None:
    env = os.environ.get('SCREENER_DIR')
    if env and (Path(env) / 'results').is_dir():
        return Path(env)
    for base in (ROOT.parent, ROOT):
        for name in _CAND:
            p = base / name
            if (p / 'results' / 'market_report.json').exists():
                return p
    return None


def _j(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding='utf-8'))
    except Exception:
        return {} if default is None else default


# ── 날것 읽기 ────────────────────────────────────────────────────────────────
def load_raw(kind: str = 'kr', base: Path | None = None) -> dict:
    """{rec, daily, plan, flow} — rec 은 해당 판(latest_kr/latest_daily)."""
    base = base or screener_dir()
    if base is None:
        raise RuntimeError('stock_screener 저장소를 못 찾았다 — 환경변수 SCREENER_DIR 로 알려 줄 것')
    rep = _j(base / 'results' / 'market_report.json')
    # 공개본을 먼저 — 비공개 원본이 옆에 있으면(차니 PC) 그걸 쓴다. 둘 다 게이트 값은 같다.
    plan = _j(base / 'live' / 'plan_latest.json') or _j(base / 'live' / 'plan_public.json')
    return dict(rec=rep.get(f'latest_{kind}') or {}, daily=rep.get('latest_daily') or {},
                plan=plan, flow=_j(base / 'results' / 'kr_flow.json'),
                #  ⭐ 2026-12-16 — 단일 스냅샷. 지수 등락·수급·시장 폭·신고가를 **한 벌로**
                #  굳혀 둔 파일이다(kr_snapshot.py). 없으면 빈 사전 → 옛 경로로 떨어진다.
                snap=_j(base / 'results' / 'kr_snapshot.json'),
                perf=_j(base / 'results' / 'perf_latest.json'),
                # 실전 원장 공개 성과 — 비율·종목명만 (금액은 들어 있지 않다 · publish_live.py).
                #   마지막 컷의 '올해 수익률' 원천. 없으면 그 줄이 빠진다.
                live=_j(base / 'live' / 'public_perf.json'))


RAW = 'https://raw.githubusercontent.com/pcy604/stock-dashboard/main/'


def load_remote(kind: str = 'kr', timeout: int = 30) -> dict:
    """저장소가 옆에 없을 때(buza-bot 러너) GitHub raw 에서 같은 세 파일을 받아 온다.

    `report_album.load()` 와 같은 주소·같은 판이다. plan_latest·kr_flow 는 없으면 빈 사전으로
    둔다 — 규칙 컷은 빠지지 않고 '판정 불가' 로 정직하게 나간다.
    """
    import requests

    def g(path, d=None):
        try:
            return requests.get(RAW + path, timeout=timeout).json() or (d if d is not None else {})
        except Exception as e:
            print(f'[social sources] {path} 못 받음: {type(e).__name__}')
            return d if d is not None else {}
    rep = g('results/market_report.json')
    # 원격에는 공개본만 있다(비공개 원본은 Supabase) — 쇼츠·글에 필요한 게이트는 공개본에 다 있다
    return dict(rec=rep.get(f'latest_{kind}') or {}, daily=rep.get('latest_daily') or {},
                plan=g('live/plan_public.json'), flow=g('results/kr_flow.json'),
                snap=g('results/kr_snapshot.json'),      # 단일 스냅샷(2026-12-16)
                perf=g('results/perf_latest.json'),      # 4.5MB — 주간 신고가·신저가 막대의 원천
                live=g('live/public_perf.json'))         # 실전 원장 공개 성과(비율만)


def load_any(kind: str = 'kr', rec: dict | None = None) -> dict:
    """옆 저장소 → 없으면 GitHub raw. `rec` 을 주면 그 판을 쓰고 나머지만 받아 온다(미리보기용)."""
    base = screener_dir()
    raw = load_raw(kind, base) if base else load_remote(kind)
    if rec:
        raw = dict(raw, rec=rec, daily=(raw.get('daily') if kind != 'daily' else rec))
    return raw


# ── 정규화 ──────────────────────────────────────────────────────────────────
def _ix(facts: dict, name: str) -> dict:
    for i in facts.get('indices') or []:
        if i.get('name') == name:
            return i
    return {}


FLAT_BAND = 0.7          # |d1| 이 이 안이면 보합. 코스피 하루 0.7% 는 '방향이 있었다'고 말하기 어렵다
BIG_MOVE = 2.0           # 급등·급락


def regime_of(d1) -> tuple:
    """일간 등락 → (regime, 세기 낱말). 상승/하락/보합 분기의 단일 기준점."""
    if d1 is None:
        return 'flat', '보합'
    if d1 >= BIG_MOVE:
        return 'up', '급등'
    if d1 >= FLAT_BAND:
        return 'up', '상승'
    if d1 <= -BIG_MOVE:
        return 'down', '급락'
    if d1 <= -FLAT_BAND:
        return 'down', '하락'
    return 'flat', '보합'


def _intraday(summary: str) -> dict | None:
    """'장중 +2.0%까지 밀렸다가' — narrative 문자열에 의존하는 **유일한** 곳. 없으면 None.

    장중 저점/고점은 구조화 필드가 없다(일봉만 저장한다). 없으면 그 문장만 빠진다.
    """
    m = re.search(r'장중\s*([+\-]?[\d.]+)%까지\s*(밀렸다가|올랐다가)', str(summary or ''))
    if not m:
        return None
    return dict(pct=float(m.group(1)), dir='down' if m.group(2) == '밀렸다가' else 'up')


def _won(eok) -> str:
    """억 단위 숫자 → '+2.9조' · '-691억'. 화면·자막에 쓰는 표기."""
    if eok is None:
        return '-'
    v = float(eok)
    return (f"{v / 10000:+.1f}조" if abs(v) >= 10000 else f"{v:+,.0f}억")


def _flow_today(ctx: dict, market: str = 'KOSPI') -> dict:
    """오늘 투자자별 순매수 — **`facts.ctx.flow.today` 구조화 필드에서** (2026-11-30).

    이전에는 narrative 문자열('코스피 🔺외국인 +2.9조 · …')을 정규식으로 되파싱했다.
    같은 숫자가 ctx 에 그대로 있는데도. 문자열 모양이 바뀌면 조용히 0건이 된다.
    단위는 억원. ui_home.flow_box 가 읽는 것과 같은 자리다.
    """
    #  ⭐ 2026-12-16 #2 — **마감 확정 스냅샷이 있으면 그게 정본이다.**
    #  12-16 실물: 대시보드 -8,617억(kr_flow 12:58 장중) · 시황 -9,385억(마감 뒤) ·
    #  쇼츠 '-8,617억 · 기관 +2,157억'(둘을 섞음). 세 화면이 같은 하루를 두고 다른 숫자를
    #  말했다. 계산이 아니라 **읽은 시각**이 달랐다. 이제 한 벌만 읽는다.
    snap = ((ctx or {}).get('snap') or {})
    row = (snap.get('flow') or {}).get(market) or {}
    if not (row and snap.get('sealed') and not row.get('prov')):
        row = (((ctx or {}).get('flow') or {}).get('today') or {}).get(market) or {}
    return {who: (float(v), _won(v)) for who, v in row.items()
            if who in ('개인', '외국인', '기관', '기타') and v is not None}


def _news(facts: dict, n_max: int = 2, report_days=(), index_dir: str = '',
          stock_names=()) -> list:
    """재료 기사에서 **원인 구절과 출처만**. 기사 속 숫자는 쓰지 않는다.

    2026-11-30 실측: 기사 제목이 '코스피 6.21% 급등' 이었는데 확정 종가는 +4.87% 였다
    (장중·잠정 값). 그래서 숫자는 언제나 우리 데이터에서 가져온다.

    ⭐ 2026-12-14 — 이 재료는 **지수가 움직인 이유**로 읽힌다(훅 "재료는 X."). 그러니
    기사의 주어가 지수여야 한다. 오늘 쇼츠가 "코스피 1.4% 상승 … 재료는 [특징주] AI 해킹
    우려." 로 나갈 뻔했다. AI 해킹 우려는 **보안주**가 오른 이유지 코스피가 오른 이유가
    아니다. 12-05 에 넣은 방향 가드는 기사의 **방향**만 봤지 **주어**는 안 봤다 — 지수가
    오르고 기사도 'up' 이면 그대로 통과한다. 두 가지를 더 본다.
      ① 제목 앞 섹션 머리표(`[특징주]`·`[표]` …)를 벗긴다. 재료 문구가 아니라 지면 이름이고,
         음성이 그대로 읽어 훅이 0.95초 늘었다(그 초과분이 오늘 쇼츠를 통째로 막았다).
      ② 제목에 **시장 낱말**이 없으면 지수 재료로 쓰지 않는다. 개별 종목 기사는 그 종목이
         오른 이유일 뿐이다. 그날 재료가 없으면 그 문장은 빠진다 — 틀린 인과보다 낫다
         ('없는 데이터를 있는 척하지 않는다').
    ⚠️ 남은 구멍 — 머리표 없는 개별 종목 기사는 시장 낱말이 섞여 있으면 아직 통과한다.
       그건 제목만으로는 못 거르고 기사 본문이 필요하다
       (stock_screener `docs/현황.md` '미해결 결함' 에 올려 뒀다).
    """
    pat = re.compile(r'^(?:[^,:]{1,14}[,:]\s*)?(.{3,26}?)(?:에|로|으로|속)\s*(?:\S+\s){0,2}?'
                     r'(?P<v>급등|상승|반등|강세|랠리|급락|하락|약세|조정|폭락|혼조)')
    tag = re.compile(r'^\s*[\[【][^\]】]{1,12}[\]】]\s*')
    #   시장을 말하는 기사만 지수 재료가 된다. 종목·업종 기사는 여기 걸리지 않는다.
    mkt = re.compile('코스피|코스닥|증시|지수|시장|나스닥|다우|S&P|에스앤피', re.I)
    # 2026-12-05 — 재료를 **음성으로 말하려면 방향이 맞아야 한다.** 급락일에 '증안펀드 기대가
    #   재료였습니다' 라고 하면 인과가 거꾸로다. 기사 제목의 동사로 방향을 같이 적어 둔다.
    _DIR = {'급등': 'up', '상승': 'up', '반등': 'up', '강세': 'up', '랠리': 'up',
            '급락': 'down', '하락': 'down', '약세': 'down', '조정': 'down', '폭락': 'down'}
    out, seen = [], set()
    for w in facts.get('why') or []:
        title = (w.get('title') if isinstance(w, dict) else None) or ''
        src = (w.get('source') if isinstance(w, dict) else None) or ''
        adate = (w.get('date') if isinstance(w, dict) else None) or ''
        if not title:                                      # 옛 판은 '“제목” — 출처 (시각)' 문자열
            m = re.search(r'“(.+?)”\s*—\s*([^(]+?)\s*\(', str(w))
            if not m:
                continue
            title, src = m.group(1), m.group(2).strip()
        title = tag.sub('', title)                         # [특징주] 같은 지면 이름은 재료가 아니다
        if not mkt.search(title):                          # 주어가 시장이 아니면 지수 재료가 아니다
            continue
        c = pat.search(title)
        if not c:
            continue
        # ⭐ 2026-12-18 — 원인 한 줄 가드(social/cause_guard.py). 전에는 여기서
        #   구절 속 숫자를 **지워서** 통과시켰다. 이제 숫자가 든 구절은 버린다.
        #   LLM 후보와 같은 검사다: 숫자·날짜·종목명 금지, 구절 실존, 기사 날짜
        #   = 장 날짜, 출처 필수, 방향 일치. 하나라도 걸리면 그 기사는 재료가 아니다.
        cause = c.group(1).strip(' ,·…')
        if cause in seen:
            continue
        art = dict(title=title, source=src.strip(), date=adate,
                   dir=_DIR.get(c.group('v'), ''))
        if CG.validate(cause, art, report_days=report_days,
                       index_dir=index_dir, stock_names=stock_names):
            continue
        seen.add(cause)
        out.append(dict(cause=cause, source=src.strip(), dir=art['dir'],
                        title=title, date=adate))
        if len(out) >= n_max:
            break
    return out


_CAUSE_CACHE: dict = {}


def _cause_news(f: dict, kind: str, date: str, lead: dict, ik: dict,
                ctx: dict, df: dict) -> list:
    """훅의 '재료는 X.' 후보 — LLM 구절 + 가드, 실패하면 그날 원인 줄 생략.

    2026-12-18 원인 한 줄 구조(cause_guard.py):
      · GEMINI_KEY 가 있는 운영 경로: LLM이 당일 기사 제목에서 원인 구절 1개와
        근거 번호만 고르고, 가드를 통과한 것만 쓴다. 탈락·실패 시 **비운다**
        (정규식 추출로 떨어지지 않는다 — 실패한 날의 원인 줄은 없는 게 맞다).
        끄려면 SHORTS_CAUSE_LLM=0. 테스트 conftest 의 더미 키('dummy…')로는
        켜지지 않는다 — 테스트가 진짜 LLM을 부르려 들면 안 된다.
      · 키가 없는 로컬·테스트: 기존 정규식 추출(_news)에 같은 가드를 건다.

    기사 재료는 market_why 가 이미 골라 둔 facts.why + 해설이 인용한
    facts.explain_src 다. 새 기사를 여기서 긁어 오지 않는다.
    미국판은 장 날짜(미국 기준)와 기사 날짜(KST 아침)가 하루 갈리므로 둘 다 허용한다.
    """
    import datetime as _dt
    d1 = lead.get('d1')
    index_dir = 'up' if (d1 or 0) > 0 else ('down' if (d1 or 0) < 0 else '')
    days = [date] if date else []
    if kind != 'kr' and date:
        try:
            days.append(str(_dt.date.fromisoformat(date) + _dt.timedelta(days=1)))
        except ValueError:
            pass
    names = []
    for key in ('turnover_top', 'top', 'bottom', 'featured', 'megacaps'):
        names += [x.get('name') for x in (ik.get(key) or []) if isinstance(x, dict)]
    names += [x.get('name') for x in ((ik.get('new_high_52w') or {}).get('top') or [])]
    names += [x.get('name') for x in ((df.get('us') or {}).get('megacaps') or [])]
    stock_names = [n for n in names if n]

    _key = os.environ.get('GEMINI_KEY') or ''
    if _key and not _key.startswith('dummy') \
            and os.environ.get('SHORTS_CAUSE_LLM') != '0':
        arts, seen = [], set()
        for w in list(f.get('why') or []) + list(f.get('explain_src') or []):
            if isinstance(w, dict) and w.get('title') and w['title'] not in seen:
                seen.add(w['title'])
                arts.append(dict(title=w['title'], source=w.get('source') or '',
                                 date=w.get('date') or ''))
        # 입력은 확정 사실의 **방향만** — 숫자를 주면 구절에 숫자가 섞일 길만 열린다.
        bits = [f"{lead.get('name') or '지수'} {'상승' if index_dir == 'up' else '하락'}"]
        secs = [s for s in (ik.get('sectors') or []) if s.get('ret') is not None]
        if secs:
            top = max(secs, key=lambda s: s['ret'])
            bot = min(secs, key=lambda s: s['ret'])
            if (top.get('ret') or 0) > 0:
                bits.append(f"강세 업종 {top.get('name')}")
            if (bot.get('ret') or 0) < 0:
                bits.append(f"약세 업종 {bot.get('name')}")
        flow = _flow_today(ctx, 'KOSPI') if kind == 'kr' else {}
        if '외국인' in flow:
            bits.append(f"외국인 {'순매수' if flow['외국인'][0] >= 0 else '순매도'}")
        if kind == 'kr':
            nd = _ix(df, '나스닥').get('d1')
            if nd is not None:
                bits.append(f"전일 미국 나스닥 {'상승' if nd >= 0 else '하락'}")
        # facts() 는 한 실행에서 여러 번 불린다(미리보기·재렌더). 같은 날·같은
        # 기사 묶음이면 LLM을 다시 부르지 않는다 — 무료 쿼터는 모델당 하루 20회다.
        key = (kind, date, tuple(a['title'] for a in arts))
        if key not in _CAUSE_CACHE:
            _CAUSE_CACHE[key] = CG.pick(' · '.join(bits), arts, report_days=days,
                                        index_dir=index_dir,
                                        stock_names=stock_names, llm=CG.gemini_llm)
        got = _CAUSE_CACHE[key]
        return [got] if got else []
    return _news(f, report_days=days, index_dir=index_dir, stock_names=stock_names)


def hilo_weekly(perf: dict, market: str = 'KR', weeks: int = 26) -> list:
    """주간 52주 신고가·신저가 종목 수 — `dashboard._hilo_weekly` 와 **같은 계산**.

    perf_latest.json 의 종목마다 `nh`(신고가 주차 목록)·`nl`(신저가 주차 목록)을 주차별로 센다.
    돌려주는 값 [(주차, 신고가 수, 신저가 수)] — 오래된 주가 앞.
    """
    cnt = {}
    for x in (perf or {}).get('stocks') or []:
        if x.get('market') != market:
            continue
        for d in x.get('nh') or []:
            cnt.setdefault(d[0] if isinstance(d, (list, tuple)) else d, [0, 0])[0] += 1
        for d in x.get('nl') or []:
            cnt.setdefault(d[0] if isinstance(d, (list, tuple)) else d, [0, 0])[1] += 1
    #  ⭐ 2026-12-16 #4 — **진행 중인 주를 뺀다.** 주 라벨은 그 주의 금요일이라, 아직
    #  끝나지 않은 주는 라벨이 미래 날짜다(12-15 자료인데 마지막 주가 `2026-12-18`).
    #  그 주의 신고가 28종을 확정인 양 말하면, 다음 주에 숫자가 바뀐다.
    ws = sorted(cnt)
    done = last_friday(str((perf or {}).get('date') or '')[:10] or None)
    if done:
        ws = [w for w in ws if w <= done] or ws
    # 대시보드 _hilo_chart 와 같은 기간: 확정 마지막 주 기준 최근 26주.
    # 신고가·신저가가 없는 주는 0으로 채워 꺾임이 종합 탭과 같아지게 한다.
    if not ws:
        return []
    import datetime as _dt
    try:
        end = _dt.date.fromisoformat(str(ws[-1])[:10])
    except ValueError:
        return [(w, cnt[w][0], cnt[w][1]) for w in ws[-weeks:]]
    out = []
    for i in range(weeks - 1, -1, -1):
        w = str(end - _dt.timedelta(days=7 * i))
        c = cnt.get(w) or [0, 0]
        out.append((w, c[0], c[1]))
    return out


# 어느 지수로 판정하나 — **판의 시장에 맞춰야 한다.**
#   2026-12-01: 미국판 쇼츠 컷⑤ 가 "코스닥만 신규 매수가 열려 있습니다" 라고 말하고 있었다.
#   `gate()` 가 KR·KQ 로 못 박혀 있어 미국 영상이 한국 규칙을 읽은 것이다.
GATE_IX = dict(kr=(('KR', '코스피'), ('KQ', '코스닥')),
               daily=(('US', 'S&P500'),))


def gate(plan: dict, rec_facts: dict, kind: str = 'kr') -> dict:
    """실전 v1.9 지수 게이트 — **그 판의 시장 지수로** 판정한다.

    **확정(plan_latest · 지난 금요일 주봉)과 오늘 종가 기준 거리를 같이 돌려준다.**
    둘이 갈리는 날이 있다(2026-11-30: 확정은 5주선 아래, 오늘 종가는 +1.9% 위).
    한쪽만 말하면 거짓이 된다. 판정 논리는 `stock_screener/ui_home.gate()` 와 같다.
    """
    rows = []
    for k, lab in GATE_IX.get(kind, GATE_IX['kr']):
        x = ((plan or {}).get('index') or {}).get(k) or {}
        if not x:
            continue
        last, ma = x.get('last'), x.get('ma200')
        g5 = (_ix(rec_facts, lab).get('gate5w') or {})
        rows.append(dict(lab=lab, last=last, ma=ma, date=x.get('date'),
                         rule_ok=bool(last is not None and ma is not None and last > ma),
                         live_on=g5.get('live_on'), live_gap=g5.get('live_gap')))
    basis = (plan or {}).get('price_basis')
    if kind == 'daily' and rows:
        # 2026-12-24 — 미국은 실전 매매가 없다. 계획표의 지난주 값 대신 **이 판의 종가**와 200일선으로 위치만 말한다.
        x = _ix(rec_facts, rows[0]['lab'])
        if x.get('close') and x.get('ma200'):
            up = x['close'] > x['ma200']
            rows[0].update(last=x['close'], ma=x['ma200'], date=x.get('date'), rule_ok=up, live_on=up,
                           live_gap=round((x['close'] / x['ma200'] - 1) * 100, 2))
            basis = x.get('date') or basis
    n_ok = sum(r['rule_ok'] for r in rows)
    if not rows:
        head, tone, state = '판정 불가', 'k', 'unknown'
    elif n_ok == len(rows):
        head, tone, state = '매수 가능', 'g', 'open'
    elif n_ok == 0:
        head, tone, state = '매수 중지', 'r', 'closed'
    else:
        head, tone, state = '부분 허용', 'y', 'partial'
    live_ok = [r for r in rows if r.get('live_on')]
    return dict(rows=rows, head=head, tone=tone, state=state, n_ok=n_ok, n=len(rows),
                made=(plan or {}).get('made'), basis=basis,
                live_on=[r['lab'] for r in live_ok], flipped=bool(live_ok) and n_ok == 0,
                lbl=((((plan or {}).get('index') or {}).get(GATE_IX.get(kind, GATE_IX['kr'])[0][0])
                      or {}).get('lbl') or ('200일선' if kind == 'daily' else '5주선')))


_DOW = '월화수목금토일'


def last_friday(on: str | None = None) -> str:
    """`on`(기본 오늘) **이전**의 가장 가까운 금요일. 금요일에 부르면 일주일 전 금요일이다.

    주봉은 그 주가 끝나야 확정된다 — 진행 중인 주의 금요일을 '확정' 이라 부르면 안 된다.
    stock_screener `kr_snapshot.last_friday` 와 같은 계산.
    """
    import datetime as _dt
    try:
        d = _dt.date.fromisoformat(str(on)[:10]) if on else _dt.date.today()
    except Exception:
        d = _dt.date.today()
    return str(d - _dt.timedelta(days=((d.weekday() - 4) % 7 or 7)))


def basis_label(basis: str | None) -> str:
    """규칙 판정 기준일 라벨 — **실제 요일을 읽어서** 붙인다.

    ⚠️ 2026-12-16 #4 — 쇼츠 6컷이 `2026-12-14 금요일 종가 확정` 으로 나갔다. 12-14 는
    **월요일**이다. 규칙이 금요일 종가로 판정하는 건 맞지만, **계획표가 늘 금요일
    종가로 만들어지지는 않는다**(이번엔 12-15 화요일에 12-14 월요일 종가로 만들어졌다).
    라벨에 '금요일' 을 글자 그대로 박아 두고 날짜만 갈아 끼우니 거짓말이 됐다.

    금요일이면 `2026-12-11(금) 종가 확정`, 아니면 `2026-12-14(월) 종가 기준` 이다 —
    금요일이 아닌 날을 '확정' 이라 부르지 않는다(확정은 주가 끝나야 난다).
    """
    t = str(basis or '')[:10]
    if len(t) != 10:
        return ''
    try:
        import datetime as _dt
        w = _DOW[_dt.date.fromisoformat(t).weekday()]
    except Exception:
        return f'{t} 종가 기준'
    return f'{t}({w}) 종가 확정' if w == '금' else f'{t}({w}) 종가 기준'


# 카드뉴스 캡션(`narrative.summary`)의 첫 구절 — "코스피 +1.2%(5,285), 코스닥 -0.7%."
_SUM_IX = re.compile(r'([가-힣A-Za-z&]+)\s*([-−+]?\d+(?:\.\d+)?)%(?:\s*\(([\d,]+)\))?')


def cross_check(f: dict, lead: dict, second: dict, heads: tuple) -> list:
    """같은 묶음에서 나가는 **카드뉴스 캡션**과 **쇼츠**가 같은 숫자를 말하는지.

    왜 필요한가 (2026-12-01, album-preview #31 로그)
      캡션:  "코스피 +1.2%(5,285), 코스닥 -0.7%."
      쇼츠 컷①: "오늘 코스피 1.1% 올랐는데…"
      같은 날 같은 지수인데 숫자가 둘이다. 보는 사람에겐 둘 중 하나가 거짓말이다.
      원인은 `indices[].d1` 이 소수 둘째 자리로 **이미 반올림된 값**이고 캡션은 원값으로
      문장을 만들기 때문이다(1.154 → d1 1.15 → 쇼츠 1.1 / 캡션 1.2).

    돌려주는 값은 문제 문장 목록이다. 0.15%p 를 넘게 갈리면 **데이터가 다른 것**이라
    `script.lint` 가 발행을 막고, 그 안이면 반올림 차이라 경고만 남긴다.
    """
    out = []
    txt = str(((f.get('narrative') or {}).get('summary') or ''))
    if not txt:
        return out
    seen = {m.group(1): m for m in _SUM_IX.finditer(txt[:200])}
    for nm, ix in ((heads[0], lead), (heads[1], second)):
        m, d1 = seen.get(nm), ix.get('d1')
        if not m or d1 is None:
            continue
        cap = float(m.group(2).replace('−', '-'))
        if abs(cap - round(float(d1), 1)) > 1e-9:
            gap = abs(cap - float(d1))
            kind_ = '데이터가 다르다' if gap > 0.15 else '반올림이 갈린다'
            out.append(f'{nm} 캡션 {cap:+.1f}% vs 쇼츠 {float(d1):+.1f}% — {kind_}'
                       + ('' if gap > 0.15 else ' (경고)'))
        if m.group(3) and ix.get('close') is not None:
            lv = float(m.group(3).replace(',', ''))
            if abs(lv - float(ix['close'])) > 1.0:
                out.append(f'{nm} 지수 캡션 {lv:,.0f} vs 쇼츠 {float(ix["close"]):,.0f} — 데이터가 다르다')
    return out


_LIMIT = re.compile(r'상한가\s*([\d,]+)\s*·\s*하한가\s*([\d,]+)')


def _limit_counts(txt) -> dict:
    """캡션에서 상한가·하한가 수를 꺼낸다 — 구조화 필드에 없다(2026-12-01).

    사이트 '시장 폭' 카드의 "상승 2,022 · 하락 535 · 상한가 21 · 하한가 0" 줄이다.
    '상한가 21종 · 하한가 0' 은 하루를 한 줄로 말하는 가장 센 숫자인데 쇼츠가 안 쓰고 있었다.
    """
    m = _LIMIT.search(str(txt or ''))
    if not m:
        return {}
    return dict(up=int(m.group(1).replace(',', '')), down=int(m.group(2).replace(',', '')))


def _breadth_rates(snap_b: dict, up: int, dn: int, fl: int, uni: int) -> dict:
    """시장 폭 비율 — 스냅샷 값을 쓰되, 종목 수와 어긋나면 종목 수로 다시 계산한다.

    2026-12-17 사고: kr_snapshot 의 breadth 개수는 전 종목(2,653종)인데 분모
    universe 는 필터된 1,303종이라 up_pct 가 101.4% 로 봉인됐고, 쇼츠 자막에
    "오른 종목 101%"가 그대로 나갔다. 같은 컷 차트는 internals_kr 개수
    (727/1,295=56%)라 한 화면 안에서 모순이었다. 스냅샷 warnings 에도
    "시장 폭 합이 전체와 다르다"고 적혀 있었지만 렌더링이 무시했다.

    가드: 스냅샷 비율이 0~100 밖이거나, 셋의 합이 100에서 벗어나거나,
    종목 수로 계산한 값과 1.5%p 넘게 다르면 스냅샷 비율·분모 문구를 버리고
    internals 개수(up/down/flat)로 계산한다. 개수도 못 믿으면 rate=None 으로
    두어 컷②가 대형주 컷으로 떨어지게 한다 — 틀린 숫자보다 없는 숫자가 낫다.
    """
    total = up + dn + fl
    denom = total or uni
    calc = None
    if denom and up >= 0 and dn >= 0 and fl >= 0 and total:
        calc = dict(rate=round(up / denom * 100, 1),
                    down_rate=round(dn / denom * 100, 1),
                    flat_rate=round(fl / denom * 100, 1))
    pcts = [snap_b.get(k) for k in ('up_pct', 'down_pct', 'flat_pct')]
    snap_ok = (calc is not None and all(isinstance(p, (int, float)) for p in pcts)
               and all(0 <= p <= 100 for p in pcts)
               and abs(sum(pcts) - 100) <= 1.0
               and abs(pcts[0] - calc['rate']) <= 1.5)
    if snap_ok:
        return dict(rate=pcts[0], down_rate=pcts[1], flat_rate=pcts[2],
                    denom_txt=snap_b.get('denom_txt'), rate_fixed=False)
    if calc is None:
        return dict(rate=None, down_rate=None, flat_rate=None,
                    denom_txt=None, rate_fixed=True)
    return dict(calc, denom_txt=f'{denom:,}종 전체(보합 포함)', rate_fixed=True)


def us_stale(rec: dict) -> str:
    """미국판을 만들면 안 되는 이유(없으면 '') — 2026-12-23 판이 전날까지의 1주 수익률을 '오늘' 로 내보냈다."""
    if (rec or {}).get('kind') != 'daily':
        return ''
    f = rec.get('facts') or {}
    ik = f.get('internals_us') or (f.get('internals') or {}).get('US') or {}
    if ik.get('basis') == 'w1' or (ik.get('asof') and str(ik['asof'])[:10] != str(rec.get('date'))[:10]):
        return f"미국 종목 자료가 하루 기준이 아닙니다(자료 {ik.get('asof')} · 시황 {rec.get('date')})"
    if any(_ix(f, n).get('d1') is None for n in ('S&P500', '나스닥')):
        return '미국 지수의 전날 종가가 비어 하루 등락을 낼 수 없습니다'
    return ''


def facts(kind: str = 'kr', raw: dict | None = None, base: Path | None = None) -> dict:
    """원천 → 대본·카드가 쓰는 평평한 사전. 모든 숫자는 구조화 필드에서 온다."""
    raw = raw or load_raw(kind, base)
    rec, plan, kfl = raw['rec'], raw.get('plan') or {}, raw.get('flow') or {}
    f = rec.get('facts') or {}
    if not f:
        raise RuntimeError(f'latest_{kind} 가 비었다 — market_report.json 확인')
    df = (raw.get('daily') or {}).get('facts') or {}
    n = f.get('narrative') or {}
    #  단일 스냅샷을 ctx 에 얹어 아래 함수들이 한 곳에서 집게 한다(2026-12-16).
    # kr_snapshot.json 은 한국 전용이다. 미국판에 얹으면 한국 시장 폭이 미국 자막을 덮는다.
    snap = (raw.get('snap') or {}) if kind == 'kr' else {}
    ctx = dict(f.get('ctx') or {}, snap=snap)
    usb = df.get('us') or {}
    # 2026-12-01 — 미국판도 한국판과 **같은 스키마**로 시장 내부를 받는다.
    #   `internals_us`(새 1급 키) → 없으면 옛 자리 `internals.US`.
    #   이게 비면 미국판 쇼츠 1~2컷이 한국판과 다른 그림으로 나간다(2026-10~11 내내 그랬다).
    ik = (f.get('internals_kr') or {}) if kind == 'kr' else (
        f.get('internals_us') or (f.get('internals') or {}).get('US') or {})
    date = str(rec.get('date') or f.get('generated') or '')[:10]

    heads = (('코스피', '코스닥') if kind == 'kr' else ('S&P500', '나스닥'))
    lead, second = _ix(f, heads[0]), _ix(f, heads[1])
    reg, mag = regime_of(lead.get('d1'))

    # 2026-12-20 — 한 컷에 두 날짜 금지. 스냅샷의 시장 폭·신고가(internals)가 낡았거나(internals_stale)
    #   스냅샷 날짜가 이 쇼츠 날짜와 다르면 그 둘은 스냅샷에서 **받지 않는다** → 같은 날 리포트(ik) 값만 쓴다.
    #   (사이트 쪽은 stock-dashboard ui_home._date_guard 가 같은 일을 한다.)
    _sd = str(snap.get('internals_asof') or snap.get('asof') or '')[:10]
    snap_int = {} if (snap.get('internals_stale') or (_sd and date and _sd != date)) else snap
    b = ik.get('breadth_all') or {}
    up, dn, fl = b.get('up') or 0, b.get('down') or 0, b.get('flat') or 0
    uni = ik.get('universe') or (up + dn + fl)

    def _secs(rev: bool):
        ss = [s for s in (ik.get('sectors') or [])
              if s.get('ret') is not None and not re.match(r'그외|기타', str(s.get('name') or ''))]
        ss.sort(key=lambda s: -s['ret'] if rev else s['ret'])
        return [(s['name'], float(s['ret'])) for s in ss[:4]]

    # 주도주 — 거래대금 상위(= 돈이 실제로 몰린 곳). 상한가 잡주보다 이게 '체감' 에 가깝다
    lead_stocks = [dict(name=x['name'], ret=x.get('ret'), tag=x.get('tag'))
                   for x in (ik.get('turnover_top') or [])[:3] if x.get('ret') is not None]

    # 시장 폭 비율 가드 — 스냅샷이 종목 수와 어긋나면(2026-12-17 '101%') 다시 계산한다.
    br = _breadth_rates(snap_int.get('breadth') or {}, up, dn, fl, uni)
    cr = (kfl.get('summary') or {}).get('credit') or {}
    fgn = ((kfl.get('summary') or {}).get('KOSPI') or {}) if kind == 'kr' else {}
    fgn_kq = ((kfl.get('summary') or {}).get('KOSDAQ') or {}) if kind == 'kr' else {}
    if kind != 'kr':
        cr = {}

    return dict(
        kind=kind, date=date, regime=reg, mag=mag,
        lead=lead, second=second,
        xcheck=cross_check(f, lead, second, heads),
        intraday=_intraday(n.get('summary')),
        #  ⭐ 2026-12-16 #5 — 분모는 **전 종목(보합 포함)** 하나. 비율은 스냅샷이 이미
        #  낸 값을 그대로 쓰고, 여기서 다시 나누지 않는다. 하락 비율도 세어서 받는다
        #  ('100 - 상승%' 로 빼면 보합이 하락으로 둔갑한다 — 그래서 '상승 34% / 하락 64%'
        #   가 나란히 떴다).
        #  #3 — 신고가는 **종가 기준**이 머릿수다. 장중에만 찍고 밀린 종목은 따로 센다
        #  (12-16 '신고가 9종' 에 안랩 -10.9% · 라온시큐어 -13.4% 가 들어 있었다).
        breadth=dict(up=up, down=dn, flat=fl, universe=uni,
                     rate=br['rate'], down_rate=br['down_rate'],
                     flat_rate=br['flat_rate'], denom_txt=br['denom_txt'],
                     rate_fixed=br['rate_fixed'],
                     new_high=((snap_int.get('hilo') or {}).get('daily') or {}).get('n',
                               (ik.get('new_high_52w') or {}).get('n')),
                     new_high_intraday=((snap_int.get('hilo') or {}).get('daily') or {}).get('n_intraday'),
                     new_high_reversed=((snap_int.get('hilo') or {}).get('daily') or {}).get('n_reversed'),
                     new_low=(ik.get('new_low_52w') or {}).get('n'),
                     turnover=ik.get('turnover_txt'), basis=ik.get('basis'),
                     basis_txt=('최근 1주' if ik.get('basis') == 'w1' else ik.get('basis_txt') or '오늘'),
                     universe_txt=ik.get('basis_universe')),
        sectors_up=_secs(True), sectors_dn=_secs(False),
        # 사이트 '업종 등락' 첫 줄 — '기타 …' 도 넣은 그대로. 화면이 같은 판인지 대조할 때만 쓴다(shots.other_day)
        sector_top=max((x for x in (ik.get('sectors') or []) if x.get('ret') is not None), key=lambda x: x['ret'], default={}).get('name'),
        basis_label=('최근 1주' if ik.get('basis') == 'w1' else '오늘'),   # 기준이 다르면 화면에 적는다
        themes_up=[(t['name'], float(t['ret'])) for t in (ik.get('themes_top') or [])[:2] if t.get('ret') is not None],
        megacaps=[dict(name=m['name'], ret=m.get('ret')) for m in (ik.get('megacaps') or [])[:3]
                  if not re.search(r'우$|우B$|\d우$', str(m.get('name') or ''))],
        leaders=lead_stocks,
        overseas=dict(sox=_ix(df, '필라델피아 반도체'), ndq=_ix(df, '나스닥'), sp=_ix(df, 'S&P500'),
                      vix=_ix(df, 'VIX'), fx=_ix(df, '원/달러'), dow=_ix(df, '다우'),
                      date=str((raw.get('daily') or {}).get('date') or '')[:10]),
        # ── 수급·시장 폭·업종 — 전부 구조화 필드(facts.ctx · facts.us). ui_home 이 읽는 것과 같은 자리다.
        flow_today=_flow_today(ctx, 'KOSPI') if kind == 'kr' else {},
        flow_today_kq=_flow_today(ctx, 'KOSDAQ') if kind == 'kr' else {},
        # 투자자별 매매 추이 — kr_flow.investor 최근 20거래일 (종합 탭 수급 카드와 같은 재료)
        flow_hist=[dict(date=r.get('date'), 외국인=r.get('외국인'), 기관=r.get('기관'), 개인=r.get('개인'))
                   for r in ((kfl.get('investor') or {}).get('KOSPI') or [])
                   if any(r.get(k) for k in ('외국인','기관','개인'))] if kind == 'kr' else [],
        breadth_ctx=ctx.get('breadth') or {},          # today/avg/rank/n/up_days — 30일 평균 대비
        hilo=ctx.get('hilo') or {},                    # 미국 주간 신고가·신저가(nh/nl/prev)
        # 미국 — narrative.sector·stocks 가 빈 문자열이라(2026-11-30 확인) 쇼츠 미국판이 3컷 14초로
        #   쪼그라들어 있었다. 구조화된 facts.us 를 그대로 쓴다.
        us_sectors=[(x['name'], float(x['d1'])) for x in (usb.get('sectors') or []) if x.get('d1') is not None],
        us_megacaps=[dict(name=x['name'], sym=x.get('sym'), d1=x.get('d1'))
                     for x in (usb.get('megacaps') or []) if x.get('d1') is not None],
        us_assets=[(x['name'], float(x['d1'])) for x in (usb.get('assets') or []) if x.get('d1') is not None],
        hy=df.get('hy') or {},
        # ── 사이트 시각 자료를 쇼츠에 그대로 싣기 위한 재료 (2026-11-30 3차) ──────────
        heatmap=[dict(name=x['name'], sec=x.get('sec'), mc=float(x.get('mc') or 0),
                      ret=float(x['ret'])) for x in (ik.get('heatmap') or []) if x.get('ret') is not None],
        breadth_hist=[dict(date=x['date'], up=x.get('up') or 0, down=x.get('down') or 0,
                           flat=x.get('flat') or 0) for x in (ik.get('breadth_hist') or [])],
        breadth_hist_w=[dict(date=x['date'], up=x.get('up') or 0, down=x.get('down') or 0,
                             flat=x.get('flat') or 0) for x in (ik.get('breadth_hist_w') or [])],
        hilo_weekly=hilo_weekly(raw.get('perf') or {}, 'KR' if kind == 'kr' else 'US'),
        featured=[dict(name=x['name'], ret=x.get('ret'), tag=x.get('tag'))
                  for x in (ik.get('featured') or [])[:6] if x.get('ret') is not None],
        # 상승 상위 — 사이트 종합 탭 '상승 상위(시총 1,000억+)'. 오늘 +30% 간 종목이 여기 있다.
        #   2026-12-01 차니: 사람들이 보러 오는 건 지수가 아니라 이 목록이다.
        gainers=[dict(name=x['name'], ret=x.get('ret'),
                      tag=next((y.get('tag') for y in (ik.get('featured') or []) + (ik.get('turnover_top') or [])
                                if y.get('sym') and y.get('sym') == x.get('sym') and y.get('tag')), None))
                 for x in (ik.get('top') or [])[:6] if x.get('ret') is not None],
        losers=[dict(name=x['name'], ret=x.get('ret'),
                     tag=next((y.get('tag') for y in (ik.get('featured') or []) + (ik.get('turnover_top') or [])
                               if y.get('sym') and y.get('sym') == x.get('sym') and y.get('tag')), None))
                for x in (ik.get('bottom') or [])[:6] if x.get('ret') is not None],
        # 상한가·하한가 — 구조화 필드에 없고 캡션 문장에만 있다(`narrative.breadth`).
        limit_up=_limit_counts((f.get('narrative') or {}).get('breadth')),
        # 52주 신고가 **종목 이름** — 사이트 종합 탭의 '52주 신고가' 목록과 같은 자리.
        #   이름이 있어야 "돈이 어디로 갔나" 를 사실로 말할 수 있다(2026-12-01 차니).
        new_high_names=[dict(name=x['name'], ret=x.get('ret'))
                        for x in ((ik.get('new_high_52w') or {}).get('top') or [])[:6]
                        if x.get('ret') is not None],
        new_high_n=(ik.get('new_high_52w') or {}).get('n'),
        # 강세 업종의 **대장주** — 업종 이름만 말하면 추상적이다. '전선' 이 아니라 '가온전선 +15.6%'.
        sector_leads=[dict(sector=x['name'], ret=float(x['ret']), lead=x.get('lead'),
                           lead_ret=x.get('lead_ret'), n=x.get('n'),
                           members=[m['name'] for m in (x.get('members') or [])[:2]])
                      for x in sorted([s for s in (ik.get('sectors') or []) if s.get('ret') is not None],
                                      key=lambda s: -s['ret'])[:5]
                      if x.get('lead')],
        sector_leads_dn=[dict(sector=x['name'], ret=float(x['ret']), lead=x.get('lead'),
                              lead_ret=x.get('lead_ret'), n=x.get('n'),
                              members=[m['name'] for m in (x.get('members') or [])[:2]])
                         for x in sorted([s for s in (ik.get('sectors') or []) if s.get('ret') is not None],
                                         key=lambda s: s['ret'])[:5]
                         if x.get('lead')],
        # 사이트는 '양자암호 +11.0% 24/26종 상승' 처럼 **몇 종 중 몇 종이 올랐나**를 보여 준다.
        #   그게 테마의 설득력이다 — 이름만으로는 한 종목이 끌었는지 알 수 없다.
        themes_full=[dict(name=t['name'], ret=float(t['ret']), n=t.get('n'), up=t.get('up'),
                          members=[dict(name=x['name'], ret=x.get('ret'))
                                   for x in (t.get('lead') or [])[:3] if isinstance(x, dict)],
                          lead=[y['name'] for y in (t.get('lead') or [])[:2]])
                     for t in (ik.get('themes_top') or [])[:3] if t.get('ret') is not None],
        # 외국인 누적·신용잔고 — kr_flow.json(주 2회 갱신) · ctx.flow(오늘). 날짜가 달라 따로 둔다.
        foreign=dict(d20=fgn.get('d20'), d5=fgn.get('d5'), date=fgn.get('date')),
        foreign_kq=dict(d20=fgn_kq.get('d20'), d5=fgn_kq.get('d5'), date=fgn_kq.get('date')),
        credit=dict(v=cr.get('v'), from_peak=cr.get('from_peak'), date=cr.get('date')),
        gate=gate(plan, f, kind), plan=plan,
        news=_cause_news(f, kind, date, lead, ik, ctx, df), rule_checks=[re.sub(r'\*\*', '', x) for x in (f.get('rule_checks') or [])],
        ledger=n.get('ledger'), summary=n.get('summary'),
        live=raw.get('live') or {},
    )
