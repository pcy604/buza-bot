# -*- coding: utf-8 -*-
"""`shot.read_facts` — 화면 카드에서 읽은 값이 맞나 (2026-12-16).

왜 이 테스트가 생겼나
  `read_facts` 는 "자막과 화면이 100% 같게" 하려고 있는 함수인데, **단 한 줄의 테스트도
  없었다.** 그래서 2026-12-16 종합 탭 카드 개편(강세·약세 한 카드로 합치기 · 수급 카드
  시장별 수치를 <details> 안으로)으로 세 군데가 한꺼번에 조용히 망가졌고, 쇼츠 실물을
  눈으로 보고서야 알았다:

    ① 수급   — `코스피 외국인 +7,828억` 이 **닫힌 <details>** 로 들어갔다. 닫힌 details 의
               글자는 `inner_text()` 에 나오지 않는다 → flow_fgn 이 사라져, 카드는 '-2.7조'
               인데 자막은 "2.8조원을 팔았습니다" 라고 말했다.
    ② 약세 업종 — 강세·약세가 한 카드가 되면서 '카드의 첫 줄' 이 곧 강세 1위가 됐다.
               sector_dn 이 '정밀기기 +4.5%' 를 약세 업종으로 집었다.
    ③ 테마   — 줄 서식이 업종과 같아지며 보조문구가 붙어, 이름이
               '전자결제 10/12종 상승 · 쿠콘·갤럭시아머니트리' 로 읽혔다.

  아래 HTML 은 `stock-dashboard/ui_home.py` 의 `_sec_rows` · `_rank_box` · `flow_box` 가
  내놓는 **구조**를 그대로 베낀 것이다(실제 렌더 DOM 에서 가져왔다). 저쪽 마크업이 또
  바뀌면 이 테스트는 못 잡는다 — 그건 `shots.reconcile` 의 '화면과 맞춤' 로그가 말한다.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from social import shot as SH          # noqa: E402

playwright = pytest.importorskip('playwright.sync_api', reason='playwright 없음')


def _row(name, pct, sub=''):
    em = f' <em>{sub}</em>' if sub else ''
    cls = 'p' if pct > 0 else 'n'
    return (f"<div class='hm-row'><span>{name}{em}</span>"
            f"<span class='{cls}'>{pct:+.1f}%</span></div>")


def _det(name, pct, sub, mem):
    """구성 종목이 있는 줄 — <details> 로 접힌다. 이름은 summary 의 첫 <span> 에 있다."""
    cls = 'p' if pct > 0 else 'n'
    body = ''.join(f"<span>{m}<span class='p'>+1.0%</span></span>" for m in mem)
    return (f"<details class='hm-det'><summary><span>{name} <em>{sub}</em>&nbsp;"
            f"<i class=cv>▶</i></span><span class='{cls}'>{pct:+.1f}%</span>"
            f"<div class='hm-mem'>{body}</div></summary></details>")


PAGE = (
    # 수급 — 큰 숫자는 카드 머리줄에, 시장별 수치는 **닫힌 <details>** 안에 (2026-12-22 ui_home.charts).
    "<div class='hm-card hm-box'><h5>투자자별 순매수 (코스피+코스닥 · 12-15까지)</h5>"
    "<div class='hm-big'><span>외국인 <b><span class='n'>-2.7조</span></b></span>"
    "<span>기관 <b><span class='p'>+1,331억</span></b></span></div>"
    "<details class='hm-det'><summary>코스피 · 코스닥 따로 보기<i class='cv'>▶</i></summary>"
    "<div>코스피 외국인 -2.4조 · 코스닥 외국인 -3,000억</div></details></div>"
    # 업종 — 강세·약세가 한 카드
    "<div class='hm-box'><h5>업종 등락 (산업분류 · 시총가중)</h5>"
    "<div class='hm-sep t'>강세</div>"
    + _det('정밀기기', 4.5, '12종 · 에이피티씨·리노공업', ['에이피티씨', '리노공업'])
    + _row('반도체', 2.1, '91종')
    + "<div class='hm-sep'>약세</div>"
    + _det('항공 여객 운송', -6.9, '5종 · 대한항공·진에어', ['대한항공', '진에어'])
    + _row('증권', -3.2, '28종')
    + "</div>"
    # 테마 — 업종과 같은 줄 서식(보조문구가 붙는다)
    "<div class='hm-box'><h5>테마 등락 (시장 테마 · 종목 단순평균)</h5>"
    "<div class='hm-sep t'>강세</div>"
    + _det('전자결제', 6.6, '10/12종 상승 · 쿠콘·갤럭시아머니트리', ['쿠콘', '갤럭시아머니트리'])
    + "<div class='hm-sep'>약세</div>"
    + _det('딥페이크', -4.8, '2/9종 상승 · 아이씨티케이', ['아이씨티케이'])
    + "</div>"
    # 특징주 — 상승·하락이 한 카드(2026-12-22)
    "<div class='hm-box'><h5>특징주 ↗</h5><div class='hm-sep t'>상승</div><div class='hm-rk2'>"
    + _row('엑스게이트', 12.3, '거래대금 3위') + _row('삼성전자', 1.2)
    + "</div><div class='hm-sep'>하락</div><div class='hm-rk2'>" + _row('피델릭스', -25.1) + "</div></div>"
)


@pytest.fixture(scope='module')
def facts():
    from playwright.sync_api import sync_playwright
    from social.card9 import _launch
    with sync_playwright() as pw:
        b = _launch(pw)
        p = b.new_page(viewport={'width': 430, 'height': 2000})
        p.set_content(f"<meta charset=utf-8>{PAGE}")
        got = SH.read_facts(p)
        b.close()
    return got


def test_the_foreign_flow_is_read_from_the_chart_row_not_the_collapsed_details(facts):
    """닫힌 <details> 안의 '코스피 외국인' 이 아니라, 화면에 큼직한 차트 줄을 읽는다."""
    assert 'flow_fgn' in facts, '수급을 아예 못 읽었다 — 자막이 재료 값으로 나간다'
    who, amt = facts['flow_fgn']
    assert who == '외국인'
    #  -2.7조 = -27,000억. details 안의 -2.4조(코스피만)를 집으면 틀린다.
    assert amt == pytest.approx(-27_000), f'차트 줄(-2.7조)이 아니다 — {amt}'


def test_the_weak_sector_comes_from_the_weak_half_of_the_merged_card(facts):
    """강세·약세가 한 카드여도 약세 자리에는 약세가 와야 한다."""
    assert facts['sector_up'] == ('정밀기기', 4.5)
    assert facts['sector_dn'] == ('항공 여객 운송', -6.9), \
        '약세 업종이 카드 첫 줄(= 강세 1위)을 집었다'
    assert facts['sector_dn'][1] < 0


def test_a_name_does_not_carry_its_own_subtitle(facts):
    """이름은 이름만 — 보조문구(`10/12종 상승 · 대표주`)와 ▶ 가 섞이면 자막이 깨진다."""
    assert facts['theme'] == ('전자결제', 6.6)
    assert facts['gainer'] == ('엑스게이트', 12.3)
    for k in ('theme', 'sector_up', 'sector_dn', 'gainer'):
        nm = facts[k][0]
        assert '종' not in nm and '·' not in nm and '▶' not in nm, f'{k}: {nm!r}'
        assert nm == nm.strip() and '\xa0' not in nm, f'{k}: {nm!r}'


def test_every_card_key_matches_what_the_site_draws():
    """사이트 카드 이름이 바뀌면 여기서 깨진다 — 같은 컨테이너에 stock-dashboard 가 있을 때만."""
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'stock-dashboard', 'ui_home.py')
    if not os.path.exists(src):
        pytest.skip('stock-dashboard 없음')
    ui = open(src, encoding='utf-8').read()
    for k, t in {**SH.CARDS, **{k: v[1] for k, v in SH.REGION_TEXT.items() if k in ('trend', 'week52')}}.items():
        assert t in ui, f'{k}: 사이트에 "{t}" 가 없다'


def test_date_text_reads_the_base_line_per_market():
    line = '한국 12-22 · 미국 12-21 종가 기준'
    assert SH._date_text('2026-12-22', 'KR').search(line) and SH._date_text('2026-12-21', 'US').search(line)
    assert not SH._date_text('2026-12-21', 'KR').search(line) and not SH._date_text('2026-12-22', 'US').search(line)
