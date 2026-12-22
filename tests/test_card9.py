# -*- coding: utf-8 -*-
"""9:16 카드 화면 — 글자 잘림·안전영역을 **브라우저에서 측정**한다 (2026-11-30).

왜 이 테스트가 필요한가
  옛 숏츠는 PIL 로 좌표를 손으로 찍었다(`shorts_v2.py` 의 `Y_TOP + 150`). 종목명이 길어지거나
  숫자 자리수가 늘면 글자가 겹치는데 **겹쳤는지 알 방법이 없었다**. HTML 로 바꾼 이유가 이거다 —
  넘쳤는지 브라우저에 물어볼 수 있다. 그래서 "눈으로 봤다" 대신 이 테스트가 통과를 말한다.

playwright 가 없는 환경에서는 통째로 건너뛴다(대본 린트는 `test_shorts_script.py` 가 따로 본다).
"""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from social import card9 as C9          # noqa: E402
from social import script as SC         # noqa: E402

from test_shorts_script import CASES, facts   # noqa: E402

playwright = pytest.importorskip('playwright.sync_api', reason='playwright 없음')


def cuts_of(fa) -> list:
    return [dict(key=c.key, title=c.title, say=c.say, big=c.big, big_label=c.big_label,
                 big_tone=c.big_tone, note=c.note, duo=c.duo, viz=c.viz, big_xs=c.big_xs, big_side=c.big_side)
            for c in SC.build(fa).cuts]        # card9 의 발행 경로와 같은 값 — big_side 가 빠져 2페이지가 없는 넘침으로 나왔다


@pytest.mark.parametrize('name', list(CASES))
def test_no_overflow(name):
    """모든 장세에서 글자가 잘리지 않고 안전영역 안에 있다."""
    bad = C9.audit(cuts_of(CASES[name]), '2026-11-30')
    assert bad == [], f'{name}: ' + ' | '.join(bad)


def test_long_names_and_big_numbers_still_fit():
    """긴 업종명·네 자리 수치·긴 보조줄 — 실제 데이터가 커졌을 때를 미리 깨 본다."""
    fa = facts(-12.34, 3.0, 'closed', kq=-9.87, sox=-15.5, live=(-11.2, -13.4))
    fa['sectors_dn'] = [('양자암호/양자컴퓨팅장비', -12.3), ('기타 전문·과학·기술 서비스업', -9.8),
                        ('의료용품 및 기타 의약 관련제품 제조업', -8.7)]
    fa['leaders'] = [dict(name='LIG디펜스앤에어로스페이스', ret=-12.7, tag='1,234억')]
    fa['breadth']['basis'] = '시총 1,000억+ · 우선주 제외'
    fa['news'] = [dict(cause='미국 반도체 급락과 환율 급등', source='연합인포맥스')]
    bad = C9.audit(cuts_of(fa), '2026-11-30')
    assert bad == [], ' | '.join(bad)


def test_html_shows_the_same_sentence_as_the_voice():
    """자막 = 음성 문장. 무음으로 보는 사람이 많다.

    2026-12-01 자막이 **문장마다 <p>** 가 되고 숫자 덩어리에 <nobr> 가 붙었다(줄바꿈 품질).
    글자는 그대로여야 하므로 태그만 걷어 내고 비교한다 — 단언을 느슨하게 한 게 아니라
    같은 것을 같은 엄격함으로 비교하는 것이다.
    """
    cs = cuts_of(CASES['급등·부분허용'])
    h = C9.html(cs[0], 1, len(cs), '2026-11-30')
    # 자막은 문장마다 <p>, 그 안에서 10~12자씩 <i> 한 줄(2026-12-01). 글자는 그대로여야 하므로
    #   태그만 걷어 내고 비교한다 — 단언을 느슨하게 한 게 아니라 같은 것을 같게 비교하는 것이다.
    sub = re.search(r"<div class='subin'[^>]*>(.*?)</div>\s*</div>", h, re.S).group(1)
    # 2026-12-05 — 숫자에 형광펜 <b class='hl'> 이 붙는다. **빈 문자열로** 걷어 낸다
    #   (공백으로 바꾸면 '6,854억원 을' 처럼 조사 앞에 공백이 생겨 비교가 깨진다).
    sub = re.sub(r"</?b[^>]*>", '', sub)
    txt = re.sub(r'</?[a-z]+>', ' ', re.sub(r'</i><i>|</p><p>', ' ', sub))
    txt = re.sub(r'\s+', ' ', txt).strip()
    assert txt == cs[0]['say'].replace('&', '&amp;'), f'{txt!r} != {cs[0]["say"]!r}'
    assert 'animation' in h and '1080px' in h


def test_tone_flat_is_not_coloured():
    """'매수 중지' 는 등락이 아니다 — 부호 색을 칠하면 뜻이 뒤집힌다."""
    assert C9._tone('매수 중지', 'flat') == 'flat'
    assert C9._tone('+4.9%', 'auto') == 'up'
    assert C9._tone('-4.9%', 'auto') == 'dn'


def test_shoot_writes_1080x1920_pngs(tmp_path):
    from PIL import Image
    cs = cuts_of(CASES['급등·부분허용'])
    made = C9.shoot(cs, tmp_path, '2026-11-30', frames=False)
    finals = [p for p, _, _ in made if re.fullmatch(r'cut\d\d\.png', p.name)]
    assert len(finals) == len(cs)
    for p in finals:
        assert Image.open(p).size == (1080, 1920)


def test_shoot_captures_the_entrance_motion(tmp_path):
    """등장 모션이 **프레임으로** 들어간다 — 첫 프레임과 완성 프레임이 달라야 한다."""
    from PIL import Image, ImageChops
    made = C9.shoot(cuts_of(CASES['급등·부분허용'])[:1], tmp_path, '2026-11-30', frames=True)
    first = next(p for p, _, _ in made if p.name.endswith('_f00.png'))
    last = next(p for p, _, _ in made if re.fullmatch(r'cut\d\d\.png', p.name))
    assert ImageChops.difference(Image.open(first).convert('RGB'),
                                 Image.open(last).convert('RGB')).getbbox() is not None


def test_overflow_is_raised_not_swallowed(tmp_path):
    """넘치면 **줄여서 다시 그리고**, 그래도 안 되면 멈춘다 (2026-12-01).

    옛 계약은 '넘치면 바로 멈춘다' 였다. 그 때문에 5px 넘친 컷 하나로 영상이 통째로
    옛 v2 로 떨어졌다(#36·#39). 이제 `_fit_page` 가 재고 줄인다 — 줄여도 안 될 때만 멈춘다.
    조용히 잘린 영상이 나가지 않는다는 점은 그대로다.
    """
    cs = cuts_of(CASES['급등·부분허용'])[:1]
    cs[0]['say'] = '아주 긴 자막을 억지로 넣어 본다. ' * 40      # 줄여도 못 담을 양
    with pytest.raises(C9.Overflow):
        C9.shoot(cs, tmp_path, '2026-11-30', frames=False)


def test_a_small_overflow_is_shrunk_instead_of_failing(tmp_path):
    """#36: 컷④ 가 16px 넘쳐 영상이 통째로 다른 상품이 됐다. 그 정도는 줄여서 담는다."""
    cs = cuts_of(CASES['급등·부분허용'])[:1]
    cs[0]['say'] = '조금 긴 자막을 넣어 본다. ' * 5
    made = C9.shoot(cs, tmp_path, '2026-11-30', frames=False)      # 예외 없이 그려져야 한다
    assert made


# ── 사이트와 같은 화면인가 (2026-11-30 "대시보드 모바일 버전처럼 통일") ──────────
def test_colours_match_the_dashboard_not_the_old_korean_convention():
    """사이트는 상승 **초록**(--pos #16704A) · 하락 **빨강**(--neg #A32C2C) 이다.

    v2 쇼츠는 한국 관례(상승 빨강·하락 파랑)를 썼다 — 같은 숫자를 사이트와 쇼츠가
    반대로 가르치고 있었다. 2026-11-30 차니 지시로 사이트 쪽에 맞췄다.
    """
    assert '#16704A' in C9.CSS and '#A32C2C' in C9.CSS, '사이트 토큰이 아니다'
    assert '#F04848' not in C9.CSS and '#4884F6' not in C9.CSS, 'v2 의 상승 빨강이 남아 있다'
    up = C9.html({'key': 'k', 'title': 't', 'say': 's', 'big': '+4.9%', 'big_tone': 'auto'}, 1, 5, '2026-11-30')
    dn = C9.html({'key': 'k', 'title': 't', 'say': 's', 'big': '-4.9%', 'big_tone': 'auto'}, 1, 5, '2026-11-30')
    assert "num up" in up and "num dn" in dn


def test_ratio_without_sign_is_still_coloured():
    """'81%' 는 부호가 없지만 뜻이 있다 — 검게 두면 좋은지 나쁜지 안 보인다."""
    assert C9._tone('81%', 'up') == 'up'
    assert C9._tone('22%', 'down') == 'dn'
    assert C9._tone('매수 중지', 'flat') == 'flat'


@pytest.mark.parametrize('name', list(CASES))
def test_site_materials_render_without_overflow(name):
    """다섯 페이지 그림이 안전영역을 안 넘는가 — 12-17 부터 2페이지는 막대·신고/신저가·수급을 묶은 'multi' 다."""
    cuts = cuts_of(CASES[name])
    kinds = {c['viz'].get('type') for c in cuts}
    assert kinds == {'heat', 'multi', 'secmovers', 'newhigh', 'gauge'}, kinds
    assert {x['type'] for c in cuts for x in c['viz'].get('items') or [] if isinstance(x, dict) and 'type' in x} >= {'b30', 'hilo'}
    assert C9.audit(cuts, '2026-11-30') == []


@pytest.mark.parametrize('name', list(CASES))
def test_every_cut_says_where_it_came_from(name):
    """캡처·공유될 때 출처가 남아야 한다(2026-11-30). 12-18 부터 그 일은 아래 배지가 아니라 **머리줄 이름**이 한다."""
    cs = cuts_of(CASES[name])
    for i, c in enumerate(cs, 1):
        h = C9.html(c, i, len(cs), '2026-11-30')
        assert '<span class="brand">STOCK STUDIAN</span>' in h, f'컷{i} 에 출처가 없다'


def test_heatmap_labels_stay_inside_their_tile():
    """칸보다 긴 이름은 글꼴을 줄이고, 그래도 안 들어가면 **넣지 않는다**(얼룩 방지)."""
    big = C9._heatmap([dict(name='삼성전자', sec='반도체', mc=1000.0, ret=4.9)], w=864, h=600)
    assert '삼성전자' in big, '큰 칸에 이름이 없다'
    tiny = C9._heatmap([dict(name='엘지에너지솔루션', sec='2차전지', mc=1.0, ret=1.0)]
                       + [dict(name=f'x{i}', sec='기타', mc=400.0, ret=0.1) for i in range(40)],
                       w=864, h=600)
    assert '엘지에너지솔루션' not in tiny, '못 읽을 크기인데 이름을 넣었다'


def test_heatmap_colour_follows_the_site_axis():
    """오를수록 초록, 내릴수록 빨강 — 사이트와 같은 축."""
    up, dn = C9._heat_color(6.0), C9._heat_color(-6.0)
    assert up.startswith('rgb(') and dn.startswith('rgb(')
    ur, ug, _ = [int(x) for x in up[4:-1].split(',')]
    dr, dg, _ = [int(x) for x in dn[4:-1].split(',')]
    assert ug > ur and dr > dg, (up, dn)


# ── 조립 — 영상 끝이 잘리지 않는가 (2026-12-01) ─────────────────────────────
def test_no_assembler_truncates_the_video():
    """쇼츠 조립 4경로가 **자르는 옵션**을 홀로 쓰면 안 된다.

    2026-12-01 원인 규명: v1 경로(`report_shorts.py` · `social/voice.py`)는 컷마다 쉼을
    **영상에만** 넣고 음성에는 끝에 한 번만 넣었다. 그래서 영상이 음성보다
    `쉼 × (컷수-1)` 만큼 길었고 `-shortest` 가 그 차이를 **마지막 컷에서** 잘라 냈다
    (결론·CTA 가 날아간다). `shorts_v2.py` 는 같은 이유로 `-t` 를 썼다.

    규칙: 길이는 `-af apad -shortest` 로 맞춘다 — 음성이 모자라면 늘리고, 영상은 안 자른다.
    """
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    bad = []
    for f in ('social/render.py', 'social/voice.py', 'shorts_v2.py', 'report_shorts.py'):
        src = (root / f).read_text(encoding='utf-8')
        calls = [m for m in re.findall(r'\[FF[^\]]*libx264[^\]]*\]|\[_?ff?\(\)[^\]]*libx264[^\]]*\]', src, re.S)]
        calls += re.findall(r'subprocess\.run\(\[[^\]]*libx264[^\]]*\]', src, re.S)
        for c in calls:
            has_apad = "'apad'" in c or '"apad"' in c
            has_short = "'-shortest'" in c or '"-shortest"' in c
            has_t = re.search(r"['\"]-t['\"]", c)
            if has_t:
                bad.append(f'{f}: -t 로 자른다 — 마지막 컷이 날아간다')
            if has_short and not has_apad:
                bad.append(f'{f}: -shortest 단독 — 영상이 음성보다 길면 끝이 잘린다')
            if not (has_apad and has_short):
                bad.append(f'{f}: 길이 맞추기가 `-af apad -shortest` 가 아니다')
    assert bad == [], '\n'.join(bad)


def test_the_image_slot_really_is_the_size_the_code_thinks(tmp_path):
    """`SHOT_W/SHOT_H` 를 손으로 적어 두면 CSS 를 고칠 때마다 어긋난다 (2026-12-02).

    #43 이 바로 그 사고였다 — 슬롯 높이를 900 으로 어림잡았는데 실제는 700 이어서
    24% 잘릴 줄 알았던 히트맵이 39% 잘렸다. 그래서 **브라우저에서 재서** 비교한다.
    컷마다 같은 크기여야 한다는 것도 같이 본다(차니 2: "허용 영역을 고정하라").
    """
    from PIL import Image
    f = tmp_path / 'shot.png'
    Image.new('RGB', (1290, 1700), 'white').save(f)
    seen = []
    with playwright.sync_playwright() as pw:
        b = C9._launch(pw)
        pg = b.new_page(viewport={'width': C9.W, 'height': C9.H}, device_scale_factor=1)
        for say in ('짧은 자막 한 줄입니다.',
                    '자막이 길어져서 세 줄까지 내려가는 날도 있습니다. 그래도 그림 자리는 같아야 합니다.'):
            # 히트맵(hook) 컷은 B안 슬롯이 따로 있다 — 일반 캡처 컷으로 잰다
            h = C9.html(dict(key='breadth', title='시장 폭', say=say,
                             viz=dict(type='shot', path=str(f))), 1, 5, '2026-12-02')
            p = tmp_path / 'c.html'
            p.write_text(h, encoding='utf-8')
            pg.goto(p.as_uri())
            # ⚠️ `.shot` 은 body 에도 붙는 클래스다 — `.viz .shot` 으로 집어야 한다
            box = pg.evaluate("() => { const e = document.querySelector('.viz .shot');"
                              "const r = e.getBoundingClientRect(); return [r.width, r.height]; }")
            seen.append(box)
        b.close()
    for w, h in seen:
        assert abs(w - C9.SHOT_W) <= C9.SHOT_W * 0.03, f'그림 자리 폭 {w} ≠ SHOT_W {C9.SHOT_W}'
        assert abs(h - C9.SHOT_H) <= C9.SHOT_H * 0.03, f'그림 자리 높이 {h} ≠ SHOT_H {C9.SHOT_H}'
    assert abs(seen[0][1] - seen[1][1]) <= 2, f'자막 길이에 따라 그림 자리가 달라진다: {seen}'


def test_the_title_sits_at_the_same_place_on_every_cut_and_cut1_has_index_chips():
    """2026-12-05 차니 — "제목 위치는 항상 고정인 게 맞지 않니?"

    전에는 컷①만 지수 카드 캡처 때문에 머리가 300px 가까이 돼 제목이 아래로 밀렸다.
    캡처를 칩 높이로 줄이면 숫자가 20px 이 돼 못 읽는다 → **같은 숫자로 우리가 그린다.**
    제목 줄 높이가 고정이니 제목도, 그림 자리도 컷마다 같다.
    """
    ix = [dict(name='코스피', pct='-5.0%', tone='dn', spark=[100, 99, 101, 97, 95, 96]),
          dict(name='코스닥', pct='-5.9%', tone='dn', spark=[50, 49, 48, 47, 46, 45])]
    h1 = C9.html(dict(key='hook', title='오늘의 시장', say='코스피 5.0% 급락.', ix=ix,
                      viz=dict(type='heat', rows=[], h=660)), 1, 5, '2026-12-05')
    h2 = C9.html(dict(key='breadth', title='시장 폭', say='짧은 자막입니다.', viz={}), 2, 5, '2026-12-05')
    assert "class='ix2'" in h1 and '-5.0%' in h1 and '<svg' in h1, '지수 칩이 없다'
    assert 'ixbar' not in h1, '옛 캡처 띠가 남아 있다'
    assert "class='head'" in h1 and "class='head'" in h2, '제목 줄이 컷마다 다른 구조다'
    assert "align-items:center;gap:20px;flex:0 0 %(head)dpx" in C9.CSS, \
        '제목 줄 높이가 고정이 아니다 — 컷마다 제목이 튄다'
    # 유입 안내는 **마지막 컷 한 번만** (2026-12-06). 12-17~18 부터 배지 대신 마지막 페이지의 '더 보기' 상자다.
    nd = C9.html(dict(key='rule', title='x', say='짧은 자막입니다.', viz=dict(type='gauge', rows=[])), 5, 5, '2026-12-05')
    assert nd.count('프로필 링크') == 1 and "class='nudge'" not in nd, '마지막 컷의 유입 안내가 한 번이 아니다'
    for key in ('hilo', 'leaders', 'breadth'):
        n = C9.html(dict(key=key, title='x', say='짧은 자막입니다.', viz={}), 3, 5, '2026-12-05')
        assert '프로필 링크' not in n and "class='nudge'" not in n, f'{key} 에 유입 안내가 남아 있다 — CTA 는 끝에 한 번'
    assert '프로필 링크' not in h2


def test_the_nudge_badge_does_not_cover_the_picture(tmp_path, monkeypatch):
    """#71 실물 — 유입 배지가 컷③ **맨 아랫줄 숫자**(전선 -8.9 퍼센트)를 덮고 있었다.

    배지는 그림 위가 아니라 **보조 줄 오른쪽**에 둔다. 그림을 한 픽셀도 가리지 않는다.
    """
    from PIL import Image
    monkeypatch.setattr(C9, 'NUDGE', {'rule': '전체 기록 → 프로필 링크'})      # 12-17 부터 비어 있다. 다시 켜도 그림을 덮지 않아야 한다
    f = tmp_path / 's.png'
    Image.new('RGB', (900, 1200), 'white').save(f)
    h = C9.html(dict(key='rule', title='이번 주 시장 신호', say='짧은 자막입니다.', note='외국인 +6,854억',
                     viz=dict(type='shot', path=str(f))), 5, 5, '2026-12-04')
    viz = h[h.index('<div class="viz">'):h.index('<div class="foot">')]
    # ⚠️ 경로에 'nudge' 가 들어간다(pytest tmp_path 가 테스트 이름을 쓴다) — 클래스로 본다
    assert "class='nudge'" not in viz, f'배지가 아직 그림 칸 안에 있다: {viz[:200]}'
    assert "class='nudge'" in h and 'footrow' in h
    assert 'position:absolute' not in C9.CSS.split('.nudge{')[1][:90], '겹쳐 띄우면 또 가린다'


def test_a_capture_is_never_cut_through_a_line_of_text(tmp_path):
    """#71 실물 — 비율대로 잘라 컷③ 맨 아랫줄이 반으로 잘렸다. 글줄 사이로 당긴다."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        fnt = ImageFont.truetype('/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf', 40)
    except OSError:
        pytest.skip('나눔폰트 없음')
    im = Image.new('RGB', (1290, 2000), 'white')
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((8, 8, 1282, 1992), 16, outline='#E5E7EB', width=3)
    lines = [(60 + 90 * i, 60 + 90 * i + 46) for i in range(21)]
    for top, _ in lines:
        dr.text((60, top), '전선 7종 · 가온전선·대한전선 -8.9 퍼센트', font=fnt, fill='#111111')
    src = tmp_path / 'tall.png'
    im.save(src)
    cut = Image.open(C9._shot_fit(src)).height
    assert not any(t < cut < b for t, b in lines), f'글자 한가운데({cut}px)를 잘랐다'


def test_a_sparse_picture_is_grown_to_fill_its_slot(tmp_path):
    """⭐ 2026-12-15 차니 (5p) "지금은 답 없다 그냥.. 우짜냐".

    `--vz` 는 여태 **줄이는 쪽으로만** 썼다. 그래서 재료가 적은 컷(규칙 게이지 두 줄)은
    가운데에 작게 떠 있고 위아래가 하얗게 남았다. 같은 손잡이를 반대로도 쓴다 —
    키운 뒤 안전영역 검사에 걸리면 그냥 원래대로 되돌린다.
    """
    from playwright import sync_api as playwright

    cut = dict(key='rule', title='내 규칙과 내일', say='코스닥만 신규 매수가 열려 있습니다. '
               '전체 히트맵은 프로필 링크에서 무료.', big='부분 허용',
               big_label='주봉 5주선 · 2026-12-14 금요일 종가 확정', big_tone='flat',
               note='내일 볼 것 — 코스피 금요일 종가 5,017',
               viz=dict(type='gauge', lbl='5주선', basis='2026-12-14',
                        rows=[dict(lab='코스피', gap=-0.47, ok=False, last=5064.3),
                              dict(lab='코스닥', gap=5.36, ok=True, last=707.9)],
                        creed=[('원칙', '지수 주봉 5주선 위에서만 신규 매수 · 10종 분산')]))
    used = "() => { const v = document.querySelector('.viz');" \
           " const ch = [...v.children].filter(e => e.getBoundingClientRect().height > 0);" \
           " const t = Math.min(...ch.map(e => e.getBoundingClientRect().top));" \
           " const b = Math.max(...ch.map(e => e.getBoundingClientRect().bottom));" \
           " return (b - t) / v.getBoundingClientRect().height; }"
    f = tmp_path / 'c.html'
    with playwright.sync_playwright() as pw:
        b = C9._launch(pw)
        pg = b.new_page(viewport={'width': C9.W, 'height': C9.H}, device_scale_factor=1)
        bad = C9._fit_page(pg, cut, 5, 5, '2026-12-15',
                           lambda h, _f=f: (_f.write_text(h, encoding='utf-8'), _f)[1])
        after = pg.evaluate(used)
        pg.set_content(C9.html(cut, 5, 5, '2026-12-15'))
        pg.wait_for_timeout(120)
        before = pg.evaluate(used)
        b.close()
    assert not bad, bad
    assert before < 0.80, f'표본이 이미 꽉 차 있다({before:.0%}) — 이 검사가 아무것도 안 본다'
    assert after > before + 0.1, f'자리를 {before:.0%}만 쓰는데 안 키웠다 (→ {after:.0%})'
    assert after <= 1.001, f'키워 놓고 넘쳤다({after:.0%})'


def test_heatmap_cut_uses_the_big_slot_and_other_cuts_do_not(tmp_path):
    """히트맵 B안(2026-12-18): 히트맵 컷만 여백·제목·자막 자리를 줄여 슬롯을 키운다.

    캡처가 붙은 날(shot)과 못 붙어 직접 그리는 날(heat) 모두 같은 슬롯이어야 하고,
    다른 컷은 기존 안전영역(하단 250 · 우측 144)을 그대로 지켜야 한다."""
    from PIL import Image
    f = tmp_path / 'shot.png'
    Image.new('RGB', (1290, 1700), 'white').save(f)
    heat_shot = dict(key='hook', title='오늘의 시장', say='코스피 2.3% 급등.',
                     note='거래대금 16.9조',
                     ix=[dict(name='코스피', pct='+2.3%', tone='up', spark=[1, 2, 3, 4, 5, 6]),
                         dict(name='코스닥', pct='+1.5%', tone='up', spark=[1, 2, 3, 4, 5, 6])],
                     viz=dict(type='shot', path=str(f), caption='업종 히트맵'))
    heat_drawn = dict(key='hook', title='오늘의 시장', say='짧은 자막입니다.',
                      viz=dict(type='heat', rows=[dict(name='삼성전자', sec='반도체',
                                                       mc=1000.0, ret=2.9)]))
    other = dict(key='breadth', title='시장 폭', say='짧은 자막입니다.',
                 viz=dict(type='shot', path=str(f)))
    assert ' bigslot' in C9.html(heat_shot, 1, 5, '2026-12-17').rsplit('<body class="', 1)[1].split('"')[0]
    assert ' bigslot' in C9.html(heat_drawn, 1, 5, '2026-12-17').rsplit('<body class="', 1)[1].split('"')[0]
    assert 'bigslot' not in C9.html(other, 2, 5, '2026-12-17').rsplit('<body class="', 1)[1].split('"')[0]
    assert C9.HEAT_SLOT_W > C9.SHOT_W and C9.HEAT_SLOT_H > C9.SHOT_H
    assert C9.BOTTOM_SAFE == 250, '다른 컷 하단 안전영역까지 줄였다'
    assert C9.audit([heat_shot, heat_drawn, other], '2026-12-17') == []
    with playwright.sync_playwright() as pw:
        b = C9._launch(pw)
        pg = b.new_page(viewport={'width': C9.W, 'height': C9.H}, device_scale_factor=1)
        p = tmp_path / 'c.html'
        p.write_text(C9.html(heat_shot, 1, 5, '2026-12-17'), encoding='utf-8')
        pg.goto(p.as_uri())
        w, h = pg.evaluate("() => { const e = document.querySelector('.viz .shot');"
                           "const r = e.getBoundingClientRect(); return [r.width, r.height]; }")
        b.close()
    assert abs(w - C9.HEAT_SLOT_W) <= C9.HEAT_SLOT_W * 0.03, f'히트맵 자리 폭 {w}'
    assert abs(h - C9.HEAT_SLOT_H) <= C9.HEAT_SLOT_H * 0.03, f'히트맵 자리 높이 {h}'
