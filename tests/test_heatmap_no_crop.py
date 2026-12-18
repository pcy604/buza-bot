"""히트맵 캡처 하단 잘림 회귀 방지 (2026-12-18 review-shorts-kr f_01 실물).

하단 업종 타일이 경계 아래로 잘린 원인은 _shot_fit 의 위쪽 자르기였다.
히트맵 슬롯으로 온 캡처는 자르지 않고 통째로 들어가야 한다.
"""
from pathlib import Path

from PIL import Image

from social import card9


def _tall_png(tmp_path):
    p = tmp_path / 'card_m_heatmap.png'
    Image.new('RGB', (800, 1600), 'white').save(p)
    return p


def test_heatmap_slot_not_cropped(tmp_path):
    p = _tall_png(tmp_path)
    out = card9._shot_fit(p, (card9.HEAT_SLOT_W, card9.HEAT_SLOT_H),
                          crop=False)
    assert Path(out) == p


def test_shot_heatmap_uses_original(tmp_path):
    p = _tall_png(tmp_path)
    html = card9._shot(p, slot=(card9.HEAT_SLOT_W, card9.HEAT_SLOT_H))
    assert p.name in html
    assert '_fit' not in html
