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
                 big_tone=c.big_tone, note=c.note, viz=c.viz) for c in SC.build(fa).cuts]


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
    """자막 = 음성 문장. 무음으로 보는 사람이 많다."""
    cs = cuts_of(CASES['급등·부분허용'])
    h = C9.html(cs[0], 1, len(cs), '2026-11-30')
    assert cs[0]['say'].replace('&', '&amp;') in h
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
    """넘치면 영상을 만들지 않고 멈춘다 — 조용히 잘린 영상이 나가는 것보다 낫다."""
    cs = cuts_of(CASES['급등·부분허용'])[:1]
    cs[0]['say'] = '아주 긴 자막을 억지로 넣어 본다. ' * 12
    with pytest.raises(C9.Overflow):
        C9.shoot(cs, tmp_path, '2026-11-30', frames=False)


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
    """시장 폭 띠·수급 발산막대 — 새 그림 두 개가 안전영역을 안 넘는가."""
    cuts = cuts_of(CASES[name])
    kinds = {c['viz'].get('type') for c in cuts}
    assert 'stack' in kinds and 'flow' in kinds, kinds
    assert C9.audit(cuts, '2026-11-30') == []
