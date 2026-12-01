# -*- coding: utf-8 -*-
"""#31 실물 영상에서 나온 결함 — 조사·줄바꿈·수치 일치·히트맵 가독성 (2026-12-01).

차니가 kr_shorts_2026-12-01.mp4 를 직접 보고 적어 준 것들이다. 각 항목은
**영상에서 보인 그대로**를 재현하고, 고친 코드가 그것을 막는지 본다.

  ② "코스피 1.1% 올랐는데… 코스닥도 내렸습니다"  → 대조인데 첨가 조사
  ③ 보조줄 '테마 3 · 특징주 6종' vs 화면 '테마 2 · 특징주 3'
     컷5 초록 막대 2개 + 제목 '부분 허용'
     컷3 X축 끝 라벨이 미래 날짜(12-04)
  ④ 작은 칸 종목 글자가 깨알같이 겹쳐 안 보인다
"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# ── ② 조사 ──────────────────────────────────────────────────────────────────
def test_contrast_takes_eun_not_do():
    """방향이 갈리면 '도'(첨가)가 아니라 '은/는'(대조)."""
    from social import josa as J
    assert J.also('코스닥', same_dir=False) == '은'
    assert J.also('코스닥', same_dir=True) == '도'
    assert J.also('코스피', same_dir=False) == '는'


@pytest.mark.parametrize('w,eun,i,eul', [
    ('코스닥', '은', '이', '을'), ('코스피', '는', '가', '를'),
    ('전선', '은', '이', '을'), ('반도체', '는', '가', '를'),
    ('기아', '는', '가', '를'), ('삼성전자', '는', '가', '를')])
def test_josa_by_final_consonant(w, eun, i, eul):
    from social import josa as J
    assert (J.eun(w), J.i(w), J.eul(w)) == (eun, i, eul)


def test_josa_reads_alphanumeric_names_aloud():
    """'S&P500' 은 '에스앤피 오백' 으로 읽히므로 받침이 있다 — 'S&P500가' 가 찍혔던 버그."""
    from social import josa as J
    assert J.i('S&P500') == '이'


def test_lint_catches_the_31_sentence():
    """#31 자막 그대로를 넣으면 잡히고, 고친 문장은 통과한다."""
    from social.script import josa_problems
    bad = josa_problems('오늘 코스피 1.1% 올랐는데, 지금 사도 될까요? 코스닥도 0.3% 내렸습니다.')
    assert len(bad) == 1 and '코스닥은' in bad[0]
    assert josa_problems('오늘 코스피 1.1% 올랐는데, 지금 사도 될까요? 코스닥은 0.3% 내렸습니다.') == []
    assert josa_problems('오늘 코스피 1.1% 올랐는데, 지금 사도 될까요? 코스닥도 0.3% 올랐습니다.') == []


def test_hook_picks_the_particle_from_direction():
    """컷① 생성기 자체가 방향을 보는지 — 같은 재료에서 부호만 뒤집어 본다."""
    from social.script import cut_hook
    base = dict(lead=dict(name='코스피', d1=1.1, close=5285), regime='up', mag='상승',
                second=dict(name='코스닥', d1=-0.3), breadth={}, heatmap=[], intraday={})
    assert '코스닥은' in cut_hook(base).say
    base['second'] = dict(name='코스닥', d1=0.3)
    assert '코스닥도' in cut_hook(base).say


# ── 자막 줄바꿈 ──────────────────────────────────────────────────────────────
def test_subtitle_breaks_at_sentences_and_keeps_numbers_together():
    from social.card9 import _subtitle
    h = _subtitle('오늘 코스피 1.1% 올랐는데, 지금 사도 될까요? 코스닥은 0.3% 내렸습니다.')
    assert h.count('<p>') == 2, h
    assert '<nobr>1.1% 올랐는데,</nobr>' in h and '<nobr>0.3% 내렸습니다.</nobr>' in h


def test_subtitle_escapes_everything_outside_the_chunk():
    """덩어리 밖 글자도 escape 돼야 한다 — 순서를 틀리면 '<' 가 그대로 나간다."""
    from social.card9 import _subtitle
    h = _subtitle('a < b 1.0% 올랐습니다. <script>x</script>')
    assert '<script>' not in h and '&lt;script&gt;' in h and 'a &lt; b' in h


def test_subtitle_css_keeps_korean_words_whole():
    from social import card9 as C9
    assert 'word-break:keep-all' in C9.CSS and '.sub nobr{white-space:nowrap}' in C9.CSS


# ── ③ 화면 숫자와 보조줄이 같은가 ────────────────────────────────────────────
FA_LEAD = dict(regime='up', themes_full=[dict(name=f'테마{i}', ret=10 - i) for i in range(6)],
               sectors_up=[(f'업종{i}', 9 - i) for i in range(6)], sectors_dn=[],
               featured=[dict(name=f'종목{i}', ret=5 - i, tag=f'거래대금 {i + 1}위') for i in range(9)],
               us_sectors=[], leaders=[])


def test_leaders_note_counts_what_is_actually_drawn():
    """#31: 보조줄 '테마 3 · 특징주 6종' 인데 화면엔 테마 2 · 특징주 3 이었다."""
    from social.card9 import LEAD_N, _viz
    from social.script import cut_leaders
    c = cut_leaders(FA_LEAD)
    html = _viz(c.viz)
    n_sec = html.count("<span class='chip", 0, html.index('강세 테마'))
    body = html[html.index('강세 테마'):]
    n_th = body.count("<span class='chip", 0, body.index('특징주'))
    n_ft = html.count("<div class='lrow'>")
    assert (n_sec, n_th, n_ft) == (LEAD_N['sectors'], LEAD_N['themes'], LEAD_N['stocks'])
    assert f'강세 업종 {n_sec}' in c.note and f'테마 {n_th}' in c.note and f'특징주 {n_ft}종' in c.note


def test_gauge_shows_a_verdict_per_row():
    """#31: 초록 막대 2개 + 제목 '부분 허용'. 막대는 오늘 거리, 판정은 금요일 종가다."""
    from social.card9 import _gauge
    h = _gauge([dict(lab='코스피', gap=1.9, ok=False), dict(lab='코스닥', gap=7.0, ok=True)])
    assert h.count("class='jg") == 2
    assert "jg no'>매수 중지" in h and "jg ok'>매수 가능" in h
    assert '막대 =' in h and '칩 =' in h, '무엇이 무엇인지 적혀 있어야 한다'


def test_gauge_verdicts_match_the_headline_state():
    """제목(부분 허용/매수 가능/매수 중지)과 칩의 개수가 맞는가."""
    from social.card9 import _gauge
    from social.script import cut_rule
    for state, rows, want in (
            ('partial', [dict(lab='코스피', rule_ok=False, live_gap=1.9),
                         dict(lab='코스닥', rule_ok=True, live_gap=7.0)], 1),
            ('open', [dict(lab='코스피', rule_ok=True, live_gap=1.9),
                      dict(lab='코스닥', rule_ok=True, live_gap=7.0)], 2),
            ('closed', [dict(lab='코스피', rule_ok=False, live_gap=-1.9),
                        dict(lab='코스닥', rule_ok=False, live_gap=-7.0)], 0)):
        c = cut_rule(dict(gate=dict(state=state, rows=rows, lbl='5주선', basis='2026-11-27'), plan={}))
        h = _gauge(c.viz['rows'], c.viz['lbl'])
        assert h.count("jg ok'") == want, f'{state}: 가능 칩 {h.count("jg ok")}개, 기대 {want}'
        assert c.big == {'partial': '부분 허용', 'open': '매수 가능', 'closed': '매수 중지'}[state]


def test_week_label_never_shows_a_future_date():
    """#31: X축 끝이 12-04(그날은 12-01). 주 라벨은 금요일이라 진행 중인 주는 미래다."""
    import datetime as dt
    from social.card9 import _week_lab
    fut = (dt.date.today() + dt.timedelta(days=3)).isoformat()
    past = (dt.date.today() - dt.timedelta(days=30)).isoformat()
    assert _week_lab(fut) == '이번 주'
    assert _week_lab(past) == past[5:10]


def test_hilo_x_axis_uses_the_safe_label():
    import datetime as dt
    from social.card9 import _hilo
    fut = (dt.date.today() + dt.timedelta(days=3)).isoformat()
    h = _hilo([('2026-09-25', 10, 3), (fut, 13, 367)])
    assert '이번 주' in h and fut[5:10] not in h


# ── ③ 캡션과 쇼츠가 같은 숫자를 말하는가 ─────────────────────────────────────
def test_cross_check_reproduces_the_31_mismatch():
    """#31 로그: 캡션 '코스피 +1.2%(5,285)' · 쇼츠 컷① '1.1%'. 같은 날 같은 지수다."""
    from social.sources import cross_check
    f = {'narrative': {'summary': '코스피 +1.2%(5,285), 코스닥 -0.7%. 이하 생략'}}
    bad = cross_check(f, dict(d1=1.15, close=5285.0), dict(d1=-0.7), ('코스피', '코스닥'))
    assert len(bad) == 1 and '반올림' in bad[0] and '(경고)' in bad[0]


def test_cross_check_blocks_when_the_data_really_differs():
    from social.sources import cross_check
    from social.script import lint, Script, Cut
    f = {'narrative': {'summary': '코스피 +1.2%(5,285), 코스닥 -0.7%.'}}
    bad = cross_check(f, dict(d1=4.87, close=5155.0), dict(d1=-0.7), ('코스피', '코스닥'))
    assert len(bad) == 2 and all('(경고)' not in x for x in bad)
    s = Script(kind='kr', date='2026-12-01', regime='up', cuts=[], xcheck=bad)
    assert any('숫자 대조' in x for x in lint(s)), 'lint 가 발행을 막아야 한다'


def test_cross_check_is_silent_when_they_agree():
    from social.sources import cross_check
    f = {'narrative': {'summary': '코스피 +4.9%(5,155), 코스닥 +3.7%.'}}
    assert cross_check(f, dict(d1=4.87, close=5155.03), dict(d1=3.66), ('코스피', '코스닥')) == []


# ── ④ 히트맵 가독성 ─────────────────────────────────────────────────────────
HEAT_ROWS = ([dict(name=n, mc=mc, ret=r) for n, mc, r in
              [('삼성전자', 5200000, 1.2), ('SK하이닉스', 3100000, -2.4), ('LG에너지솔루션', 900000, .4),
               ('삼성바이오로직스', 700000, 1.1), ('현대차', 600000, -.8), ('기아', 480000, 2.1)]]
             + [dict(name=f'종목{i}', mc=200000 - i * 3000, ret=(i % 7) - 3) for i in range(60)])


def test_heatmap_draws_few_enough_tiles_to_be_readable():
    from social.card9 import HEAT_N, _heatmap
    assert _heatmap(HEAT_ROWS).count('<i ') == HEAT_N


def test_every_heatmap_label_is_big_enough_to_read():
    """#31: 작은 칸 글자가 깨알같이 겹쳤다. 이제 **읽히는 크기 아니면 안 넣는다**."""
    from social.card9 import HEAT_FS_MIN, _heatmap
    sizes = [int(m) for m in re.findall(r"<b[^>]*font-size:(\d+)px'>", _heatmap(HEAT_ROWS))]
    assert sizes, '라벨이 하나도 없으면 히트맵이 아니라 색종이다'
    assert min(sizes) >= HEAT_FS_MIN, f'너무 작은 라벨: {sorted(sizes)[:3]}'


def test_small_tiles_are_plain_colour_blocks():
    """라벨 없는 칸이 더 많아야 한다 — 전부에 글자를 넣으면 다시 #31 이다."""
    from social.card9 import _heatmap
    h = _heatmap(HEAT_ROWS)
    assert h.count('<b') < h.count('<i ') / 2


def test_heat_fit_refuses_tiny_tiles():
    from social.card9 import _heat_fit
    assert _heat_fit('삼성전자', 60, 40) == (0, 0)
    fs, lines = _heat_fit('삼성전자', 420, 300)
    assert fs >= 32 and lines == 1


def test_long_names_use_the_short_form():
    from social.card9 import HEAT_SHORT, _heatmap
    h = _heatmap(HEAT_ROWS)
    assert 'LG에너지솔루션' not in h and HEAT_SHORT['LG에너지솔루션'] in h


def test_heatmap_labels_are_not_italic():
    """칸이 <i> 라 기본 italic 이 상속된다 — 2026-12-01 실물에서 종목명이 기울어 나왔다."""
    from social import card9 as C9
    assert re.search(r'\.heat i\{font-style:normal', C9.CSS)


def test_spark_caption_explains_its_colour():
    """선 색은 60거래일 방향, 큰 숫자는 오늘 등락 — 갈리는 날 설명이 없으면 색이 숫자를 뒤집는다.

    2026-11-27 미국판: 큰 숫자 +1.6%(초록) 인데 선은 빨강이었다.
    """
    from social.script import _spark_viz
    v = _spark_viz(dict(spark=[100, 101, 99, 98, 97, 95]))
    assert v['dir'] == 'down' and '-5.0%' in v['caption']
    v2 = _spark_viz(dict(spark=[100, 101, 99, 98, 97, 108]))
    assert v2['dir'] == 'up' and '+8.0%' in v2['caption']
    assert _spark_viz(dict(spark=[]))['caption'] == '최근 60거래일 종가'


# ── 세기 낱말이 컷마다 같은가 (#34 실물) ───────────────────────────────────
def _fa(d1):
    from social.sources import regime_of
    reg, mag = regime_of(d1)
    return dict(lead=dict(name='코스피', d1=d1, close=5277), second=dict(name='코스닥', d1=-0.7),
                regime=reg, mag=mag, breadth={}, heatmap=[], intraday={},
                hilo_weekly=[('2026-11-27', 13, 367)], hilo={})


def test_cut3_does_not_call_a_11_percent_day_a_surge():
    """#34 실물: 오늘 +1.1% 인데 컷③ 이 '급등했는데도' 라고 했다.

    regime 'up' 은 +0.7%(FLAT_BAND)부터, '급등' 은 +2.0%(BIG_MOVE)부터다.
    컷① 은 같은 날을 '올랐는데' 라고 불렀다 — 한 영상이 같은 사실을 두 세기로 말했다.
    """
    from social.script import cut_hilo, cut_hook
    fa = _fa(1.1)
    assert fa['mag'] == '상승'
    assert '급등' not in cut_hilo(fa).say, cut_hilo(fa).say
    assert '올랐는데도' in cut_hilo(fa).say
    assert '올랐는데' in cut_hook(fa).say


def test_cut1_and_cut3_always_agree_on_the_strength_word():
    """어느 등락률에서도 두 컷이 같은 낱말을 쓴다."""
    from social.script import cut_hilo, cut_hook
    for d1, word in ((4.9, '급등'), (1.1, '올랐'), (0.8, '올랐')):
        fa = _fa(d1)
        h1, h3 = cut_hook(fa).say, cut_hilo(fa).say
        assert word in h1 and word in h3, f'{d1:+.1f}%: 컷①«{h1[:24]}» 컷③«{h3[:24]}»'
