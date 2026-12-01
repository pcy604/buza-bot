# -*- coding: utf-8 -*-
"""시황 쇼츠 v2 (2026-11-30) — 대시보드 캡처를 붙이던 v1(검사 38점, 차니 '쪽팔린 수준')을 버리고 화면을 직접 그린다.

검사(독립 Claude Code 리뷰) 지적 → 이 판의 원칙
  · '왜' 0점        → 2번째 컷이 '왜 올랐나/내렸나' — 기사 제목에서 원인 구절만 뽑고 출처(언론사)를 붙인다. 숫자는 기사에서 가져오지 않는다
  · 캡처가 작다     → 캡처 0장. 업종·수급·시장 폭을 1080 폭 막대·큰 숫자로 직접 그린다
  · 숫자 나열 낭독  → 컷마다 한 메시지, 음성은 70자 안팎 말투 문장(시세판 읽기 금지)
  · 안전 영역       → 위 280·아래 440·오른쪽 144px 비움(유튜브·릴스 UI)
  · 자막 싱크       → 문장 단위 자막(음성 길이 비례 배분)
  · 끝 4초 무음     → 영상 길이 = 음성 길이, 음량 -14 LUFS
  · 색              → 한국 관례: 상승 빨강 · 하락 파랑
사용: python shorts_v2.py kr [out_dir]   (발행된 최신 판으로 mp4)
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from social import frame as FR   # noqa: E402  (한글 폰트)
from social import voice as VO   # noqa: E402

W, H = 1080, 1920
X0, X1 = 72, 936                 # 오른쪽 144px = 좋아요·댓글 버튼 자리
Y_TOP, Y_SUB, Y_BOT = 290, 1190, 1480
BG, CARD, LINE = (12, 15, 21), (24, 29, 39), (45, 52, 66)
INK, INK2, INK3 = (245, 247, 250), (170, 178, 190), (110, 118, 130)
UP, DN, GOLD = (240, 72, 72), (72, 132, 246), (250, 204, 21)
BRAND = 'STOCK STUDIAN'
_EMO = re.compile(r'[\U0001F000-\U0001FAFF☀-➿️]')


def wrap(d, text: str, font, width: int) -> list:
    """어절(공백) 단위 줄바꿈 — FR._wrap 은 글자 단위라 '끝까/지' 처럼 끊겼다(검사 지적)."""
    out, cur = [], ''
    for w in str(text).split():
        t = (cur + ' ' + w).strip()
        if cur and d.textlength(t, font=font) > width:
            out.append(cur)
            cur = w
        else:
            cur = t
    return out + ([cur] if cur else [])


def F(sz, bold=True):
    return FR._font(sz, bold)


def _col(v):
    return UP if v > 0 else DN if v < 0 else INK2


def _pct(v, nd=1):
    return f"{v:+.{nd}f}%"


# ── 재료 파싱 (narrative 문자열 → 숫자) ─────────────────────────────────────────
def parse_items(s: str) -> list:
    """'🔺전선 +10.3% · 🔻의료용품 -2.6%' → [('전선', 10.3), ...]"""
    out = []
    for m in re.finditer(r'([^\s·🔺🔻:|]+(?:\s[^\s·🔺🔻:|+\-]+)*)\s([+\-]\d+(?:\.\d+)?)%', _EMO.sub('', str(s or ''))):
        out.append((m.group(1).strip(), float(m.group(2))))
    return out


def _won(x: str) -> float:
    """'+2.9조' '-691억' '+2,821억' → 억 단위."""
    m = re.match(r'([+\-]?[\d,.]+)(조|억)', x.replace(' ', ''))
    if not m:
        return 0.0
    v = float(m.group(1).replace(',', ''))
    return v * 10000 if m.group(2) == '조' else v


def parse_flow(s: str) -> dict:
    line = (str(s or '').split('\n') + [''])[0]
    mk = line.split()[0] if line else ''
    out = {}
    for who in ('외국인', '기관', '개인'):
        m = re.search(who + r'\s*([+\-][\d,.]+(?:조|억))', _EMO.sub('', line))
        if m:
            out[who] = (_won(m.group(1)), m.group(1))
    return dict(market=mk, who=out)


_CAUSE = re.compile(r'^(?:[^,:]{1,12}[,:]\s*)?(.{3,28}?)(?:에|로|으로|속)\s*(?:\S+\s){0,2}?(급등|상승|반등|강세|랠리|급락|하락|약세|조정|폭락|혼조)')


def causes(n: dict, up: bool) -> list:
    """원인 2개까지 — (원인 문장, 출처). 해설(근거 번호 통과)이 있으면 그것, 없으면 기사 제목에서 '…에 급등' 의 앞부분만.
    기사 속 숫자는 쓰지 않는다(11-30 기사 '6.21% 급등'이 실제 +4.9%와 달랐다 — 출처 시점·장중 값일 수 있음)."""
    out = []
    ex = re.sub(r'\[\d+\]', '', str(n.get('explain') or '')).strip()
    if ex:
        srcs = []
        for w in n.get('why') or []:
            m = re.search(r'—\s*([^(]+?)\s*\(', str(w))
            if m:
                srcs.append(m.group(1).strip())
        for sen in [x.strip() for x in re.split(r'(?<=다\.)\s*', ex) if x.strip()][:2]:
            out.append((sen.rstrip('.'), sen, srcs[0] if srcs else ''))
        return out
    seen = set()
    for w in n.get('why') or []:
        m = re.search(r'“(.+?)”\s*—\s*([^(]+?)\s*\(', str(w))
        if not m:
            continue
        title, src = m.group(1), m.group(2).strip()
        c = _CAUSE.search(title)
        if not c:
            continue
        cause = re.sub(r'[\d.,]+%?', '', c.group(1)).strip(' ,·…')
        if len(cause) < 3 or cause in seen:
            continue
        seen.add(cause)
        out.append((cause, f"{src}{'은' if _has_jong(src) else '는'} {cause}{'을' if _has_jong(cause) else '를'} "
                           f"{'상승' if up else '하락'} 원인으로 꼽았다.", src))
        if len(out) >= 2:
            break
    return out


def _say_won(eok: float) -> str:
    """억 단위 → '2조 9천억' '6,900억'(읽기용)."""
    a = abs(eok)
    if a >= 10000:
        jo, rest = int(a // 10000), int(round(a % 10000, -3))
        return f"{jo}조" + (f" {rest // 1000}천억" if rest else '')
    return f"{int(round(a, -2)):,}억"


def _and(ws: list) -> str:
    """['기관','개인'] → '기관과 개인'."""
    out = ws[0]
    for a, b in zip(ws, ws[1:]):
        out += ('과 ' if _has_jong(a) else '와 ') + b
    return out


def _has_jong(w: str) -> bool:
    ch = w.strip()[-1:] or 'a'
    return '가' <= ch <= '힣' and (ord(ch) - 0xAC00) % 28 != 0


# ── 그리기 ──────────────────────────────────────────────────────────────────
def canvas(title: str, step: int, total: int, date: str):
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((X0, Y_TOP - 70), BRAND, font=F(28), fill=GOLD)
    d.text((X0 + 270, Y_TOP - 70), date, font=F(28, False), fill=INK3)
    for i in range(total):                      # 진행 점
        d.rounded_rectangle((X1 - (total - i) * 34, Y_TOP - 62, X1 - (total - i) * 34 + 24, Y_TOP - 54), 4,
                            fill=GOLD if i < step else LINE)
    d.text((X0, Y_TOP), title, font=F(84), fill=INK)
    return im, d


def subtitle(im, text: str):
    d = ImageDraw.Draw(im)
    lines = wrap(d, text, F(48), X1 - X0 - 48)[:3]
    h = 30 + 66 * len(lines)
    y = Y_BOT - h
    d.rounded_rectangle((X0 - 8, y, X1, Y_BOT), 22, fill=(0, 0, 0))
    for i, ln in enumerate(lines):
        d.text((X0 + 20, y + 18 + i * 66), ln, font=F(48), fill=INK)
    return im


def bars(d, items: list, y: int, label_w=380, row=128, mx=None):
    """가로 막대(오른쪽 = 크기). 상승 빨강 · 하락 파랑. mx 를 넘기면 여러 묶음이 같은 자로 그려진다."""
    mx = mx or max([abs(v) for _, v in items] + [0.1])
    span = X1 - X0 - label_w - 200
    for i, (name, v) in enumerate(items):
        yy = y + i * row
        nm = name if d.textlength(name, font=F(56)) <= label_w - 20 else name[:5] + '…'
        d.text((X0, yy + 10), nm, font=F(56), fill=INK)
        L = max(8, int(span * abs(v) / mx))
        d.rounded_rectangle((X0 + label_w, yy + 10, X0 + label_w + L, yy + 86), 12, fill=_col(v))
        d.text((X0 + label_w + L + 16, yy + 14), _pct(v), font=F(52), fill=_col(v))
    return y + row * len(items)


# ── 컷 ────────────────────────────────────────────────────────────────────────
def cuts(rec: dict) -> list:
    """[(그리기 함수, 음성 문장 목록)] — 음성 문장 = 자막."""
    kind = rec.get('kind')
    f = rec.get('facts') or {}
    n = f.get('narrative') or {}
    ix = {x.get('sym'): x for x in f.get('indices') or []}
    heads = ('^KS11', '^KQ11') if kind == 'kr' else ('^GSPC', '^IXIC', '^DJI')
    idx = [ix[s] for s in heads if s in ix and ix[s].get('d1') is not None]
    lead = idx[0] if idx else {}
    up = (lead.get('d1') or 0) >= 0
    date = str(rec.get('date') or '')
    mk = '한국' if kind == 'kr' else '미국'
    C = []

    # ① 훅 — 지수 크게 + 장중 흐름 한 줄
    m = re.search(r'장중\s*([+\-]?[\d.]+)%까지\s*(밀렸다가|올랐다가)', n.get('summary', ''))
    intr = (f"장중 {'저점' if m.group(2) == '밀렸다가' else '고점'} {float(m.group(1)):+.1f}% → 마감 {_pct(lead.get('d1', 0))}" if m else '')

    def d1(im, d):
        y = Y_TOP + 130
        for x in idx:
            d.text((X0, y), x.get('name', '') + (f"  {x['close']:,.2f}" if x.get('close') else ''), font=F(60), fill=INK2)
            d.text((X0, y + 70), _pct(x['d1']), font=F(200), fill=_col(x['d1']))
            y += 330 if len(idx) <= 2 else 250
        if intr:
            d.text((X0, y + 10), intr, font=F(52), fill=GOLD)
    s1 = [f"{mk} 증시, {lead.get('name', '')} {abs(lead.get('d1', 0)):.1f}% {'급등' if lead.get('d1', 0) >= 2 else '상승' if up else '급락' if lead.get('d1', 0) <= -2 else '하락'}."]
    if intr:
        lo = float(m.group(1))
        s1.append(f"장중 {abs(lo):.1f}%까지 {'상승폭을 줄였다가' if m.group(2) == '밀렸다가' else '올랐다가'} "
                  f"{'끝까지 치고 올라갔다.' if up else '결국 밀려 마감했다.'}")
    C.append(('오늘의 시장', d1, s1))

    # ② 왜 — 원인 + 출처
    cs = causes(n, up)
    fl = parse_flow(n.get('flow'))
    who = fl.get('who') or {}
    sec = parse_items((n.get('sector') or '').split('\n테마')[0])
    ups = sorted([x for x in sec if x[1] > 0], key=lambda x: -x[1])[:3]
    dns = sorted([x for x in sec if x[1] < 0], key=lambda x: x[1])[:2]
    lead_sec = ups if up else dns
    big = max(who.items(), key=lambda kv: abs(kv[1][0])) if who else None
    ev = []                                            # 숫자로 확인 — 원인 문장을 뒷받침하는 오늘 수치
    if big:
        ev.append((f"{big[0]} 순{'매수' if big[1][0] > 0 else '매도'}", big[1][1].lstrip('+-'), UP if big[1][0] > 0 else DN))
    for k, (v, txt) in who.items():                  # 3주체 순매수 — 원인 문장 옆 같은 날 사실(해석은 붙이지 않는다)
        if big and k != big[0]:
            ev.append((k, txt.lstrip('+'), _col(v)))
    if cs:
        def d2(im, d):
            y = Y_TOP + 140
            for i, (sen, _say, src) in enumerate(cs):
                lines = wrap(d, sen, F(66), X1 - X0 - 130)[:4]
                h = 60 + 88 * len(lines) + 70
                d.rounded_rectangle((X0, y, X1, y + h), 26, fill=CARD)
                d.text((X0 + 34, y + 30), f"{i + 1}", font=F(56), fill=GOLD)
                for j, ln in enumerate(lines):
                    d.text((X0 + 100, y + 30 + j * 88), ln, font=F(66), fill=INK)
                if src:
                    d.text((X0 + 100, y + 30 + len(lines) * 88 + 10), f"출처 · {src}", font=F(40, False), fill=INK3)
                y += h + 28
            if ev:
                d.text((X0, y + 20), '숫자로 확인', font=F(44), fill=INK3)
                cw = (X1 - X0 - 24 * (min(len(ev), 3) - 1)) // min(len(ev), 3)
                for k, (lab, val, colr) in enumerate(ev[:3]):
                    x = X0 + k * (cw + 24)
                    d.rounded_rectangle((x, y + 90, x + cw, y + 300), 24, fill=CARD)
                    d.text((x + 28, y + 115), lab, font=F(40, False), fill=INK2)
                    d.text((x + 28, y + 180), val, font=F(72 if len(ev) > 2 else 84), fill=colr)
        s2 = [c[1] for c in cs]
        if big:
            opp = [k for k, (v, _) in who.items() if (v > 0) != (big[1][0] > 0)]
            s2.append(f"수급은 {big[0]}{'이' if _has_jong(big[0]) else '가'} {_say_won(big[1][0])} 어치 "
                      f"{'순매수' if big[1][0] > 0 else '순매도'}" + (f", {_and(opp)}{'은' if _has_jong(opp[-1]) else '는'} 반대였다." if opp else '였다.'))
        C.append(('왜 올랐나' if up else '왜 내렸나', d2, s2))

    # ③ 업종
    if ups or dns:
        def d3(im, d):
            y = Y_TOP + 150
            d.text((X0, y), '오른 업종', font=F(46), fill=INK3)
            mx = max([abs(v) for _, v in ups + dns] + [0.1])
            y = bars(d, ups, y + 70, mx=mx)
            if dns:
                d.text((X0, y + 40), '내린 업종', font=F(46), fill=INK3)
                bars(d, dns, y + 110, mx=mx)
        say = (f"업종별로는 {lead_sec[0][0]}{'이' if _has_jong(lead_sec[0][0]) else '가'} {abs(lead_sec[0][1]):.0f}% 넘게 "
               f"{'오르며' if up else '내리며'} 가장 강했다." if lead_sec else '')
        if len(lead_sec) > 1:
            say2 = f"{lead_sec[1][0]}도 {abs(lead_sec[1][1]):.0f}%대로 뒤를 이었다."
        else:
            say2 = ''
        C.append(('업종', d3, [x for x in (say, say2) if x]))

    # ④ 수급(한국) · 돈이 몰린 종목
    top_val = re.search(r'거래대금 1위\s*(\S+)\s*([+\-][\d.]+)%\s*\(([^)]+)\)', n.get('stocks', ''))
    if who:
        def d4(im, d):
            y = Y_TOP + 150
            d.text((X0, y), f"{fl.get('market', '')} 순매수", font=F(46), fill=INK3)
            mx = max(abs(v) for v, _ in who.values()) or 1
            mid = (X0 + X1) // 2 + 40
            for i, (k, (v, txt)) in enumerate(who.items()):
                yy = y + 80 + i * 140
                d.text((X0, yy + 10), k, font=F(58), fill=INK)
                L = int((X1 - mid - 150) * abs(v) / mx)
                if v >= 0:
                    d.rounded_rectangle((mid, yy + 8, mid + max(L, 8), yy + 86), 12, fill=UP)
                else:
                    d.rounded_rectangle((mid - max(L, 8), yy + 8, mid, yy + 86), 12, fill=DN)
                d.text((mid + (max(L, 8) + 14 if v >= 0 else 14), yy + 12), txt, font=F(52), fill=_col(v))
            d.line((mid, y + 70, mid, y + 80 + 3 * 140), fill=LINE, width=3)
            if top_val:
                yy = y + 80 + 3 * 140 + 50
                d.rounded_rectangle((X0, yy, X1, yy + 180), 24, fill=CARD)
                d.text((X0 + 30, yy + 22), '거래대금 1위', font=F(42, False), fill=INK3)
                d.text((X0 + 30, yy + 80), top_val.group(1), font=F(66), fill=INK)
                d.text((X0 + 520, yy + 80), f"{float(top_val.group(2)):+.1f}%", font=F(66), fill=_col(float(top_val.group(2))))
        opp = [k for k, (v, _) in who.items() if (v > 0) != (big[1][0] > 0)]
        s4 = [f"{big[0]}{'이' if _has_jong(big[0]) else '가'} {_say_won(big[1][0])} 어치를 {'사들였고' if big[1][0] > 0 else '팔았고'}"
              + (f", {_and(opp)}{'은' if _has_jong(opp[-1]) else '는'} "
                 f"{'팔았다' if big[1][0] > 0 else '샀다'}." if opp else '.')]
        if top_val:
            s4.append(f"거래대금 1위는 {top_val.group(1)}, {abs(float(top_val.group(2))):.0f}% {'올랐다' if float(top_val.group(2)) > 0 else '내렸다'}.")
        C.append(('누가 샀나', d4, s4[1:] if (cs and len(s4) > 1) else s4))

    # ⑤ 시장 폭
    b = re.search(r'상승\s*([\d,]+)\s*·\s*하락\s*([\d,]+)', n.get('breadth', ''))
    if b:
        upn, dnn = int(b.group(1).replace(',', '')), int(b.group(2).replace(',', ''))
        r = upn / max(upn + dnn, 1) * 100
        ms = re.search(r'종목\s*(\d+)%가 올랐', n.get('summary', ''))
        if ms:
            r = float(ms.group(1))

        def d5(im, d):
            y = Y_TOP + 150
            d.text((X0, y), '오른 종목 비율' + (' (시총 상위 유니버스)' if ms else ''), font=F(50), fill=INK2)
            d.text((X0, y + 60), f"{r:.0f}%", font=F(230), fill=_col(r - 50))
            d.text((X0, y + 370), '전체 상장 종목', font=F(42), fill=INK3)
            yb = y + 430
            Lw = int((X1 - X0) * upn / max(upn + dnn, 1))
            d.rounded_rectangle((X0, yb, X0 + Lw, yb + 64), 12, fill=UP)
            d.rounded_rectangle((X0 + Lw + 6, yb, X1, yb + 64), 12, fill=DN)
            d.text((X0, yb + 80), f"상승 {upn:,}", font=F(52), fill=UP)
            tw = d.textlength(f"하락 {dnn:,}", font=F(52))
            d.text((X1 - tw, yb + 80), f"하락 {dnn:,}", font=F(52), fill=DN)
            hl = re.search(r'신고가\s*(\d+)\s*·\s*신저가\s*(\d+)', n.get('breadth', ''))
            if hl:
                d.text((X0, yb + 180), f"이번 주 52주 신고가 {hl.group(1)} · 신저가 {hl.group(2)}", font=F(48, False), fill=INK2)
        s5 = [f"종목 {r:.0f}%가 {'오른 고른 상승이었다.' if r >= 65 else '내린 약한 장이었다.' if r <= 35 else '올랐다.'}"]
        hl = re.search(r'신저가가 더 많은 주\s*(\d+)주째', n.get('breadth', ''))
        if hl and up:
            s5.append(f"다만 신저가가 신고가보다 많은 주는 {hl.group(1)}주째 이어지고 있다.")
        C.append(('시장 폭', d5, s5))

    # ⑥ 아웃트로
    def d6(im, d):
        d.text((X0, Y_TOP + 220), BRAND, font=F(110), fill=GOLD)
        d.text((X0, Y_TOP + 380), '공개 규칙 · 공개 원장', font=F(64), fill=INK)
        d.text((X0, Y_TOP + 470), '매일 장 마감을 숫자로 기록합니다', font=F(52), fill=INK)
        d.text((X0, Y_TOP + 600), '원본 수치는 프로필 링크', font=F(52, False), fill=INK2)
        d.text((X0, Y_TOP + 760), '과거 데이터 기반 기록이며 투자 권유가 아닙니다', font=F(38, False), fill=INK3)
    C.append(('', d6, ['원본 수치는 프로필 링크에서 확인하세요.']))
    return C, date


# ── 음성·조립 ────────────────────────────────────────────────────────────────
def spoken(s: str) -> str:
    import report_shorts as RS
    s = re.sub(r'%p', '퍼센트포인트', s)
    return RS.speak(s)


def build(rec: dict, out_dir: Path) -> Path:
    import report_shorts as RS
    out_dir.mkdir(parents=True, exist_ok=True)
    C, date = cuts(rec)
    FF = VO.ffmpeg()
    segs, wavs = [], []                         # (png, 초)
    for i, (title, draw, sents) in enumerate(C):
        w = out_dir / f"c{i:02d}.wav"
        if os.environ.get('SHORTS_NOTTS'):        # 로컬 화면 점검용(음성 서버 막힘) — 글자 수 × 0.13초 무음
            subprocess.run([FF, '-y', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t',
                            f"{0.13 * len(' '.join(sents)):.2f}", str(w)], check=True, capture_output=True)
        else:
            RS.tts(spoken(' '.join(sents)), w, FF)
        tr = w.with_name(w.stem + '_t.wav')       # 2026-11-30 검사: 컷 사이 1.0~1.4초 쉼이 '날티' — 앞뒤 무음을 깎는다
        subprocess.run([FF, '-y', '-i', str(w), '-af',
                        'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
                        'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
                        'silenceremove=stop_periods=-1:stop_duration=0.35:stop_threshold=-45dB', str(tr)], check=True, capture_output=True)
        if VO.wav_sec(tr) > 0.5:
            w = tr
        dur = VO.wav_sec(w) + 0.2
        wavs.append(w)
        tot = sum(len(x) for x in sents) or 1
        for j, sen in enumerate(sents):          # 문장 자막 — 글자 수 비례로 시간 배분
            im, d = canvas(title, i + 1, len(C), date)
            draw(im, d)
            subtitle(im, sen)
            p = out_dir / f"c{i:02d}_{j}.png"
            im.save(p)
            segs.append((p, dur * len(sen) / tot))
    lst = out_dir / '_a.txt'
    lst.write_text('\n'.join(f"file '{w.as_posix()}'\nfile '{_sil(out_dir, FF).as_posix()}'" for w in wavs))
    allwav = out_dir / 'all.wav'
    raw = out_dir / 'raw.wav'
    subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-ar', '44100', str(raw)], check=True, capture_output=True)
    # 2026-11-30 한 번에 거는 loudnorm 은 짧은 음성에서 -19 LUFS 에 그쳤다 → 측정 후 이득을 정확히 더하고 리미터
    m = subprocess.run([FF, '-i', str(raw), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    li = re.findall(r'I:\s*(-?[\d.]+) LUFS', m)
    gain = (-14.0 - float(li[-1])) if li else 0.0
    subprocess.run([FF, '-y', '-i', str(raw), '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89', '-ar', '44100', str(allwav)],
                   check=True, capture_output=True)
    total = VO.wav_sec(allwav)
    scale = total / sum(s for _, s in segs)      # 영상 = 음성 길이에 정확히
    fl = out_dir / '_v.txt'
    fl.write_text('\n'.join(x for p, s in segs for x in (f"file '{p.as_posix()}'", f"duration {s * scale:.3f}"))
                  + f"\nfile '{segs[-1][0].as_posix()}'")
    out = out_dir / f"sihwang_{rec.get('kind')}_{date}.mp4"
    subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(fl), '-i', str(allwav), '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '160k',
                    '-af', 'apad', '-shortest',
                    str(out)], check=True, capture_output=True)
    print(f"쇼츠 v2 {total:.0f}초 · 컷 {len(C)} · 음성 {RS._ENGINE['name']} · {out}")
    return out


def _sil(out_dir: Path, FF: str) -> Path:
    p = out_dir / '_sil.wav'
    if not p.exists():
        subprocess.run([FF, '-y', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', '0.2', str(p)], check=True, capture_output=True)
    return p


if __name__ == '__main__':
    import report_album as RA
    kind = sys.argv[1] if len(sys.argv) > 1 else 'kr'
    rec = json.load(open(sys.argv[3], encoding='utf-8')) if len(sys.argv) > 3 else RA.load(kind)
    build(rec, Path(sys.argv[2] if len(sys.argv) > 2 else '/tmp/shorts_v2'))
