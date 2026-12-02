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
    """사이트 시각 자료 4종(히트맵·30일 막대·주간 신고/신저가·주도 테마)이 안전영역을 안 넘는가."""
    cuts = cuts_of(CASES[name])
    kinds = {c['viz'].get('type') for c in cuts}
    assert {'heat', 'b30', 'hilo', 'leaders', 'gauge'} <= kinds, kinds
    assert C9.audit(cuts, '2026-11-30') == []


@pytest.mark.parametrize('name', list(CASES))
def test_every_cut_has_the_watermark(name):
    """캡처·공유될 때 출처가 남아야 한다 — 모든 컷에 배지(2026-11-30 차니)."""
    cs = cuts_of(CASES[name])
    for i, c in enumerate(cs, 1):
        h = C9.html(c, i, len(cs), '2026-11-30')
        assert 'class="wm"' in h and C9.SITE in h, f'컷{i} 에 배지가 없다'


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
            h = C9.html(dict(key='hook', title='오늘의 시장', say=say,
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


def test_cut1_carries_the_contrast_badge_and_mid_cuts_carry_a_nudge():
    """차니 4 — 첫 3초 대비 숫자 · 중간 컷 유입 배지. 둘 다 그림 **위에 겹쳐** 세로를 안 먹는다."""
    h = C9.html(dict(key='hook', title='오늘의 시장', say='코스피 1.1% 상승. 코스닥도 0.3% 상승.',
                     badge=[('코스피', '+1.1%', 'up'), ('오른 종목', '44%', 'dn')],
                     viz=dict(type='heat', rows=[], h=660)), 1, 5, '2026-12-02')
    assert "class='hookbar'" in h and '+1.1%' in h and '44%' in h
    assert 'position:absolute' in C9.CSS.split('.hookbar{')[1][:80], '배지가 겹치지 않으면 세로를 먹는다'
    for key in ('hilo', 'leaders'):
        g = C9.html(dict(key=key, title='x', say='짧은 자막입니다.', viz={}), 3, 5, '2026-12-02')
        assert "class='nudge'" in g and '프로필 링크' in g, key
    g = C9.html(dict(key='breadth', title='x', say='짧은 자막입니다.', viz={}), 2, 5, '2026-12-02')
    assert "class='nudge'" not in g, '모든 컷에 배지를 달면 배지가 아니라 배경이 된다'


def test_a_video_filter_does_not_eat_the_frame_durations(tmp_path):
    """2026-12-02 — 느린 줌(zoompan)을 넣었더니 **24.6초 영상이 3.4초**로 나왔다.

    concat 데먹서는 사진마다 `duration` 으로 체류 시간을 주는데 zoompan 은 입력 PTS 를 버리고
    `d` 프레임씩만 내보낸다. 로그는 '음성 길이'를 찍고 있어서 아무도 몰랐다.
    → 필터 앞에 `fps` 를 두어 실제 프레임을 채운다. 실제 ffmpeg 로 확인한다.
    """
    import shutil
    import subprocess
    from PIL import Image
    ff = shutil.which('ffmpeg')
    fp = shutil.which('ffprobe')
    if not (ff and fp):
        pytest.skip('ffmpeg 없음')
    pngs = []
    for i in range(4):
        f = tmp_path / f'{i}.png'
        Image.new('RGB', (216, 384), '#fff' if i % 2 else '#eee').save(f)
        pngs.append(f)
    lst = tmp_path / 'v.txt'
    lst.write_text('\n'.join(x for p in pngs for x in (f"file '{p.as_posix()}'", 'duration 3.0'))
                   + f"\nfile '{pngs[-1].as_posix()}'", encoding='utf-8')
    out = tmp_path / 'o.mp4'
    import social.render as R
    zp = 0.035
    vf = (f"fps=30,zoompan=z='min(1+{zp}*on/360,{1 + zp:.3f})':d=1"
          f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=216x384:fps=30")
    subprocess.run([ff, '-y', '-f', 'concat', '-safe', '0', '-i', str(lst),
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '32',
                    '-pix_fmt', 'yuv420p', '-r', '30', '-vf', vf, str(out)],
                   capture_output=True, check=True)
    sec = float(subprocess.run([fp, '-v', 'error', '-show_entries', 'format=duration',
                                '-of', 'csv=p=0', str(out)],
                               capture_output=True, text=True).stdout.strip())
    assert sec >= 11.0, f'12초짜리가 {sec:.2f}초로 나왔다 — 필터가 체류 시간을 먹는다'
    from pathlib import Path as _P
    src = _P(R.__file__).read_text(encoding="utf-8")
    assert 'fps=30,zoompan' in src, 'zoompan 앞에 fps 가 없으면 영상이 통째로 잘린다'
    assert 'format=duration' in src, '만든 영상의 실제 길이를 재지 않는다'


def test_the_finished_video_is_as_long_as_the_voice(tmp_path):
    """2026-12-02 — 로그는 27.9초인데 파일은 **33.3초**였다. 마지막 화면이 5초 넘게
    소리 없이 멈춰 있었다는 뜻이다(concat 목록 끝의 반복 프레임).

    `-t` 로 자르면 마지막 컷(결론·CTA)이 날아가므로, **재서 체류 시간을 줄여 다시 만든다.**
    여기서는 그 되먹임이 소스에 있는지와, 길이 재기가 경로를 추측하지 않는지를 본다.
    """
    from pathlib import Path as _P
    import social.render as R
    src = _P(R.__file__).read_text(encoding='utf-8')
    assert "scale *= total / vsec" in src, '길이가 어긋나도 다시 만들지 않는다'
    assert 'def media_sec' in src and 'Duration:' in src, \
        'ffprobe 가 없을 때 ffmpeg 자신에게 묻는 길이 없다'
    # ffprobe 는 **찾아서** 쓴다 — 경로를 치환으로 만들면 imageio 바이너리에서 못 찾는다
    assert "shutil.which('ffprobe')" in src
    # (설명 주석에는 그 틀린 방법이 '하지 말 것' 으로 적혀 있다 — 실행되는 줄만 본다)
    body = [ln for ln in src.splitlines()
            if ".replace('ffmpeg', 'ffprobe')" in ln and not ln.lstrip().startswith(('#', '⚠', '`'))]
    assert not body, body


def test_every_cut_shows_up_at_the_time_it_was_planned_for(tmp_path):
    """#58 실물 — 영상 끝에 마지막 화면이 **9초**나 걸려 있고 컷④가 화면에서 사라졌다.

    원인은 concat 목록 끝의 '마지막 파일 한 번 더' 관용구다. 옛 ffmpeg 는 마지막 `duration` 을
    무시해서 그 줄이 필요했지만, 지금은 지킨다 — 적으면 그 duration 만큼 **더** 붙는다.
    길이만 재면 이걸 못 잡는다(전체를 줄여서 맞추면 숫자는 맞고 컷은 밀린다).
    그래서 **각 컷이 제 시각에 화면에 있는지**를 픽셀로 본다.
    """
    import shutil
    import subprocess
    from pathlib import Path as _P
    from PIL import Image
    ff, fp = shutil.which('ffmpeg'), shutil.which('ffprobe')
    if not (ff and fp):
        pytest.skip('ffmpeg 없음')
    cols = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]
    pngs = []
    for i, c in enumerate(cols):
        f = tmp_path / f'{i}.png'
        Image.new('RGB', (216, 384), c).save(f)
        pngs.append(f)
    lst = tmp_path / 'v.txt'
    lst.write_text('\n'.join(x for p in pngs
                             for x in (f"file '{p.as_posix()}'", 'duration 2.0'))
                   + f"\nfile '{pngs[-1].as_posix()}'", encoding='utf-8')
    out = tmp_path / 'o.mp4'
    # ⚠️ **음성을 같이 넣어야 production 과 같은 모양이다** (2026-12-02 실측).
    #   `-af apad -shortest` 가 목록 끝 반복 프레임의 꼬리를 잘라 준다 — 음성 없이 재면
    #   그 꼬리가 그대로 남아(10초짜리가 11.97초) 엉뚱한 결론이 나온다.
    subprocess.run([ff, '-y', '-f', 'concat', '-safe', '0', '-i', str(lst),
                    '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '0', '-pix_fmt', 'yuv420p',
                    '-r', '30', '-s', '216x384', '-af', 'apad', '-shortest',
                    '-c:a', 'aac', '-b:a', '64k', str(out)], capture_output=True, check=True)
    sec = float(subprocess.run([fp, '-v', 'error', '-show_entries', 'format=duration',
                                '-of', 'csv=p=0', str(out)], capture_output=True, text=True).stdout.strip())
    # 길이 자체는 여기서 따지지 않는다 — concat 꼬리는 음성 길이·필터와 맞물려
    #   모양이 달라지고(실측), 그건 production 에서 `media_sec` 와 `_check_cuts` 가 본다.
    #   여기서 보는 건 **컷이 제 시각에 있는가** 하나다. 잘리지만 않으면 된다.
    assert sec >= 9.7, f'10초짜리가 {sec:.2f}초 — 뒤가 잘렸다'
    for i in range(5):
        t = i * 2.0 + 1.0
        f = tmp_path / f't{i}.png'
        subprocess.run([ff, '-v', 'error', '-ss', str(t), '-i', str(out),
                        '-frames:v', '1', str(f), '-y'], check=True)
        got = Image.open(f).convert('RGB').getpixel((108, 192))
        near = all(abs(a - b) <= 6 for a, b in zip(got, cols[i]))
        assert near, f'{t}초에 컷{i + 1} 이 아니라 {got} 이 보인다(컷이 밀렸다)'
    # (반복 줄은 **있어야** 한다 — 빼면 마지막 duration 이 무시돼 컷⑤가 사라진다. #60 실측.
    #  여기서는 반복 없이도 컷이 밀리지 않는지를 보는 게 아니라, **실제 영상에서 컷 위치를
    #  확인하는 장치가 코드에 있는지**를 본다 — 길이만 재면 이 사고를 못 잡기 때문이다.)
    src = _P(__import__('social.render', fromlist=['x']).__file__).read_text(encoding='utf-8')
    assert 'def _check_cuts' in src and '_check_cuts(FF, mp4' in src, \
        '만든 영상에서 컷 위치를 확인하지 않는다'
