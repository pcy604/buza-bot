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
def test_subtitle_lines_are_10_to_12_chars():
    """모바일 한 줄 10~12자 (2026-12-01 차니 ④).

    브라우저 자동 줄바꿈은 글상자 폭에 맞춰 18자쯤에서 끊는다 — 휴대폰에서 눈이 가로로
    길게 움직여 읽는 속도가 영상을 못 따라간다. 줄은 파이썬이 나눈다.
    """
    from social.card9 import SUB_MAX, _wrap
    for sen in ('오늘 코스피 1.1% 올랐는데, 왜 내 계좌는 파랄까요?',
                '전체 히트맵과 특징주, 실시간 수급은 프로필 링크 대시보드에서 무료입니다.',
                '외국인은 오늘 2.9조원을 샀습니다.'):
        ls = _wrap(sen)
        assert ls and all(l.strip() for l in ls)
        assert ' '.join(ls) == sen, f'글자가 바뀌었다: {ls}'
        long = [l for l in ls if len(l) > SUB_MAX]
        # 한 덩어리(숫자+동사)가 hi 를 넘는 건 허용 — 쪼개면 뜻이 흐려진다
        assert all(len(l.split()) <= 2 for l in long), f'{SUB_MAX}자를 넘는 줄: {long}'


def test_subtitle_never_splits_a_word():
    from social.card9 import _wrap
    for l in _wrap('가온전선이 15.6% 올랐습니다.'):
        assert not l.startswith(' ') and not l.endswith(' ')
    assert '가온전선이' in _wrap('가온전선이 15.6% 올랐습니다.')[0]


def test_subtitle_lines_are_balanced():
    """앞에서부터 채우면 '오늘 코스피(6자)' / '1.1% 올랐는데, 왜(12자)' 처럼 들쭉날쭉해진다."""
    from social.card9 import _wrap
    ls = _wrap('전체 히트맵과 특징주, 실시간 수급은 프로필 링크 대시보드에서 무료입니다.')
    body = ls[:-1]                              # 마지막 줄이 짧은 건 자연스럽다
    assert max(len(l) for l in body) - min(len(l) for l in body) <= 5, ls


def test_subtitle_escapes_everything():
    """줄을 나누기 **전에** escape 해야 한다 — 순서를 바꾸면 '<' 가 그대로 나간다."""
    from social.card9 import _subtitle
    h = _subtitle('a < b 1.0% 올랐습니다. <script>x</script>')
    assert '<script>' not in h and '&lt;script&gt;' in h and 'a &lt; b' in h


def test_subtitle_font_shrinks_as_lines_grow():
    """줄이 많아지면 글상자가 그림을 밀어낸다 — 줄 수에 따라 글꼴을 줄인다.

    2026-12-07 상한을 52 → 44 로 낮췄다(차니: 자막이 제목보다 커 보인다). 그래서 짧은 문장은
    상한에 걸려 평평하다 — **상한보다 긴 글**에서 줄어드는지를 본다.

    ⚠️ 2026-12-15 — 한 줄 상한을 19 → 23 으로 넓히자 같은 글이 8줄에서 6줄이 되어
      세로 한도(SUB_H)에 안 걸렸고, 이 검사가 글꼴 계산이 아니라 **표본 길이**를 재고 있었음이
      드러났다. 줄 수가 세로 한도를 넘도록 표본을 늘린다(넘겨야 글꼴이 줄어든다).
    """
    from social.card9 import SUB_H, SUB_MAX, _subtitle
    short = int(re.search(r'font-size:(\d+)px', _subtitle('짧게 한 줄.')).group(1))
    _long = _subtitle('외국인은 오늘 2.9조원을 샀습니다. 그리고 오른 종목은 81%입니다. '
                      '평균은 45%였습니다. 업종은 전선이 가장 셌고 테마는 초전도체가 '
                      '앞섰습니다. 내일은 코스피 금요일 종가를 봅니다. 신고가는 23종이었고 '
                      '신저가는 2종이었습니다. 반도체가 지수를 끌어올렸습니다.')
    assert len(re.findall('<i>', _long)) * 1.34 * short > SUB_H, '표본이 세로 한도를 안 넘는다'
    longr = int(re.search(r'font-size:(\d+)px', _long).group(1))
    assert short > longr, f'{short} vs {longr}'
    assert short <= 44, f'자막 상한이 제목(58px)에 가깝다: {short}'


def test_subtitle_css_keeps_korean_words_whole():
    from social import card9 as C9
    assert 'word-break:keep-all' in C9.CSS
    assert '.sub p i{display:block' in C9.CSS, '한 줄 = <i> 하나'


# ── ③ 화면 숫자와 보조줄이 같은가 ────────────────────────────────────────────
FA_LEAD = dict(regime='up',
               themes_full=[dict(name=f'테마{i}', ret=10 - i, n=20, up=18) for i in range(6)],
               sectors_up=[(f'업종{i}', 9 - i) for i in range(6)], sectors_dn=[],
               featured=[dict(name=f'종목{i}', ret=5 - i, tag=f'거래대금 {i + 1}위') for i in range(9)],
               gainers=[dict(name=f'급등주{i}', ret=30 - i) for i in range(7)],
               new_high_names=[dict(name=f'신고가{i}', ret=3 + i) for i in range(7)],
               sector_leads=[dict(sector=f'업종{i}', ret=9.0 - i, lead='대장주',
                                  lead_ret=15.6, n=7 + i) for i in range(6)],
               us_sectors=[], leaders=[])


def _lead_v():
    """컷④ 는 12-17 부터 '신고가 + 필터 종목' 이라 이 재료를 싣지 않는다. 그리는 쪽(`card9._leaders`)만 따로 검사한다."""
    return dict(themes=FA_LEAD['themes_full'], sectors=[(x['sector'], x['ret'], x['n']) for x in FA_LEAD['sector_leads']],
                stocks=FA_LEAD['featured'], gainers=FA_LEAD['gainers'])


def test_leaders_note_is_counted_by_the_renderer_at_every_shrink_level():
    """#31: 보조줄 '테마 3' 인데 화면엔 2. 숫자는 **그리는 곳에서만** 만든다."""
    from social.card9 import _leaders, _leaders_note, _leaders_plan
    v = _lead_v()
    LABS = (('강세 업종', 'sectors', 'chip', '강세 업종'), ('강세 테마', 'themes', 'chip', '테마'),
            ('특징주', 'stocks', 'lrow', '특징주'), ('상승 상위', 'gainers', 'chip', '상승 상위'))
    for drop in range(0, 7):
        html = _leaders(v['themes'], v['sectors'], v['stocks'], v['gainers'], drop)
        note = _leaders_note(v['themes'], v['sectors'], v['stocks'], v['gainers'], drop)
        n = _leaders_plan(v['themes'], v['sectors'], v['stocks'], v['gainers'], drop)
        for lab, key, tag, short in LABS:
            tagstr = f'<em>{lab}</em>'
            if not n[key]:
                assert tagstr not in html, f'drop={drop}: {lab} 를 안 그리기로 했는데 있다'
                continue
            body = html[html.index(tagstr) + len(tagstr):]
            ends = [body.index(f'<em>{x}</em>') for x, _, _, _ in LABS if f'<em>{x}</em>' in body]
            seg = body[:min(ends)] if ends else body
            cnt = seg.count("<span class='chip" if tag == 'chip' else "<div class='lrow'>")
            cnt -= 1 if (tag == 'chip' and '사이트에' in seg) else 0
            assert cnt == n[key], f'drop={drop} · 화면 {lab} {cnt} != 계획 {n[key]}'
            flat = note.replace('\xa0', ' ')
            assert f'{short} {cnt}' in flat, f'drop={drop} · 보조줄 «{note}» 에 {short} {cnt} 없음'


def test_leaders_shows_only_some_names_and_says_so():
    """유입 설계 — 전부 보여 주면 사이트에 올 이유가 없다(2026-12-01 차니)."""
    from social.card9 import _leaders_plan, _viz
    v = dict(_lead_v(), type='leaders')
    html = _viz(v)
    plan = _leaders_plan(v['themes'], v['sectors'], v['stocks'], v['gainers'])
    extra = len(FA_LEAD['gainers']) - plan['gainers']
    if extra > 0:
        assert f'나머지 {extra}종은 사이트에' in html
        for x in FA_LEAD['gainers'][plan['gainers']:]:
            assert x['name'] not in html, '안 보여 주기로 한 종목이 화면에 있다'


def test_site_faithful_labels_on_sectors_and_themes():
    """사이트는 '전선 7종 +10.0%' · '양자암호 12/14종 +13.4%' 로 보여 준다.

    이름만 있으면 한 종목이 끌었는지 업종 전체가 갔는지 알 수 없다 — 그게 설득력의 차이다.
    """
    from social.card9 import _leaders
    html = _leaders([dict(name='양자암호/양자컴퓨팅', ret=13.4, n=14, up=12)],
                    [('전선', 10.0, 7)], [], [dict(name='바이오비쥬', ret=30.6)])
    assert '<u>7종</u>' in html and '전선' in html
    assert '<u>12/14종</u>' in html and '양자암호' in html
    assert '바이오비쥬' in html and '상승 상위' in html


def test_overflowing_leaders_is_shrunk_not_a_build_failure():
    """#36: 컷④ 가 넘쳐 쇼츠가 통째로 옛 v2 로 떨어졌다. 재료는 덜어 낼 수 있다."""
    from social.card9 import LEAD_DROP, MAX_SHRINK, _leaders_plan
    big = ([dict(name=f'테마{i}', ret=1.0, n=10, up=9) for i in range(6)],
           [(f'업종{i}', 1.0, 5) for i in range(6)],
           [dict(name=f'종목{i}', ret=1.0, tag='거래대금 1위') for i in range(9)],
           [dict(name=f'급등{i}', ret=1.0) for i in range(9)])
    prev = sum(_leaders_plan(*big, 0).values())
    for d in range(1, MAX_SHRINK + 1):
        cur = sum(_leaders_plan(*big, d).values())
        assert cur <= prev, f'drop={d} 인데 늘었다'
        prev = cur
    assert _leaders_plan(*big, MAX_SHRINK)['sectors'] >= 1, '업종은 끝까지 남는다'
    assert LEAD_DROP[0] == 'stocks', '특징주부터 덜어 낸다(상승 상위와 겹친다)'


def test_page3_carries_sectors_and_both_movers_without_a_big_number():
    """2026-12-17 차니 — 컷③ 의 큰 숫자(상한가 N종)를 빼고 업종·상승 상위·하락 상위를 한 종목씩 더 싣는다.
    """
    from social.script import cut_hilo
    c = cut_hilo(dict(kind='kr', regime='up', limit_up=dict(up=21, down=0),
                      sectors_up=[('전선', 10.0)], sectors_dn=[('의료용품', -2.4)],
                      gainers=[dict(name='자화전자', ret=29.8)], losers=[dict(name='퓨쳐켐', ret=-15.6)],
                      flow_today={'외국인': [28857.0, '+2.9조'], '기관': [-10342.0, '-1.0조']}))
    assert c.big == '' and c.note == ''
    v = c.viz
    assert v['type'] == 'secmovers' and v['up'][0][0] == '전선' and v['dn'][0][0] == '의료용품'
    assert v['gainers'][0]['name'] == '자화전자' and v['losers'][0]['name'] == '퓨쳐켐'
    assert '외국인' not in c.say, '수급은 2페이지가 말한다(12-17)'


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
        assert c.big == {'partial': '일부만 허용', 'open': '매수 가능', 'closed': '매수 중지'}[state]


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
    return dict(kind='kr', sectors_up=[('전선', 10.0)], sectors_dn=[('의료용품', -2.4)],
                flow_today={'외국인': [28857.0, '+2.9조']}, limit_up=dict(up=21, down=0),
                date='2026-12-02', lead=dict(name='코스피', d1=d1, close=5277), second=dict(name='코스닥', d1=-0.7),
                regime=reg, mag=mag, heatmap=[], intraday={},
                breadth=dict(rate=44.0, up=440, down=560, flat=0, universe=1000),
                breadth_hist=[dict(date=f'd{i}', up=50, down=50, flat=0) for i in range(30)],
                themes_full=[], sector_leads=[], featured=[], gainers=[], new_high_names=[],
                us_sectors=[], leaders=[], plan={}, rule_checks=[],
                gate=dict(state='partial', head='부분 허용', lbl='5주선', basis='2026-11-27',
                          rows=[dict(lab='코스피', rule_ok=False, live_gap=1.9, live_on=True),
                                dict(lab='코스닥', rule_ok=True, live_gap=7.0, live_on=True)]),
                hilo_weekly=[('2026-11-27', 13, 367)],
                hilo=dict(nh=13, nl=367, nl_over_nh_weeks=7))


def test_cut2_does_not_call_a_11_percent_day_a_surge():
    """#34 실물: 오늘 +1.1% 인데 컷③ 이 '급등했는데도' 라고 했다.

    regime 'up' 은 +0.7%(FLAT_BAND)부터, '급등' 은 +2.0%(BIG_MOVE)부터다.
    컷① 은 같은 날을 '올랐는데' 라고 불렀다 — 한 영상이 같은 사실을 두 세기로 말했다.
    """
    from social.script import cut_breadth, cut_hook
    fa = _fa(1.1)
    assert fa['mag'] == '상승'
    assert '급등' not in cut_breadth(fa).say, cut_breadth(fa).say
    assert '올랐습니다' in cut_hook(fa).say and '급등' not in cut_hook(fa).say


def test_no_cut_overstates_the_day():
    """어느 컷도 그날보다 센 낱말을 쓰지 않는다(+1.1% 를 '급등' 이라 하지 않는다)."""
    from social.script import build
    for d1 in (4.9, 1.1, 0.8):
        fa = _fa(d1)
        says = ' '.join(c.say for c in build(fa, kind='kr').cuts)
        if fa['mag'] != '급등':
            assert '급등' not in says, f'{d1:+.1f}%: {says}'


# ── 한·미 판정이 그 시장 것인가 (2026-12-01) ────────────────────────────────
PLAN = dict(index={'KR': dict(last=4915.7, ma200=5173.3, lbl='5주선', date='2026-11-27'),
                   'KQ': dict(last=709.0, ma200=684.6, lbl='5주선', date='2026-11-27'),
                   'US': dict(last=7297.5, ma200=7354.3, lbl='200일선', date='2026-11-27')},
            sleeves={'KR': dict(buys=[1, 2, 3]), 'US': dict(buys=[1])},
            price_basis='2026-11-27')


def test_us_gate_judges_us_indices_not_korean_ones():
    """미국판 컷⑤ 가 "코스닥만 신규 매수가 열려 있습니다" 라고 말하고 있었다(2026-12-01)."""
    from social.sources import gate
    kr = gate(PLAN, {}, 'kr')
    us = gate(PLAN, {}, 'daily')
    assert [r['lab'] for r in kr['rows']] == ['코스피', '코스닥']
    assert [r['lab'] for r in us['rows']] == ['S&P500'], us['rows']
    assert us['lbl'] == '200일선' and kr['lbl'] == '5주선'
    assert us['head'] == '매수 중지' and kr['head'] == '부분 허용'


def test_us_rule_cut_never_names_a_korean_index():
    from social.script import cut_rule, tomorrow_point
    from social.sources import gate
    fa = dict(kind='daily', gate=gate(PLAN, {}, 'daily'), plan=PLAN,
              rule_checks=['코스피 금요일 종가가 5,058(5주선) 아래로 내려가면 중지 — 지금 여유 +1.9%'])
    c = cut_rule(fa)
    for bad in ('코스피', '코스닥'):
        assert bad not in c.say and bad not in c.note, f'미국판에 {bad}: {c.say} | {c.note}'
    assert 'S&P500' in tomorrow_point(fa)
    # 2026-12-24 — 미국은 실전 매매가 없다: 매수 판정·후보 수 대신 200일선 위치만
    for bad in ('매수', '중지', '후보'):
        assert bad not in c.say and bad not in c.note and bad not in c.big, (c.say, c.note, c.big)
    assert '200일선 아래' in c.say and '7,354' in c.note, (c.say, c.note)


def test_kr_rule_cut_uses_the_korean_check_line():
    from social.script import cut_rule
    from social.sources import gate
    fa = dict(kind='kr', gate=gate(PLAN, {}, 'kr'), plan=PLAN,
              rule_checks=['코스피 금요일 종가가 5,058(5주선) 아래로 내려가면 중지 — 지금 여유 +1.9%'])
    c = cut_rule(fa)
    assert '5,058' in c.note and '매수 후보 3종' in c.note, c.note


# ── 서사가 인과로 이어지는가 (2026-12-01 차니 ①) ───────────────────────────
def test_hook_leads_with_the_reversal_when_index_and_breadth_disagree():
    """지수와 체감이 갈린 날은 그 사실로 연다 — "코스피는 1.1% 올랐지만, 오른 종목은 44%뿐"."""
    from social.script import cut_hook
    fa = dict(kind='kr', regime='up', mag='상승', lead=dict(name='코스피', d1=1.1, close=5277),
              second=dict(name='코스닥', d1=-0.7), breadth=dict(rate=44.0), heatmap=[],
              overseas=dict(ndq=dict(d1=2.3)))
    say = cut_hook(fa).say
    # 2026-12-01 차니: '왜 내 계좌는 파랄까요?' 같은 수사는 뺀다 — 사실로 말한다.
    assert '1.1% 올랐습니다' in say and '44%뿐입니다' in say, say
    assert '파랄까요' not in say and '나스닥' not in say, say


def test_hook_uses_global_only_when_our_index_is_quiet():
    """급등일에도 나스닥으로 열면 장세별 문장이 전부 같아진다."""
    from social.script import cut_hook
    base = dict(kind='kr', regime='up', mag='급등', lead=dict(name='코스피', d1=4.9, close=5155),
                second={}, breadth=dict(rate=81.0), heatmap=[], overseas=dict(ndq=dict(d1=2.3)))
    assert '나스닥' not in cut_hook(base).say
    quiet = dict(base, regime='flat', mag='보합', lead=dict(name='코스피', d1=0.2, close=5155),
                 breadth=dict(rate=52.0))
    say = cut_hook(quiet).say
    assert '나스닥' in say and ('보합' in say or '제자리' in say), say


def test_breadth_cut_matches_its_capture_topic():
    """컷② 의 화면은 **상승 종목 비율 + 주간 신고가·신저가**다 — 말도 같은 주제여야 한다.

    2026-12-02 까지 화면은 신고가인데 말은 수급이었다(차니 ②).
    """
    from social.script import cut_breadth
    bh = [dict(date=f'd{i}', up=50, down=50, flat=0) for i in range(30)]       # 평균 50%
    fa = dict(kind='kr', regime='up', breadth=dict(rate=44.0, up=440, down=560,
                                                   flat=0, universe=1000),
              breadth_hist=bh, hilo_weekly=[('2026-11-27', 13, 367)],
              hilo=dict(nh=13, nl=367, nl_over_nh_weeks=7),
              flow_today={'외국인': [28857.0, '+2.9조']})
    c = cut_breadth(fa)
    assert '44%' in c.say and '아래' in c.say, c.say
    assert '신저가' in c.say and '367' in c.say, c.say
    assert '외국인' not in c.say, '수급은 컷③ 이 말한다'
    strong = cut_breadth(dict(fa, breadth=dict(rate=81.0, up=810, down=190, flat=0,
                                               universe=1000)))
    assert '위' in strong.say, strong.say


def test_page4_names_a_real_new_high_stock_first():
    """업종 이름이 아니라 **종목**이 첫 문장 — 내일 찾아볼 것이 생겨야 한다. 12-17 부터 이 컷의 종목은 52주 신고가다."""
    from social.script import cut_leaders
    c = cut_leaders(dict(regime='up', sectors_up=[('전선', 10.0)], sectors_dn=[],
                         new_high_names=[dict(name='가온전선', ret=15.6)], new_high_n=13, live=dict(avg_ret_pct=9.6, asof='2026-12-08', sleeves=dict(KR=dict(positions=[dict(name='엑스게이트', ret_pct=26.7)])))))
    assert c.say.startswith('가온전선') and '15.6%' in c.say and '9.6% 수익' in c.say, c.say


def test_page4_counts_all_new_highs_not_just_the_names_it_received():
    """이름은 6개까지만 받는다. 12-22 에 13종인데 화면 제목이 '52주 신고가 6종' 이 될 뻔했다."""
    from social.card9 import _newhigh
    from social.script import cut_leaders
    nh = [dict(name=f'종목{i}', ret=1.0) for i in range(6)]
    c = cut_leaders(dict(regime='up', sectors_up=[('전선', 1.0)], sectors_dn=[], new_high_names=nh, new_high_n=13))
    assert '52주 신고가 13종' in _newhigh(c.viz)


def test_page4_says_a_loss_is_a_loss_and_never_zero_new_highs_on_screen():
    """부호를 떼고 '필터 평균은 5.0%입니다' 라고 하면 손실이 수익으로 들린다. 자료가 없는 날 '0종입니다. 화면에 있습니다' 도 거짓이다."""
    from social import script as SC
    base = dict(regime='up', sectors_up=[('전선', 1.0)], sectors_dn=[], live=dict(avg_ret_pct=9.6, asof='2026-12-08', sleeves=dict(KR=dict(positions=[dict(name='엑스게이트', ret_pct=26.7)]))))
    base['live']['avg_ret_pct'] = -5.0
    c = SC.cut_leaders(dict(base, new_high_names=[dict(name='가온전선', ret=15.6)]))
    assert '5.0% 손실' in c.say, c.say
    only = SC.cut_leaders(dict(base, new_high_names=[]))
    assert '내렸습니다' in only.say and '0종' not in only.say and len(only.say) >= SC.MIN_CH, only.say
    assert SC.cut_leaders(dict(base, new_high_names=[], live={})) is None, '보여 줄 것이 없으면 컷을 만들지 않는다'


# ── 읽을 수 없는 이름이 대본을 죽이지 않는가 (#35) ──────────────────────────
def test_unreadable_name_is_dropped_from_speech_not_the_whole_script():
    """#35: 읽을 수 없는 이름 하나로 음성 린트가 걸려 쇼츠가 옛 v2(150초·6컷)로 떨어졌다. 이름은 화면에 남고 음성에서만 빠진다."""
    from social import speech as SP
    from social.script import cut_leaders
    c = cut_leaders(dict(regime='up', sectors_up=[('전력기기', 8.3)], sectors_dn=[],
                         new_high_names=[dict(name='XYZ Corp', ret=8.1)], new_high_n=9))
    assert SP.lint(c.spoken) == [], c.spoken
    assert 'XYZ' not in c.say and '9종' in c.say
    assert 'XYZ Corp' in str(c.viz), '화면에서까지 빼면 안 된다'


def test_common_korean_tickers_with_english_names_are_speakable():
    """'LS ELECTRIC'·'POSCO홀딩스' 같은 흔한 이름은 사전에 있어야 한다 — 매번 빠지면 손해다."""
    from social import speech as SP
    for n in ('LS ELECTRIC', 'POSCO홀딩스', 'SK스퀘어', 'NAVER', 'HMM', 'KT&G', 'CJ제일제당'):
        assert SP.readable(n), f'{n} → {SP.read(n)}'


def test_leaders_cut_passes_speech_lint_with_that_days_real_name():
    from social import speech as SP
    from social.script import cut_leaders
    c = cut_leaders(dict(regime='up', sectors_up=[('전력기기', 8.3)], sectors_dn=[],
                         new_high_names=[dict(name='LS ELECTRIC', ret=8.1)]))
    assert 'LS ELECTRIC' in c.say and SP.lint(c.spoken) == [], (c.say, SP.lint(c.spoken))


def test_v3_failure_is_an_error_not_a_quiet_downgrade():
    """v2·v1 은 다른 상품이다(가로 캡처 · 150초 · 6컷). 조용히 떨어지면 아무도 모른다."""
    src = (ROOT / 'social/auto.py').read_text(encoding='utf-8')
    i = src.index('쇼츠 v3 실패')
    assert '::error::' in src[max(0, i - 200):i + 80], '경고 수준이 너무 낮다'


def test_sectors_survive_every_drop_level():
    """업종은 사이트 종합 탭의 중심이다 — 어떤 단계에서도 남아야 한다."""
    from social.card9 import LEAD_N, MAX_SHRINK, _leaders_plan
    full = _leaders_plan([dict(name=f'T{i}', ret=1.0, n=9, up=8) for i in range(6)],
                         [(f'S{i}', 1.0, 4) for i in range(6)],
                         [dict(name=f'X{i}', ret=1.0, tag='1위') for i in range(9)],
                         [dict(name=f'G{i}', ret=1.0) for i in range(9)])
    assert full['sectors'] == LEAD_N['sectors']
    for d in range(MAX_SHRINK + 1):
        assert _leaders_plan([], [('S0', 1.0, 4)], [], [], d)['sectors'] == 1


# ── 그림은 사이트 캡처가 원칙 (2026-12-01 차니) ─────────────────────────────
def test_every_cut_has_a_site_capture_mapped():
    """쇼츠가 사이트 화면을 **다시 그리지 않고** 가져다 쓰는가.

    2026-11-30 첫 지적은 "가로 캡처를 9:16 에 우겨넣어 글자가 작다" 였는데, 거기서
    '처음부터 다시 그리자' 로 간 것이 모든 사달의 뿌리였다. 옳은 답은 **폰 폭으로 캡처**다.
    """
    from social import shot as SH
    from social.shots import CUT_SHOT
    from social.script import build
    import os
    os.environ.setdefault('SCREENER_DIR', '../stock-dashboard')
    keys = [c.key for c in build(kind='kr').cuts]
    # `hook` 은 히트맵을 쓰므로 'heat' 로 들어 있고, `rule` 은 2026-12-15 부터 **우리가 그린다**
    #   (아래 test_the_rule_cut_is_drawn_not_captured 가 그 결정을 지킨다).
    for k in keys:
        assert k in CUT_SHOT or k in ('hook','rule','breadth','hilo','leaders'), f'컷 {k} 매핑 없음'
    from social.shots import DUO
    known = set(SH.CARDS) | set(SH.REGIONS) | set(SH.REGION_TEXT) | set(SH.REGION_CLIP) | {'ix_duo'}
    for cut, (shot_keys, cap) in CUT_SHOT.items():
        for sk in shot_keys:
            assert sk in known, f'{cut} → {sk} 는 shot.py 에 없는 키다'
        assert cap and not cap.startswith('사이트'), f'{cut} 캡션: {cap}'
    for sk in DUO:
        assert sk in SH.REGION_TEXT, f'{sk} 를 찍을 자리가 없다'


def test_capture_replaces_the_drawn_viz_and_keeps_it_as_fallback():
    from social.shots import apply
    cuts = [dict(key='hook', viz=dict(type='heat', rows=[])),
            dict(key='hilo', viz=dict(type='hilo', rows=[]))]
    n = apply(cuts, {'heat': '/tmp/a.png'})
    assert n == 1
    assert cuts[0]['viz'] == dict(type='shot', path='/tmp/a.png', caption='업종 히트맵')
    assert cuts[0]['viz_drawn']['type'] == 'heat', '직접 그린 그림은 되돌아갈 자리로 남겨 둔다'
    assert cuts[1]['viz']['type'] == 'hilo', '캡처가 없는 컷은 그대로 직접 그린다'


def test_missing_capture_does_not_stop_the_build(monkeypatch, tmp_path, capsys):
    """사이트에 못 닿아도 영상은 나간다 — 발행이 멈추는 것보다 낫다."""
    from social import shots as S
    monkeypatch.delenv('SHORTS_NOSHOT', raising=False)
    monkeypatch.setattr(S, 'shot', None, raising=False)
    import sys
    import types
    bad = types.ModuleType('social.shot')
    bad.shot_cards = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('사이트에 못 닿는다'))
    monkeypatch.setitem(sys.modules, 'social.shot', bad)
    # ⚠️ 2026-12-14 — sys.modules 만 바꾸면 **이 파일 전체를 돌릴 때는 안 먹는다.**
    #   `from . import shot` 은 먼저 패키지 속성(`social.shot`)을 보고, 앞선 테스트가
    #   이미 진짜 모듈을 임포트해 뒀으면 그걸 집어 온다. 그래서 이 테스트는 혼자 돌리면
    #   통과하고 파일째 돌리면 깨져 있었다(실제로 깨진 채였다 — 단독 실행만 보고 있었다).
    import social as _pkg
    monkeypatch.setattr(_pkg, 'shot', bad, raising=False)
    assert S.grab(['hook', 'hilo'], tmp_path) == {}
    assert '::warning::' in capsys.readouterr().out


def test_capture_image_is_shown_whole_within_its_slot():
    """폭은 꽉 쓰고 세로는 자리를 넘지 않는다. 자르기는 이미지 단계에서 이미 끝났다."""
    from social import card9 as C9
    assert '.shot img{width:100%%;max-height:100%%' in C9.CSS
    html = C9._viz(dict(type='shot', path='/tmp/x.png', caption='업종 히트맵'))
    assert '/tmp/x.png' in html
    # 2026-12-02 차니: 회색 '사이트 · …' 캡션은 화면에서 뺀다 — 자리만 먹는다
    assert 'vcap' not in html and '업종 히트맵' not in html


# ── 어떤 날이 와도 대본이 린트를 통과하는가 (2026-12-01 #41) ────────────────
#   #41: 새로 쓴 훅 문장이 **내 린트에 걸려** 쇼츠가 통째로 옛 v2(45초·6컷·기계음)로 떨어졌다.
#   내 컨테이너 데이터(11-30: +4.9% · 상승 81%)로는 그 분기가 생성조차 안 됐다 —
#   **한 가지 데이터만 보고 푸시한 것**이 이 세션에서 네 번째다. 이제 분기를 전부 돌린다.
DAYS = [
    ('반전·지수↑체감↓', 1.1, 44.0, 2.3),      # #41 이 걸린 날
    ('반전·지수↓체감↑', -1.2, 62.0, -0.4),
    ('급등·체감일치', 4.9, 81.0, 2.3),
    ('급락·체감일치', -4.4, 18.0, -3.1),
    ('보합·글로벌', 0.2, 52.0, 2.3),
    ('보합·조용', 0.2, 51.0, 0.1),
    ('상승·체감일치', 1.4, 63.0, 0.5),
]


def _day(d1, rate, ndq):
    """그날 하루치 facts — 훅 분기를 가르는 값만 바꾼다."""
    from social.sources import regime_of
    reg, mag = regime_of(d1)
    bh = [dict(date=f'd{i}', up=50, down=50, flat=0) for i in range(30)]
    return dict(
        kind='kr', date='2026-12-01', regime=reg, mag=mag,
        lead=dict(name='코스피', d1=d1, close=5277), second=dict(name='코스닥', d1=d1 * .6, close=735),
        breadth=dict(rate=rate, up=int(rate * 12), down=1200 - int(rate * 12), flat=0,
                     universe=1200, turnover='21.0조'),
        breadth_hist=bh, heatmap=[], overseas=dict(ndq=dict(d1=ndq)), intraday={},
        flow_today={'외국인': [28857.0, '+2.9조'], '기관': [-10342.0, '-1.0조']},
        limit_up=dict(up=21, down=0),
        hilo_weekly=[('2026-11-20', 10, 50), ('2026-11-27', 13, 367)],
        hilo=dict(nh=13, nl=367, nl_over_nh_weeks=7),
        sectors_up=[('전선', 10.0), ('전자부품', 9.0), ('전력기기', 8.3)],
        sectors_dn=[('의료용품', -2.4), ('여행사', -1.8)],
        sector_leads=[dict(sector='전선', ret=10.0, lead='가온전선', lead_ret=15.6, n=7)],
        themes_full=[dict(name='양자암호/양자컴퓨팅', ret=13.4, n=14, up=12)],
        featured=[dict(name='SK하이닉스', ret=8.2, tag='거래대금 1위')],
        gainers=[dict(name='바이오비쥬', ret=30.6), dict(name='범한퓨얼셀', ret=30.0)],
        new_high_names=[dict(name='지씨지놈', ret=4.1)], new_high_n=5, us_sectors=[], leaders=[], plan={},
        rule_checks=['코스피 금요일 종가가 5,058(5주선) 아래로 내려가면 중지 — 지금 여유 +1.9%'],
        gate=dict(state='partial', head='부분 허용', lbl='5주선', basis='2026-11-27',
                  rows=[dict(lab='코스피', rule_ok=False, live_gap=1.9, live_on=True, last=4915.7),
                        dict(lab='코스닥', rule_ok=True, live_gap=7.0, live_on=True, last=709.0)]),
        xcheck=[])


@pytest.mark.parametrize('name,d1,rate,ndq', DAYS)
def test_script_passes_lint_on_every_kind_of_day(name, d1, rate, ndq):
    """어느 날이 와도 **대본 린트를 통과**해야 한다 — 걸리면 영상이 안 나간다."""
    from social.script import build, lint
    s = build(_day(d1, rate, ndq), kind='kr')
    bad = lint(s)
    assert bad == [], f'{name}: ' + ' | '.join(bad)
    assert len(s.cuts) == 5, f'{name}: 컷 {len(s.cuts)}개'


@pytest.mark.parametrize('name,d1,rate,ndq', DAYS)
def test_second_index_is_never_dropped(name, d1, rate, ndq):
    """컷① 이 '오늘의 시장' 인데 한 지수만 나오면 반쪽이다(차니: "코스닥은 왜 언급 없는데?").

    말로 하든 화면에 띄우든 **어디엔가는 있어야 한다** — 훅 한 컷은 50자뿐이라
    반전이 있는 날에는 둘째 지수가 자막에서 밀린다. 그래서 큰 숫자를 둘 나란히 띄운다.
    """
    from social.script import build
    c = build(_day(d1, rate, ndq), kind='kr').cuts[0]
    where = f'{c.say} | duo={c.duo}'
    assert '코스닥' in c.say or '코스닥' in str(c.duo or ''), f'{name}: {where}'
    assert '파랄까요' not in c.say and '빨갈까요' not in c.say, f'{name}: {c.say}'


def test_build_does_not_crash_when_a_cut_is_missing():
    """`cut_flow` 를 부르는 죽은 줄이 남아 있었다(efe0364 에서 함수만 지워졌다).

    컷이 하나라도 빠지는 날이면 NameError 로 영상이 통째로 안 나간다 — 2026-12-01 까지 잠복.
    """
    from social.script import build, lint
    fa = _day(1.1, 44.0, 0.1)
    fa['hilo_weekly'], fa['hilo'] = [], {}            # 컷③ 이 빠지는 판
    s = build(fa, kind='kr')
    assert 4 <= len(s.cuts) <= 5 and lint(s) == [], (len(s.cuts), lint(s))


def test_v2_fallback_is_off_by_default():
    """#41: v3 가 린트에 걸리자 **옛 v2(45초·6컷·기계음)** 가 조용히 발송됐다.

    v2 는 다른 상품이다 — 보내느니 안 보내는 게 낫다. 정말 필요하면 SHORTS_FALLBACK=1.
    """
    src = (ROOT / 'social/auto.py').read_text(encoding='utf-8')
    i = src.index('쇼츠 v3 실패')
    seg = src[i:i + 700]
    assert "os.environ.get('SHORTS_FALLBACK')" in seg and 'raise' in seg, seg[:300]


def test_capture_cuts_do_not_repeat_the_number_in_a_hero():
    """캡처 안에 이미 그 숫자가 있다 — 헤더가 자리를 먹으면 캡처가 폭의 1/3로 쪼그라든다.

    2026-12-01 실측: 큰 숫자를 그대로 두니 1290px 캡처가 333px 로 들어갔다.
    컷①만 예외 — 차니 요청대로 코스피·코스닥을 위에 나란히 두고 그 밑에 히트맵을 깐다.
    """
    from social import card9 as C9
    shot = dict(type='shot', path='/tmp/x.png', caption='사이트 · 오늘의 시장')
    h2 = C9.html(dict(key='breadth', title='시장 폭', say='짧은 자막.', big='81%',
                      big_label='1,258종목 중', viz=shot), 2, 5, '2026-12-01')
    assert "class='num" not in h2 and '81%' not in h2, '캡처 컷에 큰 숫자가 또 있다'
    assert "class='shot" in h2 and 'body class="shot' in h2
    # 2026-12-02: 컷① 도 캡처에 코스피·코스닥 **차트 카드**가 들어가므로 헤더가 없다.
    h1 = C9.html(dict(key='hook', title='오늘의 시장', say='짧은 자막.', big='+1.1%',
                      big_label='코스피 5,277', duo=dict(lab='코스닥', big='+0.7%', sub='735'),
                      viz=shot), 1, 5, '2026-12-01')
    assert "class='num" not in h1, '캡처에 이미 지수 카드가 있다 — 헤더가 또 있으면 히트맵이 작아진다'


def test_tall_capture_is_cropped_so_it_can_fill_the_width(tmp_path):
    """세로로 긴 캡처가 높이에 맞춰 **폭의 60%**만 쓰고 있었다 (2026-12-01 #42·#43).

    CSS 로 자르지 않고 **이미지를 직접 자른다** — 그래야 잘린 양을 코드가 안다.
    """
    from PIL import Image
    from social.card9 import SHOT_CROP, SHOT_H, SHOT_W, _shot_fit

    def after(w, h):
        f = tmp_path / f'{w}x{h}.png'
        Image.new('RGB', (w, h), 'white').save(f)
        with Image.open(_shot_fit(f)) as im:
            return im.size

    assert after(1290, 1000) == (1290, 1000), '비율이 맞으면 건드리지 않는다'
    tall = int(1290 * SHOT_H / SHOT_W) + 400        # 자리보다 확실히 긴 것
    w, h = after(1290, tall)
    assert h < tall, '세로로 긴 것은 잘라서 카드에 맞춘다'
    assert h >= tall * (1 - SHOT_CROP) - 1, f'{1 - h / tall:.0%} 나 잘랐다'
    assert 0 < SHOT_CROP < 0.5 and SHOT_W > 0 and SHOT_H > 0


def test_everything_is_captured_at_phone_width():
    """#48 실물 — 넓게(700px) 찍은 세 컷이 **전부** 깨졌다.

    570px 을 넘으면 `.hm-two` 와 `st.columns` 가 2열이 된다. 그래서
      ① 글자 사이를 자르는 클립이 높이 2px 로 무너져 2페이지가 백지로 나갔고
      ② 2×2 격자가 1.5:1 이 되어 9:16 그림 자리의 절반이 비었다.
    폰 폭이면 카드가 세로로 접혀 쌓기만 하면 비율이 맞는다.
    """
    from social.shots import CUT_SHOT, WIDE
    assert not WIDE, f'폰 폭이 아닌 캡처가 남아 있다: {WIDE}'
    assert 'heatmap' in CUT_SHOT['heat'][0]


def test_flat_clips_are_rejected_rather_than_shipped():
    """#48 2페이지가 백지였던 직접 원인 — 위/아래 글자가 2열로 나란히 놓여 높이 2px."""
    import inspect
    from social import shot as SH
    src = inspect.getsource(SH._clip_between)
    assert 'width * 0.12' in src and 'raise' in src, '납작한 구역을 걸러내지 않는다'


def test_capture_is_cropped_by_a_known_amount_not_by_css(tmp_path):
    """#43 실물: CSS object-fit:cover 로 잘랐더니 **얼마나 잘리는지 코드가 몰랐다.**

    슬롯 높이를 900 으로 어림잡았는데 실제는 700 이어서 24%인 줄 알았던 것이 39% 잘렸고,
    금융·에너지·소비재가 이름만 남았다. 이미지를 직접 자르면 잘린 양이 보장된다.
    """
    from PIL import Image
    from social.card9 import SHOT_CROP, _shot_fit
    for h in (1700, 2600, 4000):
        f = tmp_path / f'{h}.png'
        Image.new('RGB', (1290, h), 'white').save(f)
        with Image.open(_shot_fit(f)) as im:
            kept = im.size[1]
        assert kept >= h * (1 - SHOT_CROP) - 1, f'{h}px 짜리를 {1 - kept / h:.0%} 나 잘랐다'
    # 이미 비율이 맞으면 건드리지 않는다
    f = tmp_path / 'ok.png'
    Image.new('RGB', (1290, 1000), 'white').save(f)
    assert _shot_fit(f) == f


def test_capture_fills_the_card_width():
    """카드 폭을 못 쓰면 글자가 작아진다 — 이 제품이 처음 지적받은 바로 그 문제다."""
    from social import card9 as C9
    assert '.shot img{width:100%%' in C9.CSS, '캡처가 폭을 꽉 쓰지 않는다'


def test_multiple_captures_are_merged_into_one_image(tmp_path):
    """#45 실물: CSS 로 쌓았더니 object-fit 레터박스 때문에 폭의 70%만 썼다.

    미리 한 장으로 합치면 자르기(`_shot_fit`)와 `width:100%` 가 그대로 듣는다.
    """
    from PIL import Image
    from social.shots import _stack
    a, b = tmp_path / 'a.png', tmp_path / 'b.png'
    Image.new('RGB', (1600, 400), 'white').save(a)
    Image.new('RGB', (1200, 900), 'white').save(b)
    out = _stack(tmp_path, 'k', [str(a), str(b)])
    with Image.open(out) as im:
        w, h = im.size
    assert w == 1600, '폭은 가장 넓은 쪽에 맞춘다'
    assert h > 400 + 900 * 1600 / 1200 - 5, '두 장이 다 들어가야 한다'
    assert _stack(tmp_path, 'k', [str(a)]) == str(a), '한 장이면 그대로 쓴다'
    assert _stack(tmp_path, 'k', []) is None


def test_the_index_chips_are_drawn_not_captured():
    """2026-12-05 — 사이트 지수 카드를 **캡처해 줄이면 숫자가 20px** 이 돼 못 읽는다.

    같은 숫자·같은 색으로 card9 가 직접 그린다. 덕분에 ① 제목 줄 높이를 고정할 수 있고
    ② 캡처 2장(약 8초)이 줄고 ③ 한·미 지수 키를 따로 관리할 필요가 없다.
    """
    from social.shots import ALWAYS, CUT_SHOT, apply
    assert CUT_SHOT['heat'][0] == ('heatmap',), CUT_SHOT['heat'][0]
    assert ALWAYS == (), '지수 카드를 아직 찍고 있다'
    cuts = [dict(key='hook', viz={})]
    apply(cuts, {'heat': '/tmp/h.png'})
    assert cuts[0]['viz']['path'] == '/tmp/h.png' and 'ixbar' not in cuts[0]


def test_page2_is_breadth_then_weekly_highs_of_the_chosen_market():
    """차니 ②: 2페이지 위에 상승 종목 비율, 아래에 주간 52주 신고가·신저가.

    2026-12-07 — 사이트가 **고른 시장 하나만** 그리게 바뀌어(`_hilo_chart(kr)`) 주간 52주는
    시장 구분 없이 한 키(`week52`)로 통한다. 상승 비율만 시장별 키가 남는다.
    """
    from social.shots import CUT_SHOT, _for_mkt
    # 2026-12-18 — 2페이지는 직접 그린다. 캡처가 덮으면 옛 막대 차트로 나간다.
    assert 'breadth' not in CUT_SHOT and 'hilo' not in CUT_SHOT and 'leaders' not in CUT_SHOT


def test_every_cut_stacks_site_cards_until_the_frame_is_full():
    """차니 3-2 "캡쳐본이 너무 작아 화면에 꽉 채워줘" — #48 은 높이의 30~50%가 비었다.

    장수를 고정하면 카드 높이가 그날 내용에 따라 달라져 어떤 날은 넘치고 어떤 날은 빈다.
    `_stack` 이 **그림 자리가 찰 때까지** 담는지, 실측에 가까운 크기로 확인한다.
    """
    from PIL import Image
    from social import shots as S
    import tempfile
    from pathlib import Path
    d = Path(tempfile.mkdtemp())

    def mk(n, h, w=1290):
        f = d / f'{n}.png'
        Image.new('RGB', (w, h), 'white').save(f)
        return str(f)

    # 폰 폭 카드 높이는 그날 내용에 따라 움직인다 — 짧은 날과 긴 날을 둘 다 본다
    for scale in (0.75, 1.0, 1.35):
        cases = {
            'breadth': [mk('t', int(560 * scale)), mk('w', int(640 * scale)),
                        mk('n', int(560 * scale)), mk('m', int(520 * scale))],
            'hilo':    [mk('f', int(520 * scale)), mk('s', int(620 * scale)),
                        mk('k', int(600 * scale)), mk('j', int(520 * scale))],
            'leaders': [mk('h', int(700 * scale)), mk('b', int(560 * scale)),
                        mk('c', int(560 * scale)), mk('d', int(560 * scale))],
        }
        for k, ps in cases.items():
            with Image.open(S._stack(d, k, ps)) as im:
                r = im.height / im.width
            fill = min(1.0, r / S.TARGET)       # 세로를 얼마나 쓰나
            crop = max(0.0, 1 - S.TARGET / r)   # 아래가 얼마나 잘리나
            assert fill >= 0.85, f'{k}(x{scale}) 가 그림 자리의 {fill:.0%} 만 쓴다'
            assert crop <= S.CROP_OK + 0.01, f'{k}(x{scale}) 아래가 {crop:.0%} 잘린다'


def test_a_card_is_never_shrunk_below_readable():
    """#50 실물: 맨 위 '강세 테마' 가 0.54배로 줄어 **엄지손톱**이 됐다.

    읽을 수 없는 카드는 없는 것만 못하다 — 더 줄여야 하면 한 장 덜 담아야 한다.
    맨 위 카드가 유난히 긴 날(테마가 많은 날)을 재현한다.
    """
    from PIL import Image
    from social import shots as S
    import tempfile
    from pathlib import Path
    d = Path(tempfile.mkdtemp())

    def mk(n, h):
        f = d / f'{n}.png'
        Image.new('RGB', (1290, h), 'white').save(f)
        return str(f)

    ps = [mk('theme', 1400), mk('bigcap', 560), mk('featured', 560), mk('nh', 560)]
    with Image.open(S._stack(d, 'leaders', ps)) as im:
        w, h = im.size
    # 맨 위 카드가 얼마나 줄었는지는 합성물의 흰 여백으로 되짚지 않고, 규칙 자체를 본다
    assert S.LEAD_MIN_DEF >= 0.7, f'맨 위를 {S.LEAD_MIN_DEF:.2f} 배까지 줄이면 글자를 못 읽는다'
    assert 0.85 <= (h / w) / S.TARGET <= 1.12, f'비율 {h / w:.2f} (자리 {S.TARGET:.2f})'


def test_subtitle_box_is_pushed_to_the_bottom():
    """차니 ⑤: 자막 상자를 최대한 아래로 — 그림이 쓸 공간이 그만큼 늘어난다."""
    from social import card9 as C9
    # 2026-12-02 차니 2 — 바닥에서 13%(쇼츠 UI 자리)를 비우고, 자막 자리를 **고정 높이**로.
    assert '.foot{flex:0 0 %(foot)dpx;margin-top:auto' in C9.CSS
    assert C9.BOTTOM_SAFE / C9.H >= 0.12, '하단 안전영역이 12% 미만 — 쇼츠 UI 에 자막이 가린다'


def test_stacked_hero_image_does_not_crowd_out_the_main_one(tmp_path):
    """#46 실물: 지수 카드가 세로를 먹어 **히트맵이 62%만** 보였다.

    위에 오는 것은 ① 차트까지만 쓰고(DUO_KEEP) ② 조금 좁게 둔다(LEAD_MAX).
    둘 다 '주인공은 히트맵' 이라는 차니의 1순위를 지키려는 장치다.
    """
    from PIL import Image
    from social.card9 import _shot_fit
    from social.shots import DUO_KEEP, LEAD_MAX, _duo, _stack
    assert 0.5 < DUO_KEEP < 0.85 and 0.7 <= LEAD_MAX['heat'] < 1.0
    for k in ('ix_kr', 'ix_kq'):
        Image.new('RGB', (760, 760), 'white').save(tmp_path / f'{k}.png')
    Image.new('RGB', (1520, 1250), 'white').save(tmp_path / 'heat.png')
    duo = _duo(tmp_path, {'ix_kr': str(tmp_path / 'ix_kr.png'),
                          'ix_kq': str(tmp_path / 'ix_kq.png')})
    with Image.open(duo) as im:
        dw, dh = im.size
    assert dh < 760 * 0.9, '지수 카드는 차트까지만 쓴다(5일·1개월·고점 줄은 뺀다)'
    st = _stack(tmp_path, 'heat', [duo, str(tmp_path / 'heat.png')])
    with Image.open(st) as im:
        sw, sh = im.size
    with Image.open(_shot_fit(st)) as im:
        fh = im.size[1]
    head = int(dh * sw * LEAD_MAX['heat'] / dw) + int(sw * 0.018)
    shown = (fh - head) / (1250 * sw / 1520)
    assert shown >= 0.75, f'히트맵이 {shown:.0%} 밖에 안 보인다'


def test_card_crops_land_between_lines_not_through_them(tmp_path):
    """비율만 믿고 자르면 **숫자가 반으로 잘린다** (2026-12-02 실측: 규칙 카드 521px).

    '확정 코스피 4,915.70' 의 아랫부분만 보이는 화면은 없느니만 못하다.
    글줄 사이의 **연속된 빈 띠**로 당겨 자른다.
    """
    from PIL import Image, ImageDraw, ImageFont
    from social import shots as S
    try:
        f = ImageFont.truetype('/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf', 44)
    except OSError:
        import pytest as _p
        _p.skip('나눔폰트 없음')
    im = Image.new('RGB', (1290, 1170), 'white')
    dr = ImageDraw.Draw(im)
    lines = [(40 + 95 * i, 40 + 95 * i + 50) for i in range(12)]
    for top, _ in lines:
        dr.text((40, top), '확정 코스피 4,915.70 · 5주선 5,173.30', font=f, fill='#111111')
    src = tmp_path / 'rule.png'
    im.save(src)
    for frac in (0.3, 0.46, 0.6, 0.75):
        cut = Image.open(S._keep(str(src), frac)).height
        assert not any(t < cut < b for t, b in lines), f'frac={frac} 에서 글자 한가운데({cut}px)를 잘랐다'
        assert abs(cut - 1170 * frac) <= 1170 * 0.13, f'frac={frac} 목표에서 너무 멀다: {cut}'


def test_the_us_version_does_not_show_korean_charts():
    """#53 실물 — **미국판 2페이지에 '한국 상승 종목 비율' 차트가 들어갔다.**

    종합 탭에는 한·미 카드가 나란히 있어서, 캡처 키를 한국으로 고정해 둔 탓이다.
    한·미 구성이 같아야 한다는 건 '같은 나라 그림을 쓴다'는 뜻이 아니다.
    """
    from social import shots as S
    from social import shot as SH
    assert 'breadth' not in S.CUT_SHOT  # 2026-12-18 직접 그리기
    assert SH.REGION_TEXT['trend_us'][1].startswith('미국')
    assert SH.REGION_TEXT['trend_kr'][1].startswith('한국')
    # 미국판도 컷은 그대로 5개여야 한다 — 그림이 빠져도 직접 그린 그림으로 채운다
    for k in S.CUT_SHOT:
        assert S._for_mkt(S.CUT_SHOT[k][0], 'US'), f'{k}: 미국판에 쓸 캡처가 하나도 없다'


def test_the_voice_takes_its_numbers_from_the_screen_when_the_facts_are_empty():
    """#56 실물 — 컷③ 음성이 "오늘 돈이 몰린 업종이 뚜렷했습니다" 라는 **군말**로 나갔다.

    화면에는 '코스피 외국인 +7,828억' 이 또렷한데 재료(flow_today)가 비어 있었다.
    쇼츠의 그림이 사이트 화면 그 자체이므로, 말도 그 화면에서 읽어 오면 군말이 사라진다.
    """
    from social import script as SC
    from social import shots as S
    #   12-17 차니 — 업종이 있는 날은 업종이 주어다(수급은 2페이지 그림). 수급은 업종이 비었을 때의 주 문장이다.
    base = dict(kind='kr', regime='up', flow_today={}, sectors_up=[], sectors_dn=[],
                themes_full=[], gainers=[], limit_up={}, hilo_weekly=[], us_sectors=[])
    assert SC.cut_hilo(base) is None, '이 테스트의 전제가 깨졌다'
    fixed = S.reconcile(base, {'flow_fgn': ('외국인', 7828.0)})
    say = SC.cut_hilo(fixed).say
    assert '7,828억' in say and say.startswith('외국인'), say
    # 조 단위도 사람이 쓰는 대로
    big = S.reconcile(base, {'flow_fgn': ('외국인', 29000.0)})
    assert '2.9조' in SC.cut_hilo(big).say
    #   ⚠️ 2026-12-16 — 여기엔 '재료에 이미 있으면 덮지 않는다' 가 적혀 있었다. 12-15 실물이
    #   그 규칙을 뒤집었다: 카드에 '외국인 -2.7조' 가 큼직하게 찍힌 채로 음성은 "2.8조원을
    #   팔았습니다" 라고 말했다(둘 다 12-15·코스피+코스닥인데 원천이 달라 끝자리가 갈렸다).
    #   보는 사람에게 0.1조 차이는 '둘 중 하나는 틀렸다' 는 신호다. 업종·테마가 이미 그렇듯
    #   **화면이 정본**이다 — 빈 칸 메우기가 아니라 덮어쓰기.
    had = dict(base, flow_today={'외국인': [100.0, '+100억']})
    assert '9,999억' in SC.cut_hilo(S.reconcile(had, {'flow_fgn': ('외국인', 9999.0)})).say


# 카드(hm-box h5)가 아니라 구역·클립으로 잡는 캡처 키 — CARDS 에 없는 게 정상이다
_NONCARD = {'heatmap', 'trend_kr', 'trend_us', 'week52', 'rule', 'global',
            'ix_kr', 'ix_kq', 'ix_sp', 'ix_nq'}


def test_no_card_is_shown_twice_in_one_video():
    """#66 실물 — 미국판에서 '52주 신고가' 가 컷④와 컷⑤에 **둘 다** 들어갔다.

    후보가 적은 판(미국)에서는 예비 카드가 겹친다. 같은 카드를 두 번 보여 주면
    '사이트에 더 있다'는 말이 거짓말처럼 보인다.
    """
    import inspect
    from social import shots as S
    src = inspect.getsource(S.grab)
    assert 'used' in src and 'CUT_ORDER' in src, '겹침을 막는 장치가 없다'
    # 미국판은 '수급' 이라는 제목으로 절대 찾지 않는다 — 그러면 한국 장마감 요약 카드가 걸려
    #   미국판 컷③에 한국 지수 글이 들어간다(2026-12-02 #66 실물).
    #   2026-12-07: 미국에도 돈의 흐름 칸이 생겨('돈이 몰린 종목 · 거래대금 상위') 거기로 보낸다.
    #   제목이 다르므로 #66 은 재발하지 않는다. 검사는 '없음' 이 아니라 **제목이 수급이 아님** 이다.
    from social.shot import CARDS
    us_flow = S.MKT_KEY['US']['flow']
    assert us_flow != 'flow', '미국판이 한국 수급 카드를 그대로 쓰고 있다'
    assert us_flow is None or '수급' not in CARDS[us_flow], f'미국판이 수급 제목으로 찾는다: {us_flow}'
    # 화면에 실제로 있는 제목만 찾는다 — 이름이 바뀐 카드를 남겨 두면 매 실행 조용히 빠진다
    #   (12-06 '특징주'·'급등주' → '상승 상위' 합침 뒤 한·미 한 장씩 못 찾고 있었다)
    for k in {sk for c in S.CUT_SHOT.values() for m in ('KR', 'US') for sk in S._for_mkt(c[0], m)}:
        assert k in CARDS or k in _NONCARD, f'{k}: 캡처 키가 카드 표에 없다'
    for k in S.CUT_SHOT:
        assert S._for_mkt(S.CUT_SHOT[k][0], 'US'), f'{k}: 미국판에 쓸 캡처가 하나도 없다'


def test_a_sparse_day_does_not_block_the_whole_video():
    """#67 실물 — 업종 재료가 빈 날 컷③이 '외국인은 6,854억원을 샀습니다.'(19자) 하나가 됐고,
    20자 미달이라 **대본 린트가 영상을 통째로 막았다.** 그날 쇼츠가 안 나갔다.

    완결된 한 문장이 한 글자 짧다고 발행을 막는 건 비용이 이득보다 크다. 그리고 애초에
    수급 둘째 주체를 예비로 들고 있으면 그런 날에도 할 말이 남는다.
    """
    from social import script as SC
    sparse = dict(kind='kr', regime='up', sectors_up=[], sectors_dn=[], themes_full=[],
                  gainers=[], limit_up={}, hilo_weekly=[], us_sectors=[],
                  flow_today={'외국인': [6854.0, '+6,854억'], '기관': [-4545.0, '-4,545억']})
    c = SC.cut_hilo(sparse)
    assert c and len(c.say) >= SC.MIN_CH, (len(c.say), c.say)
    assert '기관' in c.say, f'둘째 주체를 안 썼다: {c.say}'
    # 둘째 주체조차 없으면 한 문장이지만, 그래도 막히지는 않아야 한다
    one = SC.cut_hilo(dict(sparse, flow_today={'외국인': [6854.0, '+6,854억']}))
    assert one and len(one.say) >= SC.MIN_CH, (len(one.say), one.say)


def test_a_down_day_does_not_call_the_worst_sector_the_leader():
    """#69 실물(한국 급락일) — 음성이 "업종은 기타 전기장비가 선두" 라고 했는데,
    화면에서 기타 전기장비는 **약세 업종 1위(-11.1%)** 였다. 사실이 뒤집힌 셈이다.

    강세·약세는 `regime` 이 아니라 **부호**로 판단한다.
    """
    from social import script as SC
    fa = dict(kind='kr', regime='down', themes_full=[], gainers=[], limit_up={},
              hilo_weekly=[], us_sectors=[], flow_today={'외국인': [6854.0, '+6,854억']},
              sectors_up=[('가정용 기기', 10.7)], sectors_dn=[('기타 전기장비', -11.1)])
    say = SC.cut_hilo(fa).say
    assert '기타 전기장비가 선두' not in say, say
    assert '가정용 기기' in say, say
    # 오른 업종이 하나도 없는 날이면 내린 쪽을 말하되 **내렸다고** 말한다
    only_dn = SC.cut_hilo(dict(fa, sectors_up=[], flow_today={}))
    assert '내렸' in only_dn.say and '선두' not in only_dn.say, only_dn.say


def test_the_screen_fills_an_empty_fact_not_just_corrects_a_wrong_one():
    """#70 실물(미국판) — 화면엔 강세 업종·상승 상위가 또렷한데 재료가 비어 있어
    컷③·④가 "돈이 몰린 곳이 뚜렷했습니다" 라는 **군말**로 나갔다.
    빈 칸이야말로 화면에서 채워야 할 자리다.
    """
    from social import script as SC
    from social import shots as S
    empty = dict(kind='daily', regime='flat', sectors_up=[], sectors_dn=[], themes_full=[],
                 gainers=[], limit_up={}, hilo_weekly=[], us_sectors=[], flow_today={})
    fixed = S.reconcile(empty, {'sector_up': ('IT서비스', 5.6), 'sector_dn': ('광고', -3.9),
                                'gainer': ('NTSK', 30.8), 'theme': ('반도체', 4.1)})
    assert fixed['sectors_up'] == [('IT서비스', 5.6)] and fixed['gainers'][0]['name'] == 'NTSK'
    assert '뚜렷' not in SC.cut_hilo(fixed).say, SC.cut_hilo(fixed).say
    assert 'NTSK' in SC.cut_hilo(fixed).say, '상승 상위는 12-17 부터 컷③ 이 말한다'


def test_the_index_cards_match_the_market_of_the_video():
    """#70 실물 — **미국판 제목 옆에 코스피·코스닥 카드**가 붙어 있었다."""
    from social import shot as SH
    from social import shots as S
    assert S._duo_keys('KR') == ('ix_kr', 'ix_kq')
    assert S._duo_keys('US') == ('ix_sp', 'ix_nq')
    assert SH.REGION_TEXT['ix_sp'][1] == 'S&P500' and SH.REGION_TEXT['ix_nq'][1] == '나스닥'


def test_stack_fills_the_slot_with_one_more_card_when_there_is_room():
    """2026-12-07 차니 "3페이지 박스 하나 더" — 자리가 남으면 한 장 더 받는다.

    옛 동작: 담을지 말지를 '맨 위를 **최대로 줄여도** 들어가나' 로만 봤다. 줄일 필요가
    없는 날에는 한 장 덜 담고 끝나, 실측으로 한국 컷③이 자리의 12%를 하얗게 비웠다.
    맨 위만 자르고 맨 아래는 안 자르던 것이 원인이다.

    다만 **조각만 남을 바에는 안 넣는다** — 제목만 보이는 띠는 빈 자리만 못하다.

    ⚠️ 여기서 쓰는 컷은 `MIN_N` 이 **없는** 것이어야 한다. MIN_N 이 붙은 컷(hilo 등)은
    '자리가 남나'와 무관하게 그 장수를 넣는 것이 약속이라, 이 '받을까 말까' 판단 자체가
    적용되지 않는다. 그쪽은 아래 `..._keeps_every_required_card` 가 따로 지킨다.
    """
    import tempfile
    from pathlib import Path

    from PIL import Image

    from social import shots as S
    d = Path(tempfile.mkdtemp())

    def mk(n, h, c='#ddd'):
        p = d / f'{n}.png'
        Image.new('RGB', (800, h), c).save(p)
        return str(p)

    room = S.TARGET * 800
    assert 'breadth' not in S.MIN_N, "MIN_N 이 붙었다 — 이 테스트는 '받을까 말까' 하는 컷을 써야 한다"
    # ① 두 장이 자리의 88%만 채우고 세 번째가 짧다 → 받아서 자리를 채운다
    f = S._stack(d, 'breadth', [mk('a', 450), mk('b', 450), mk('c', 180)])
    im = Image.open(f)
    assert im.height > room * S.FILL_MIN, f'자리를 비웠다: {im.height:.0f} < {room * S.FILL_MIN:.0f}'
    assert im.height <= room * (1 + S.CROP_OK) + 2, '넘쳐서 잘린다'

    # ② 세 번째가 너무 길어 조각만 남는다 → 넣지 않는다(두 장 그대로)
    f2 = S._stack(d, 'breadth', [mk('a2', 450), mk('b2', 450), mk('c2', 2000)])
    im2 = Image.open(f2)
    assert im2.height < room * 0.9, '조각만 남는 장을 억지로 넣었다'


def test_page3_boxes_are_whole_and_none_is_dropped(tmp_path):
    """2026-12-07 → 12-15 → 12-16. 약속이 두 번 바뀐 자리다. 역사를 같이 남긴다.

    12-07 차니: "박스 하나 더 넣어라, 약세 업종" → `MIN_N['hilo']=3`. 그런데 세 칸은
    자리(1.31)를 넘어서, 그 약속은 결국 **잘라서** 지켜졌다. 12-15 영상에서 수급은 72%,
    약세 업종은 절반만 남았고 차니가 둘 다 짚었다.
    12-15 에 나는 칸을 하나 빼는 쪽을 **혼자 골랐다.** 12-16 차니: "왜 박스 없애고 또
    니맘대로 만들었냐고" · "박스 잘리면 안 돼지 대안 없어?"

    12-16 의 답은 자르기도 빼기도 아니다 — **사이트에서 강세·약세 업종을 한 상자로 합쳤다**
    (`업종 등락`, 행 수 5+5 그대로). 실측(ui_home 이 만드는 HTML 을 430px 로 띄워 잼):
    수급 0.498 + 업종 등락 0.760 + 간격 0.018 = **1.276 < 자리 1.306.** 두 칸이 온전히 들어간다.
    그래도 넘치는 날을 위해 `_stack` 은 '전부 통째 카드' 면 이름에 `_whole` 을 붙이고,
    `card9._shot_fit` 은 그걸 **자르지 않는다**(넘치는 몫은 `_fit_page` 가 전체를 줄여서 낸다).
    """
    from PIL import Image

    import pathlib

    from social import card9 as C
    from social import shots as S

    def mk(n, h):
        q = tmp_path / f'{n}.png'
        Image.new('RGB', (1290, h), 'white').save(q)
        return str(q)

    W = 1290
    keys = ['flow', 'sector', 'theme']
    for scale in (1.0, 1.2, 1.35):            # 내용이 길어지는 날까지
        ps = [mk(f'f{scale}', int(W * 0.498 * scale)), mk(f's{scale}', int(W * 0.760 * scale)),
              mk(f'j{scale}', int(W * 0.40 * scale))]
        out = S._stack(tmp_path, 'hilo', ps, keys)
        with Image.open(out) as im:
            r, h = im.height / im.width, im.height
        #   ① 두 칸은 반드시 들어간다 — 합친 높이가 둘의 합보다 작으면 뭔가 잘린 것이다
        need = (0.498 + 0.760) * scale * W + W * 0.018
        assert h >= need * 0.999, f'x{scale}: 두 칸을 다 넣지 않았다({h} < {need:.0f})'
        #   ② 전부 통째 카드이므로 `_shot_fit` 이 손대지 않는다
        assert pathlib.Path(out).stem.endswith('_whole'), f'x{scale}: _whole 표시가 없다'
        assert str(C._shot_fit(out)) == str(out), f'x{scale}: 통째 합성물을 잘랐다'
        #   ③ 자리를 넘기면 `_fit_page` 가 줄인다 — 넘치는 양이 터무니없지는 않은지만 본다
        assert r <= S.TARGET * 1.35, f'x{scale}: 자리를 {r / S.TARGET - 1:.0%} 넘겼다'


def test_no_workflow_can_ship_the_scrapped_old_shorts():
    """2026-12-07 — 옛 판(v1/v2)이 차니 텔레그램으로 나갈 수 있는 문을 전부 막는다.

    차니 12-04: "지금 운영용은 개쓰래기 같은 검은 쇼츠만 오는 거 같던데, 당장 폐기하고".
    `social/auto.py` 는 그 뒤로 SHORTS_FALLBACK 없이는 v2 를 못 내보낸다. 그런데
    `album-preview` 에 `shorts: true` 라는 입력이 남아 있었고, 그건 `report_shorts`
    (= v1/v2)를 만들어 **소유자에게 바로 쐈다.** 그 문만 가드를 우회했다.
    12-07 에 내가 그 버튼을 눌러 차니에게 그 물건을 보냈다. 입력을 없앴고, 여기서 잠근다.
    """
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent

    bad = []
    for f in sorted((root / '.github/workflows').glob('*.yml')):
        for i, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
            if line.lstrip().startswith('#'):
                continue
            if re.search(r'python -m report_shorts|report_shorts\.build', line):
                bad.append(f'{f.name}:{i}: {line.strip()}')
    assert not bad, '워크플로가 옛 판 쇼츠를 만든다 — 폐기된 상품이다:\n' + '\n'.join(bad)

    # 코드 쪽 가드도 같이 — 두 겹이어야 한다.
    src = (root / 'social/auto.py').read_text(encoding='utf-8')
    assert "os.environ.get('SHORTS_FALLBACK')" in src, (
        'v3 가 실패했을 때 v2 로 조용히 내려가는 길이 다시 열렸다')


def test_the_fall_rides_along_with_the_rise_on_one_page():
    """오른 종목과 내린 종목은 **한 화면**에 — 2026-12-10 차니와 확인. 12-17 개편으로 그 자리는 컷③ 이고, 우리가 직접 그린다."""
    import social.shots as S
    from social.card9 import _secmovers
    h = _secmovers(dict(kind='kr', up=[('전선', 10.0)], dn=[('영화', -4.2)], leads=[], leads_dn=[],
                        gainers=[dict(name='가온전선', ret=15.6)], losers=[dict(name='피델릭스', ret=-25.1)]))
    assert h.index('상승 상위') < h.index('가온전선') < h.index('하락 상위') < h.index('피델릭스'), '상승이 먼저(12-15 차니)'
    for k in ('hilo', 'leaders', 'losers'):
        assert k not in S.CUT_SHOT, f'{k}: 캡처가 새 레이아웃을 덮는다(12-18)'


def test_the_rule_cut_is_drawn_not_captured():
    """⭐ 2026-12-15 차니 (5p) "지금은 답 없다 그냥.. 우짜냐".

    마지막 컷은 **결론**이다. 그런데 화면은 사이트 규칙 카드를 46%만 남긴 조각 + 52주 신고가
    + 주간 신고/신저였다 — 셋 다 '판정' 이 아니고, 신고가 카드는 컷②·④ 에 이미 나온 재탕이다.
    (12-10 에도 여기서 '시장 폭' 카드를 빌려 와 차니가 "빼자" 고 했다. 한 장씩 빼는 걸로는
    안 됐다 — 이 컷에는 애초에 캡처로 채울 것이 없었다.)

    우리에겐 `card9._gauge` 가 있다: 지수별 5주선 거리 막대 + 금요일 확정 판정 칩.
    그게 이 컷이 말하려는 바로 그 그림이고, 크기를 우리가 정하니 글자가 읽힌다
    (2026-12-05 에 지수 칩을 우리가 그리기로 한 것과 같은 이유).
    """
    import social.shots as S
    assert 'rule' not in S.CUT_SHOT, "여기에 'rule' 이 있으면 `apply` 가 게이지를 캡처로 덮는다"
    # 그리고 그 게이지는 실제로 그려져야 한다
    import social.card9 as C
    h = C._gauge([dict(lab='코스피', gap=-0.47, ok=False, last=5064.3),
                  dict(lab='코스닥', gap=5.36, ok=True, last=707.9)], '5주선', '2026-12-14')
    assert '코스피' in h and '매수 중지' in h and '매수 가능' in h and '+5.4%' in h


def test_the_fall_chips_are_red_and_labelled_as_a_fall():
    """하락 종목이 '상승 상위' 로 묶이거나 초록으로 칠해지면 뜻이 뒤집힌다."""
    import social.card9 as C
    h = C._leaders([], [('전선', 10.0, 7)], [], [dict(name='가온전선', ret=15.6)], 0,
                   losers=[dict(name='피델릭스', ret=-25.1)])
    assert '상승 상위' in h and '하락 주도' in h
    #   하락 칩은 반드시 dn, 그리고 그 이름이 상승 묶음에 섞이지 않는다
    assert "<span class='chip dn'>피델릭스" in h
    assert "<span class='chip up'>피델릭스" not in h
    assert C._leaders_note([], [], [], [dict(name='a', ret=1.0)], 0,
                           losers=[dict(name='b', ret=-1.0)]
                           ).replace('\xa0', ' ').endswith('하락 주도 1')


def test_the_script_reads_the_fall_on_a_down_day():
    """그림은 늘 양쪽을 싣고, 말은 **그날의 방향**을 고른다 — 내린 날에 오른 종목만 읽으면 하루가 뒤집힌다."""
    from social.script import build, lint
    for d1, say_, not_ in ((1.4, '바이오비쥬', '피델릭스'), (-2.7, '피델릭스', '바이오비쥬')):
        fa = _day(d1, 63.0 if d1 > 0 else 20.0, 0.5)
        fa['losers'] = [dict(name='피델릭스', ret=-25.1)]
        fa['gainers'] = [dict(name='바이오비쥬', ret=41.2)]
        s = build(fa, kind='kr')
        c = next(x for x in s.cuts if x.key == 'hilo')
        assert c.viz['losers'] and c.viz['gainers'], '한쪽 재료가 그림에 안 실렸다'
        assert say_ in c.say and not_ not in c.say, c.say
        assert ('내렸' in c.say) == (d1 < 0), c.say
        assert lint(s) == [], lint(s)


def test_every_cut_keeps_the_same_shape_of_title_and_first_sentence():
    """양식은 컷마다 따로 정하지 않는다 — 2026-12-10 차니: "왜 다른 페이지랑 양식 통일 안 하는데?"

    컷④ 를 '가장 많이 움직인 종목'(12자) + 명사형 첫 문장으로 달았더니 이 컷만 제목이 두 배
    길고 문체가 달랐다. 다른 컷은 전부 4~8자 명사구 제목 + 서술형 첫 문장이다
    (훅만 예외 — 0초에 때리는 컷이라 일부러 명사형이다, 2026-12-02 템포 압축).
    """
    from social.script import build
    s = build(_day(1.4, 63.0, 0.5), kind='kr')
    for c in s.cuts:
        #   2026-12-17 차니가 정한 '신고가와 필터 종목'(10자)이 가장 길다. 그보다 길어지면 줄의 리듬이 깨진다.
        assert 3 <= len(c.title) <= 10, f'{c.key} 제목 {len(c.title)}자: {c.title}'
        assert not c.title.endswith(('다', '요', '?')), f'{c.key} 제목이 문장이다: {c.title}'
        first = re.split(r'(?<=[.?!])\s+', c.say)[0]
        if c.key == 'hook':
            continue
        assert first.endswith(('니다.', '습니다.')), f'{c.key} 첫 문장이 서술형이 아니다: {first}'


def test_a_cut_cannot_drag_on_even_if_the_total_fits():
    """합계만 보면 한 컷이 혼자 늘어져도 다른 컷이 짧아 가려진다.

    2026-12-10: 미국판 컷④ 가 8.8초였는데 합계로는 통과 직전이었다. 원인은 글자 수로만
    자른 것 — TTS 가 티커를 철자로 읽어('AVAV' → 8음절) 같은 33자가 한국 6.9초 / 미국 8.8초다.
    """
    from social import script as SC
    for kind in ('kr', 'daily'):
        try:
            s = SC.build(kind=kind)
        except Exception:
            pytest.skip('stock_screener 저장소가 없다')
        for c in s.cuts:
            assert c.sec <= SC.SEC_CUT_HI, f'{kind} 컷({c.key}) {c.sec:.1f}초'
    #   초로 자르는 장치가 실제로 도는지 — 말도 안 되게 긴 덧문장을 주면 버려야 한다
    out = SC._fit_sec('코스피가 2.0% 올랐습니다.', ['반대로 ' + '가' * 200 + ' 하락.'], 400, 6.0)
    assert out == '코스피가 2.0% 올랐습니다.'


def test_a_section_tag_is_not_the_index_reason():
    """⭐ 2026-12-14 — 오늘 쇼츠가 안 나갔다. 원인 두 개를 한 번에 붙잡는다.

    실제 기사: `[특징주] AI 해킹 우려에 보안주 강세…일부 상한가` (연합뉴스).
    이게 훅에 "코스피 1.4% 상승. 코스닥도 3.7% 상승. 재료는 [특징주] AI 해킹 우려." 로 들어갔다.
      ① **인과가 틀렸다** — AI 해킹 우려는 보안주가 오른 이유지 코스피가 오른 이유가 아니다.
         12-05 방향 가드는 기사의 방향만 봤지 주어는 안 봤다.
      ② `[특징주]` 를 음성이 그대로 읽어 훅이 8.43초, 컷 천장(8.4초)을 0.03초 넘겼고
         `render` 가 ScriptError 로 막아 **하루치가 통째로 안 나갔다.**
    """
    from social.sources import _news
    # 2026-12-18 원인 한 줄 가드 — 기사 날짜·지수 방향을 같이 줘야 재료가 된다.
    kw = dict(report_days=['2026-12-14'], index_dir='up')
    tagged = dict(why=[dict(title='[특징주] AI 해킹 우려에 보안주 강세…일부 상한가',
                            source='연합뉴스', date='12-14 15:40')])
    assert _news(tagged, **kw) == [], '개별 종목 기사가 지수 재료로 들어왔다'
    #   머리표가 붙어도 **시장** 기사면 머리표만 벗기고 쓴다
    mkt = dict(why=[dict(title='[마켓뷰] 반도체 투자 기대에 코스피 급등',
                         source='연합뉴스', date='12-14 15:40')])
    got = _news(mkt, **kw)
    assert got and '[' not in got[0]['cause'], got
    assert got[0]['cause'] == '반도체 투자 기대', got


def test_every_cut_has_a_way_to_meet_its_own_ceiling():
    """검사만 있고 지킬 수단이 없는 규칙은 린트가 아니라 **차단기**다.

    12-10 에 컷당 천장(SEC_CUT_HI)을 린트에 넣으면서 줄이는 쪽은 컷④ 에만 달았다.
    그래서 훅이 0.03초 넘자 고칠 길이 없어 쇼츠가 통째로 막혔다(2026-12-14).
    재료 문구는 그날 기사에서 오므로 길이를 우리가 못 정한다 — 그러니 **모든 컷**이
    초 기준으로 줄일 수 있어야 한다.
    """
    from social import script as SC
    day = _day(1.4, 63.0, 0.5)
    #   말도 안 되게 긴 재료가 와도 훅은 천장을 안 넘는다
    day['news'] = [dict(cause='반도체와 이차전지와 조선과 방산 기대' * 3, source='연합뉴스', dir='up')]
    s = SC.build(day, kind='kr')
    for c in s.cuts:
        assert c.sec <= SC.SEC_CUT_HI, f'컷({c.key}) {c.sec:.1f}초 — 줄이는 장치가 없다'
    assert not [b for b in SC.lint(s) if '한 컷은' in b], SC.lint(s)


# ── 훅의 '왜' — 기사가 아니라 히트맵에서 (2026-12-15 차니 1p) ──────────────────
def test_the_hook_names_the_sector_that_moved_the_index():
    """"급락한 경우 그 이유를 간단히 서술하거나, 특징 업종을 간략히 요약" (차니 1p).

    기사 제목에만 기대면 '시장이 주어인 기사' 가 없는 날 훅이 숫자만 읊고 끝난다.
    히트맵은 매일 있는 우리 산출물이니 거기서 직접 뽑는다 — 시총 가중 기여도 1위 업종.
    """
    import social.script as S
    hm = ([dict(name=f'반{i}', sec='반도체', mc=300.0, ret=-5.0) for i in range(3)]
          + [dict(name=f'식{i}', sec='음식료', mc=10.0, ret=1.0) for i in range(3)])
    assert S._driver(hm, -2.7) == '반도체가 끌어내렸습니다.'      # 12-17 '지수를' 삭제(앞 문장이 이미 지수다)
    assert S._driver(hm, +2.7) == '', '지수가 올랐는데 내린 업종을 범인으로 삼으면 인과가 거꾸로다'
    # 지수가 사실상 안 움직인 날엔 끈 업종이랄 게 없다
    assert S._driver(hm, 0.1) == ''
    # 한 업종에 3종 미만이면 그 종목이 업종을 대변하게 된다 — 말하지 않는다
    solo = [dict(name='혼자', sec='반도체', mc=900.0, ret=-9.0),
            dict(name='둘', sec='반도체', mc=900.0, ret=-9.0)]
    assert S._driver(solo, -2.7) == ''
    # 고르게 빠진 날 — 어느 업종도 기여도의 30% 를 넘지 못하면 '이 업종이 끌었다' 는 거짓
    flat = [dict(name=f'{s}{i}', sec=s, mc=100.0, ret=-2.0)
            for s in ('가', '나', '다', '라', '마') for i in range(3)]
    assert S._driver(flat, -2.0) == ''


def test_the_hook_does_not_say_a_sector_number_the_site_also_says():
    """컷③(강세·약세 업종)이 사이트 숫자로 업종 등락률을 말한다. 훅이 따로 계산한 값을
    읊으면 한 영상에 같은 업종의 등락률이 둘이 되고, 출처가 달라 숫자 대조로 못 잡는다."""
    import re, social.script as S
    hm = ([dict(name=f'반{i}', sec='반도체', mc=300.0, ret=-5.0) for i in range(3)]
          + [dict(name=f'식{i}', sec='음식료', mc=10.0, ret=1.0) for i in range(3)])
    out = S._driver(hm, -2.7)
    assert out and not re.search(r'\d', out), out


def test_a_name_and_its_number_stay_on_one_line():
    """2026-12-15 차니 (4p) "박스 안에 줄바꿈도 맘에 안들어".

    19자 상한에서는 '반대로 아이티센엔텍' / '12.4% 하락.' 으로 갈렸다 — 종목명과 등락률이
    다른 줄에 있으면 둘을 눈으로 다시 이어야 한다. 쇼츠에서 그 0.3초가 비싸다.
    """
    from social.card9 import _wrap
    for sen in ('반대로 아이티센엔텍 12.4% 하락.',
                '바이오비쥬가 45.6% 올랐습니다.',
                '오른 종목 34%, 평균 아래입니다.',
                '전체 히트맵은 프로필 링크에서 무료.'):
        assert _wrap(sen) == [sen], f'한 줄에 들어가야 한다: {_wrap(sen)}'


def test_the_subtitle_box_width_is_what_the_browser_actually_reports():
    """글꼴을 폭에서 거꾸로 계산하므로 **낙관적인 폭 = 넘치는 줄**이다.

    2026-12-15 실측: `.subin` clientWidth = 802px. 전에 적혀 있던 838 은 SAFE 900 에서
    손으로 뺀 수였고 36px 낙관적이었다 — 23자 한글 한 덩어리(828px)가 넘칠 폭이다.
    ⚠️ 이 수를 올려 잡으려면 브라우저에서 다시 재고 올릴 것(tests/test_card9.py 가 재는 법).
    """
    from social import card9 as C9
    assert C9.SUB_W <= 802, '브라우저가 보고한 글상자 폭보다 크다'
    assert C9.SUB_MAX * 36 > C9.SUB_W, '상한 글꼴에서 한 줄이 폭에 안 찬다 — 글자가 작아 보인다'
    # 가장 긴 줄이 상한에 닿으면 글꼴이 줄어 폭 안에 들어와야 한다
    fs = min(36, C9.SUB_W / C9.SUB_MAX)
    assert C9.SUB_MAX * fs <= C9.SUB_W, f'{C9.SUB_MAX}자 × {fs:.0f}px 가 {C9.SUB_W}px 를 넘는다'


# ── 캡처 상자가 잘려 보이던 것 (2026-12-15 차니 2p·3p) ─────────────────────────
def _fake_card(d, name, ar, w=900):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (w, int(w * ar)), '#ffffff')
    ImageDraw.Draw(im).rectangle([2, 2, w - 3, int(w * ar) - 3], outline='#dddddd')
    f = d / f'{name}.png'
    im.save(f)
    return str(f)


def test_a_chart_card_is_never_cropped(tmp_path):
    """차니 (2p) "상승 종목 비율 차트 자체가 짤려있잖아".

    랭킹 카드는 아래 몇 줄이 없어도 '상위 N' 이라 뜻이 안 바뀐다. 차트는 다르다 —
    아래쪽이 x축·범례이고, 자르면 **그림이 거짓이 된다.** 수급 카드도 마찬가지로
    네 줄(외국인·기관·개인·합계)이 다 있어야 뜻이 선다.
    """
    from social import shots as S
    keys = ['trend_kr', 'week52', 'newhigh', 'breadth']
    paths = [_fake_card(tmp_path, k, a) for k, a in zip(keys, [0.55, 0.55, 0.70, 0.62])]
    out = S._stack(tmp_path, 'breadth', paths, keys)
    from PIL import Image
    with Image.open(out) as im, Image.open(paths[0]) as lead:
        # 맨 위 차트가 통째로 들어갔으면 결과 높이는 적어도 그 카드 높이만큼은 된다
        assert im.height >= lead.height * im.width / lead.width - 2, '맨 위 차트가 잘렸다'
        assert im.height <= S.TARGET * im.width * 1.001, '자리를 넘어 _shot_fit 이 더 자른다'


def test_no_box_is_left_showing_less_than_most_of_itself(tmp_path):
    """차니 (3p) "약세 업종 박스 잘림" — 그 장은 59%만 남아 있었다.

    41%가 없는 상자는 '더 있음' 이 아니라 '깨짐' 으로 읽힌다. 그만큼 잘라야 한다면
    카드를 **빼는 쪽**이 낫다 — 빈자리는 흠이지만 깨진 상자는 틀린 화면이다.
    """
    from social import shots as S
    assert S.TAIL_MIN >= 0.70, '꼬리를 이보다 많이 자르면 상자가 깨져 보인다'
    keys = ['flow', 'sector', 'theme']
    paths = [_fake_card(tmp_path, k, a) for k, a in zip(keys, [0.49, 0.49, 0.49, 0.50])]
    out = S._stack(tmp_path, 'hilo', paths, keys)
    from PIL import Image
    with Image.open(out) as im:
        r = im.height / im.width
    # 세 칸을 전폭으로 쌓으면 1.5 — 자리(≈1.31)를 넘는다. 넘겨 담고 잘라 왔던 자리다.
    assert r <= S.TARGET * 1.001, f'자리를 넘겼다({r:.2f}) — 결국 아래가 잘린다'
    assert r >= 0.70, f'너무 비었다({r:.2f})'


def test_the_overflow_allowance_is_not_spent_when_the_top_cannot_shrink(tmp_path):
    """`CROP_OK`(넘겨 담기)는 `card9._shot_fit` 이 **아래를 잘라** 갚는 빚이다.

    맨 위가 못 줄어드는 날(차트·수급)에는 그 빚이 전부 맨 아래 한 장에 몰린다 —
    12-15 에 약세 업종이 59%만 남은 경로가 이것이었다. 그런 날은 여유를 쓰지 않는다.
    """
    import pathlib

    from social import shots as S
    from PIL import Image
    keys = ['flow', 'sector']
    paths = [_fake_card(tmp_path, k, 0.49) for k in keys]
    with Image.open(S._stack(tmp_path, 'hilo', paths, keys)) as im:
        assert im.height / im.width <= S.TARGET * 1.001
    #   2026-12-16 — 통째 카드만 쌓였는데 그래도 넘치는 날: 자르지 않고 **작게** 낸다.
    #   (전에는 이 경우에도 `_shot_fit` 이 아래를 잘라 상자가 깨졌다.)
    big = [_fake_card(tmp_path, k + '_big', 0.75) for k in keys]
    out = S._stack(tmp_path, 'hilo', big, keys)
    assert pathlib.Path(out).stem.endswith('_whole'), '통째 카드만 쌓았는데 표시가 없다'
    with Image.open(out) as im:
        assert im.height / im.width > S.TARGET, '넘치는데도 자리에 맞췄다 — 잘랐다는 뜻'
        assert im.height >= (0.75 * 2) * im.width * 0.999, '두 장 중 하나가 잘렸다'
    # 맨 위가 랭킹 카드면 ②가 거기서 떼므로 여유를 써도 된다(옛 동작 유지)
    keys2 = ['bigcap', 'losers', 'theme']
    p2 = [_fake_card(tmp_path, k, 0.55) for k in keys2]
    with Image.open(S._stack(tmp_path, 'leaders', p2, keys2)) as im:
        assert im.height / im.width > S.TARGET, '랭킹 카드까지 보수적으로 담으면 화면이 빈다'


def test_a_group_is_not_called_strong_when_every_value_in_it_is_negative():
    """컷④ 묶음 머리말은 **보여 주는 값의 부호**가 정한다 (2026-12-15).

    12-15(코스피 -2.7%) 실물 카드: 오른 업종이 없는 날이라 덜 빠진 업종 셋이 올라왔는데
    머리말은 '강세 업종' 이었다 — 화면에 '강세 업종 · 항공 여객 운송 -6.9%' 가 찍혔다.
    컷③은 같은 일로 2026-12-04 에 이미 고쳤다(#69). 카드 쪽도 같은 규칙으로.
    """
    import social.card9 as C
    down = [('항공 여객 운송', -6.9, 5), ('바이오·원료의약', -5.0, 12), ('은행', -4.9, 8)]
    h = C._leaders([], down, [], [], 0, [])
    assert '강세 업종' not in h, '전부 음수인데 강세라고 썼다'
    assert '약세 업종' in h
    note = C._leaders_note([], down, [], [], 0, [])
    assert '강세 업종' not in note and '약세 업종' in note

    up = [('전자결제', 6.6, 4), ('의료AI', 3.7, 9)]
    assert '강세 업종' in C._leaders([], up, [], [], 0, [])
    # 섞인 날은 그냥 '업종' — 어느 쪽으로도 말하지 않는다.
    mix = C._leaders([], [('전선', 10.0, 7), ('은행', -4.9, 8)], [], [], 0, [])
    assert '강세 업종' not in mix and '약세 업종' not in mix and '>업종<' in mix


def test_paused_bot_is_not_shown_as_buyable():
    """2026-12-26 — 봇이 매수를 멈췄는데 쇼츠가 지수만 보고 '매수 가능'이라고 했다."""
    from social import sources as SRC
    from social.card9 import _gauge
    from social.script import cut_rule
    ix = {k: dict(last=110, ma200=100, date='2026-12-25', lbl='5주선') for k in ('KR', 'KQ', 'US')}
    on, off = (SRC.gate(dict(index=ix, **p), {}, 'kr') for p in ({}, {'paused': 'x'}))
    assert on['state'] == 'open' and off['state'] == 'paused' and off['head'] == '매수 중지'
    assert SRC.gate(dict(index=ix, paused='x'), {}, 'daily')['state'] == 'open'      # 미국은 참고 지표라 그대로
    for r in off['rows']:
        r['live_gap'] = 1.0
    c = cut_rule(dict(kind='kr', gate=off, plan={}))
    h = _gauge(c.viz['rows'], c.viz['lbl'], paused=c.viz['paused'])
    assert c.big == '매수 쉬는 중' and '쉽니다' in c.say and '매수 가능' not in h and '5주선 위' in h
