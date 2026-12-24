# -*- coding: utf-8 -*-
"""시황 → SNS 초안 자동화 + 폰에서 한 번 눌러 승인·발행 (2026-11-28 차니: "제안한 flow 맘에 들어 — ㄱㄱ").

흐름 (사람 손 = 버튼 한 번)
  장 마감 시황(market.deliver) ─ 카드뉴스 사진·문장 ─┬─▶ 텔레그램 구독자(기존)
                                                    └─▶ draft_from_market(): 같은 문장·같은 사진으로
                                                          스레드·인스타 초안 → 큐(draft) → 차니에게 미리보기
                                                          + 하단 버튼 [✅ 발행 #id] [🗑 버리기 #id]
  차니가 버튼을 누름 = 메시지 '✅ 발행 #12,13' ─ 웹훅 ─▶ bot.handle ─▶ handle_owner_text()
                                                          → approved → **그 자리에서** API 게시 → 결과 회신

왜 버튼이 '하단 키보드(메시지)'인가: 웹훅이 allowed_updates=["message"] 로 걸려 있어 인라인 버튼
  (callback_query)은 봇에 도착하지 않는다. 하단 키보드 버튼은 누르면 글자 메시지가 되니 지금 경로 그대로 탄다.
맥이 같다(차니 2번): 텔레그램 카드뉴스와 SNS 글은 **같은 rec.facts.narrative**·**같은 사진**에서 나온다.
  플랫폼별 차이는 adapt.py(길이·쪼개기·링크 위치)와 CHANNEL(첫 줄·태그·CTA)만.
사진: 러너가 끝나면 파일이 사라지므로 초안 때 Supabase Storage 에 올리고 URL 을 큐에 넣는다.
"""
import os
import re

import config

DASH = 'https://stockstudian.streamlit.app/'
# 2026-11-28 차니: 게시글 = 스레드 + 네이버(초안·수동) · 쇼츠 = 유튜브 쇼츠 + 인스타 릴스 · 인스타 피드(4:5 잘림)·X 는 안 함
PLATFORMS = ('threads',)
VIDEO = ('reels', 'youtube')
TITLE = {'kr': '한국 증시 마감', 'daily': '미국 증시 마감'}
# 채널마다 다른 것 '만' — 문장 내용은 같다
CHANNEL = {
    'threads':   dict(src='threads', tags=[]),
    'instagram': dict(src='instagram', tags=['#주식', '#시황', '#코스피', '#나스닥', '#주식공부', '#퀀트']),
}
CAVEAT = '규칙과 숫자는 과거 데이터 기준이다. 규칙이 틀리는 구간(급반전·갭 하락)이 있고, 그때도 원장에 그대로 남긴다.'


def _plain(s: str) -> str:
    return re.sub(r'<[^>]+>', '', str(s or '')).strip()


def _shorts(rec, photos_fn):
    """쇼츠 — v3(9:16 HTML 네이티브) → v2(PIL 직접 그리기) → v1(대시보드 캡처) 순서.

    2026-11-30 v3 로 바꿨다. 셋 다 같은 rec 에서 나오므로 어느 판이 나가도 숫자는 같다.
    v3 는 **대본 린트와 화면 넘침 검사를 통과해야** 영상을 만든다 — 실패하면 이유를 찍고 v2 로 내려간다.
    """
    import tempfile
    from pathlib import Path
    from . import sources as SRC
    why = SRC.us_stale(rec)
    if why:
        raise RuntimeError(f'{why} — 틀린 숫자가 나갈 수 있어 영상을 만들지 않았습니다')
    try:
        from . import render as RD
        kind = rec.get('kind') or 'kr'
        fa = SRC.facts(kind, raw=SRC.load_any(kind, rec))
        out = RD.build(kind, Path(tempfile.mkdtemp()), facts=fa)
        print(f"  쇼츠 v3 {out['sec']:.0f}초 · 컷 {len(out['script']['cuts'])}")
        return out['mp4']
    except Exception as e:
        detail = ' | '.join(getattr(e, 'problems', [])[:4]) or str(e)[:300]
        # ⚠️ ::error:: 다 — v2·v1 은 **다른 상품**이다(옛 가로 캡처 · 150초 · 6컷).
        #   2026-12-01 #35: 대본 린트 한 줄('LS ELECTRIC')에 v3 가 막혀 v2 가 나갔고,
        #   로그만 보면 '쇼츠 v2 150초' 라 성공처럼 보였다. 조용히 다른 걸 내보내면 안 된다.
        print(f'::error::쇼츠 v3 실패: {type(e).__name__}: {detail}', flush=True)
        # 2026-12-01 #41 — v2 는 **다른 상품**이다(옛 가로 캡처 · 6컷 · 기계음).
        #   그걸 조용히 보내는 바람에 차니가 쓰레기를 받았다. 이제 기본값은 **안 보낸다**.
        #   정말 옛 판이라도 필요하면 SHORTS_FALLBACK=1 로 켠다.
        if not os.environ.get('SHORTS_FALLBACK'):
            raise
    try:
        import shorts_v2
        return shorts_v2.build(rec, Path(tempfile.mkdtemp()))
    except Exception as e:
        print('::error::쇼츠 v2 실패 → v1(가장 오래된 판):', str(e)[:300], flush=True)
        import report_shorts as RS
        return RS.build(rec, photos_fn(), Path(tempfile.mkdtemp()))


def content_from_rec(rec: dict, photos: list):
    """카드뉴스 캡션과 같은 재료(narrative)로 플랫폼 무관 Content 를 만든다."""
    from .models import Content
    kind, date = rec.get('kind'), rec.get('date')
    n = (rec.get('facts') or {}).get('narrative') or {}
    why = [e for e in (n.get('econ') or [])[:2]]
    if n.get('explain'):
        why.append(n['explain'])
    why += [w for w in (n.get('why') or [])[:3]]
    core = []
    if why:
        core.append('📰 시장을 움직인 재료\n' + '\n'.join(_plain(x) for x in why))
    # 2026-11-28 투자 신호등 제거(차니)
    if n.get('ledger'):
        core.append('📒 실전 원장\n' + _plain(n['ledger']))
    for lab, k in (('📊 오른 종목 비율', 'breadth'), ('💰 돈의 흐름', 'flow'), ('🏷 업종', 'sector'), ('📈 종목', 'stocks')):
        if n.get(k):
            core.append(f'{lab}\n{_plain(n[k])}')
    hook = f"{TITLE.get(kind, '시황')} {str(date)[5:].replace('-', '/')} — {_plain(n.get('summary'))}"
    return Content(slug=f'sihwang_{kind}_{date}', hook=hook[:480], core=core,
                   takeaway=('체크포인트 — ' + ' / '.join(_plain(c) for c in (n.get('checkpoints') or [])[:2])) if n.get('checkpoints') else '',
                   caveat=CAVEAT, cta='오늘 수치의 원본 화면', cta_url=DASH, images=list(photos),
                   kind=kind, date=str(date))


def report_album_photos_600(rec):
    """쇼츠용 600px 캡처(글로벌 마켓 3열 · 오늘의 시장 2×4). 실패하면 None → 카드뉴스 사진으로."""
    try:
        import tempfile
        from pathlib import Path
        import report_album as RA
        return RA.build(rec, Path(tempfile.mkdtemp()), width=600) or None
    except Exception as e:
        print('[social auto] 600px 캡처 실패', e)
        return None


_IDX = r'(코스피|코스닥|S&P500|나스닥|다우|필라델피아 반도체)'
_TAGS = {'kr': '#코스피 #코스닥 #한국증시 #시황 #주식', 'daily': '#나스닥 #SP500 #미국증시 #시황 #미국주식'}


def shorts_text(kind: str, date: str, summary: str) -> dict:
    """쇼츠·릴스 제목과 설명 {'title','youtube','reels'} (2026-12-23 차니 "제목도 구색 갖추자").

    전에는 요약 문장 전체를 제목으로 넣어 95자에서 잘렸다. 앞에 오늘의 숫자, 뒤에 날짜·시장만 둔다.
    숫자는 요약 문장에 있는 글자를 그대로 옮긴다 — 새로 계산하거나 해석을 붙이지 않는다."""
    from datetime import date as _d
    s, name = _plain(summary), {'kr': '한국 증시', 'daily': '미국 증시'}.get(kind, '증시')
    try:
        d = _d.fromisoformat(str(date)[:10])
        day = f"{d.month}/{d.day}({'월화수목금토일'[d.weekday()]})"
    except ValueError:
        day = str(date)
    turn = re.search(_IDX + r'[은는] 장중 ([+-]?\d+(?:\.\d+)?%)까지 (?:올랐|밀렸)다가 ([+-]?\d+(?:\.\d+)?%)로 마감', s)
    idx = re.findall(_IDX + r' ([+-]?\d+(?:\.\d+)?%)', s.split('. ')[0])
    if turn:
        head = f'{turn[1]} 장중 {turn[2]} → {turn[3]} 마감'
    elif idx:
        head = ' · '.join(f"{n.replace('필라델피아 ', '')} {v}" for n, v in idx[:3])
    else:
        head = '마감 시황'
    title, tags = f'{head} | {day} {name}', _TAGS.get(kind, '#시황 #주식')
    from .models import Content
    body = f"{s}\n\n오늘 수치의 원본 화면: {DASH}?src=shorts\n\n{CAVEAT}\n{Content.disclaimer}"
    return dict(title=title, youtube=[f'{title} #Shorts', f'{body}\n\n{tags} #Shorts'], reels=[f'{title}\n\n{body}\n\n{tags}'])


def _keyboard(ids):
    j = ','.join(str(i) for i in ids)
    return {'keyboard': [[{'text': f'✅ 발행 #{j}'}, {'text': f'🗑 버리기 #{j}'}]],
            'resize_keyboard': True, 'one_time_keyboard': True}


def draft_from_market(rec: dict, photos: list) -> list:
    """같은 판(slug)이 이미 큐에 있으면 다시 만들지 않는다. 돌려주는 값 = 새 큐 id 목록."""
    from . import queue
    from .adapt import adapt
    from .storage import public_url
    import tg
    c = content_from_rec(rec, photos)
    if not c.core or not photos:
        print('[social auto] 재료·사진 부족 — 초안 생략')
        return []
    if queue.list_by(slug=c.slug):
        print(f'[social auto] {c.slug} 이미 큐에 있음')
        return []
    urls = [public_url(p) for p in photos]
    ids, preview = [], []
    for post in adapt(c, list(PLATFORMS)):
        ch = CHANNEL.get(post.platform, {})
        post.images = urls
        post.texts = [t.replace(DASH, DASH + f"?src={ch.get('src', post.platform)}") for t in post.texts]
        if ch.get('tags') and post.texts:
            post.texts[0] = post.texts[0].rstrip() + '\n\n' + ' '.join(ch['tags'])
        pid = queue.enqueue(c.slug, post)
        ids.append(pid)
        preview.append(f"<b>[{post.platform} #{pid}]</b> 글 {len(post.texts)}개 · 사진 {len(post.images)}장\n"
                       + tg_esc(post.texts[0][:350]))
    # 쇼츠 — 같은 사진·같은 문장(report_shorts). 실패해도 글 초안은 그대로 간다
    vid = None
    try:
        import tempfile
        from pathlib import Path
        import report_shorts as RS
        mp4 = _shorts(rec, lambda: report_album_photos_600(rec) or photos)
        vid = public_url(str(mp4))
        tx = shorts_text(c.kind, c.date, ((rec.get('facts') or {}).get('narrative') or {}).get('summary'))
        title = tx['title']
        from .models import Post
        for plat, texts in (('reels', tx['reels']), ('youtube', tx['youtube'])):
            pid = queue.enqueue(c.slug, Post(plat, texts, [vid], note='쇼츠 1080x1920'))
            ids.append(pid)
            preview.append(f"<b>[{plat} #{pid}]</b> 쇼츠 · {tg_esc(title[:80])}")
        try:
            RS.send_video(config.OWNER_CHAT, mp4, '쇼츠 미리보기 — 아래 버튼으로 발행')
        except Exception as e:
            print('[social auto] 쇼츠 미리보기 전송 실패', e)
    except Exception as e:
        import traceback
        print('[social auto] 쇼츠 실패:', traceback.format_exc()[-1500:])   # 2026-11-30 11-30 판 쇼츠가 조용히 빠졌다 — 로그에 남긴다
        preview.append(f'⚠️ 쇼츠 생성 실패: {tg_esc(type(e).__name__ + ": " + str(e)[:300])}')
    # 네이버 — API 없음(사람이 복사해 붙여넣는다). 2026-12-04 차니 "메시지 대대적 정리":
    #   한 판에 3통(영상 · 네이버 초안 3,800자 · SNS 초안)이 오던 걸 2통으로 줄인다.
    #   네이버 글은 **큐에 넣어 두고** 필요할 때 `/naver` 로 꺼낸다 — 매번 밀어 넣을 글이 아니다.
    try:
        from .models import Post as _P
        nv = adapt(c, ['naver'])[0].texts[0].replace(DASH, DASH + '?src=naver')
        nid = queue.enqueue(c.slug, _P('naver', [nv], [], note='복사해 붙여넣기'))
        preview.append(f"<b>[naver #{nid}]</b> 블로그 초안 {len(nv):,}자 — <code>/naver</code> 로 꺼내기")
    except Exception as e:
        import traceback
        print('[social auto] 네이버 초안 실패', traceback.format_exc()[-800:])
    msg = (f"📝 <b>SNS 초안</b> {c.slug}\n\n" + '\n\n'.join(preview)
           + "\n\n아래 버튼: ✅ 발행 = 바로 게시 · 🗑 버리기")
    tg.send_message(config.OWNER_CHAT, msg[:4000], reply_markup=_keyboard(ids))
    print(f'[social auto] 초안 {ids}')
    return ids


def tg_esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


_CMD = re.compile(r'^(?:(✅ ?발행|🗑 ?버리기)|/(ok|no))\s*#?\s*([\d,\s]+)$')


LATE_S = 30 * 60


def handle_owner_text(chat, text: str, age_s: float = 0) -> bool:
    """차니(OWNER_CHAT)의 '✅ 발행 #12,13' · '🗑 버리기 #12' · '/ok 12 13' · '/no 12'. 처리했으면 True."""
    if str(chat) != str(config.OWNER_CHAT):
        return False
    t = (text or '').strip()
    if t.lower() in ('/naver', '네이버'):
        # 2026-12-04 — 초안을 매번 밀어 넣지 않고 필요할 때 꺼낸다(메시지 수 줄이기).
        from . import queue
        import tg as _tg
        rows = [r for r in (queue.list_by(platform='naver') or [])]
        if not rows:
            _tg.send_message(chat, '📗 쌓인 네이버 초안이 없다.')
            return True
        last = rows[-1]
        body = (last.get('texts') or [''])[0]
        _tg.send_message(chat, '📗 <b>네이버 블로그 초안</b> (복사해 붙여넣기)\n\n' + tg_esc(body)[:3800])
        return True
    m = _CMD.match(t)
    if not m:
        return False
    ok = bool(m.group(1) and m.group(1).startswith('✅')) or m.group(2) == 'ok'
    ids = [int(x) for x in re.split(r'[,\s]+', m.group(3)) if x]
    from . import queue
    from .cli import _publisher
    import tg
    if ok and age_s > LATE_S:
        # 2026-12-23 — 웹훅이 끊긴 동안 밀린 승인이 7시간 뒤 한꺼번에 처리돼 밤 11시에 게시됐다. 늦게 온 승인은 다시 묻는다.
        tg.send_message(chat, f"⏰ 발행 승인이 {age_s / 3600:.1f}시간 늦게 도착해 아직 올리지 않았어요. 지금 올리려면 다시 눌러 주세요.",
                        reply_markup=_keyboard(ids))
        return True
    out = []
    for pid in ids:
        r = queue.get(pid)
        if not r:
            out.append(f'#{pid} 없음')
            continue
        if r['status'] in ('published',):
            out.append(f"#{pid} 이미 게시됨({r.get('external_id')})")
            continue
        if not ok:
            queue.set_status(pid, 'failed', error='버림(차니 · 텔레그램)')   # status check 제약에 rejected 없음
            out.append(f"#{pid} {r['platform']} 버림")  # noqa
            continue
        queue.set_status(pid, 'approved')
        pl = r['payload']
        try:
            ext = _publisher(r['platform'])(pl['texts'], pl['images'])
            queue.set_status(pid, 'published', external_id=str(ext))
            link = f'https://www.youtube.com/shorts/{ext}' if r['platform'] == 'youtube' else ext
            out.append(f"✅ #{pid} {r['platform']} 게시 {link}")
        except Exception as e:
            queue.set_status(pid, 'failed', error=str(e))
            out.append(f"❌ #{pid} {r['platform']} 실패: {str(e)[:200]}")
    tg.send_message(chat, '\n'.join(tg_esc(x) for x in out) or '처리할 것 없음', reply_markup={'remove_keyboard': True})
    return True


if __name__ == '__main__':   # python -m social.auto dry kr — 쇼츠 생성·업로드만 시험(큐·발행 없음)
    import sys, tempfile, traceback
    from pathlib import Path
    kind = sys.argv[2] if len(sys.argv) > 2 else 'kr'
    import report_album as RA
    import report_shorts as RS
    from .storage import public_url
    rec = RA.load(kind)
    try:
        ph = report_album_photos_600(rec)
        print('600px 사진', len(ph or []))
        mp4 = _shorts(rec, lambda: ph)
        print('mp4', mp4, round(mp4.stat().st_size / 1e6, 1), 'MB')
        if os.environ.get('REVIEW_DIR'):   # 2026-11-30 품질 검사용 묶음 — 3초마다 프레임(360x640) + 대본(자막·음성 문장)
            import subprocess, json as _json
            rd = Path(os.environ['REVIEW_DIR']); rd.mkdir(parents=True, exist_ok=True)
            from social.voice import ffmpeg as _ff
            # 2026-12-02 — 360x640 은 **글자를 평가할 수 없는 크기**다. 차니가 "글씨가 작다" 를
            #   지적했을 때 검사자(사람·AI)도 작은 프레임만 보고 있었다. 1/2 크기(540x960)로 올린다.
            subprocess.run([_ff(), '-y', '-i', str(mp4), '-vf', 'fps=1/3,scale=540:960', str(rd / 'f_%02d.png')], check=True, capture_output=True)
            import shutil as _sh
            _sh.copy(str(mp4), str(rd / 'shorts.mp4'))
            # 2026-11-30 — 영상은 v3 인데 대본만 옛 v2(6컷)를 저장하고 있었다. 검사자가 **다른 대본**을
            #   보고 영상을 평가했다. v3 가 영상을 만들 때 쓴 script.json 을 그대로 옮긴다.
            _src = Path(mp4).parent / 'script.json'
            if _src.exists():
                _sh2 = __import__('shutil')
                _sh2.copy(str(_src), str(rd / 'script.json'))
            else:   # v2·v1 로 떨어진 판 — 그 판의 대본을 적되 어느 판인지 남긴다
                import shorts_v2 as S2
                cs, _ = S2.cuts(rec)
                _json.dump(dict(version='v2(폴백)', cuts=[dict(title=c[0], subtitles=c[2],
                                                             spoken=S2.spoken(' '.join(c[2]))) for c in cs]),
                           open(rd / 'script.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            # 사이트 캡처 원본도 같이 둔다 — '왜 잘렸나·왜 작나' 는 합성물이 아니라 **원본**을 봐야 안다.
            try:
                sd = Path(mp4).parent / 'shots'
                if sd.is_dir():
                    (rd / 'shots').mkdir(exist_ok=True)
                    for f in sorted(sd.glob('*.png')):
                        __import__('shutil').copy(str(f), str(rd / 'shots' / f.name))
            except Exception as e:
                print('[검사 묶음] 캡처 복사 실패', e)
            print('검사 묶음', rd)
        url = public_url(str(mp4))
        print('URL', url)
        if sys.argv[1] == 'shorts':   # 이미 글만 올라간 판에 쇼츠 초안을 추가(승인 버튼과 함께)
            from . import queue
            from .models import Post
            import tg
            n = (rec.get('facts') or {}).get('narrative') or {}
            txt = shorts_text(kind, rec.get('date'), n.get('summary'))
            slug = f"sihwang_{kind}_{rec.get('date')}"
            ids = [queue.enqueue(slug, Post(pl, tx, [url], note='쇼츠 1080x1920'))
                   for pl, tx in (('reels', txt['reels']), ('youtube', txt['youtube']))]
            RS.send_video(config.OWNER_CHAT, mp4, f'쇼츠 초안 {ids} — 아래 버튼으로 발행')
            tg.send_message(config.OWNER_CHAT, f'🎬 쇼츠 초안 #{ids[0]} 릴스 · #{ids[1]} 유튜브', reply_markup=_keyboard(ids))
            print('쇼츠 초안', ids)
    except Exception:
        traceback.print_exc()
        sys.exit(1)
