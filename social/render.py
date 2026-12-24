# -*- coding: utf-8 -*-
"""쇼츠 조립 — 대본 → 9:16 HTML 컷 → 음성 → 1080×1920 mp4 (2026-11-30 전면 개편).

  python -m social.render kr                    # 오늘 한국 장 마감판으로 mp4
  python -m social.render daily /tmp/out        # 미국 장 마감판, 폴더 지정
  python -m social.render kr --no-tts           # 음성 서버 없이(무음) 화면만 확인
  python -m social.render kr --png              # 영상 없이 컷 PNG 만

옛 판(2026-11-24)은 무엇이었나
  ffmpeg 이 없던 PC 에서 **브라우저 녹화**로 webm 을 만들었다. ffmpeg 이 들어온 지금 그 우회는
  필요 없고, 녹화는 프레임을 흘려 같은 입력에 같은 결과가 안 나왔다. 그래서 통째로 바꿨다.
  배경도 대시보드 캡처가 아니라 `social/card9.py` 가 그린 9:16 네이티브 화면이다.

흐름
  social.script  대본(4~5컷 · 35~45초 · 구어체) ─ lint 통과해야 진행
       ↓
  social.card9   컷마다 HTML → **등장 모션 프레임 19장 + 완성 1장** PNG
       ↓         (그리기 전에 글자 넘침·안전영역을 브라우저에서 검사 — 실패하면 여기서 멈춘다)
  report_shorts.tts  컷마다 음성(Gemini → edge-tts). 영상 길이 = 음성 길이
       ↓
  ffmpeg         concat(프레임별 체류 시간) + 음량 -14 LUFS → mp4

음성이 없을 때
  `--no-tts`(또는 환경변수 SHORTS_NOTTS=1)면 컷마다 **예상 길이만큼 무음**을 깔고 영상을 만든다.
  화면·자막·길이는 그대로 확인할 수 있다. 음성 서버가 막힌 곳(사내망·컨테이너)에서 쓴다.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from . import card9 as C9
from . import script as SC
from . import shots as SHOTS
from . import speech as SP

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'social' / 'out' / 'shorts'
BREATH = float(os.environ.get('SHORTS_BREATH', '0.18'))   # 컷 사이 호흡(초). 2026-12-01 차니: 0.15~0.2초가 살아 있어야 말이 겹쳐 들리지 않는다
LUFS = -14.0            # 유튜브·릴스 기준 음량. 짧은 음성은 한 번에 거는 loudnorm 이 -19 에 그친다


def ffmpeg() -> str:
    from .voice import ffmpeg as _f
    return _f()


def _run(args):
    r = subprocess.run(args, capture_output=True)
    if r.returncode:
        raise RuntimeError(f"ffmpeg 실패: {' '.join(str(a) for a in args[:6])} …\n"
                           + r.stderr.decode('utf-8', 'replace')[-1200:])
    return r


def _silence(sec: float, out: Path, FF: str) -> Path:
    _run([FF, '-y', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', f'{max(sec, 0.6):.2f}', str(out)])
    return out


def _trim(w: Path, FF: str) -> Path:
    """앞뒤 무음을 깎는다 — 컷 사이 1초 넘는 쉼이 '날티' 로 들렸다(2026-11-30)."""
    t = w.with_name(w.stem + '_t.wav')
    try:
        _run([FF, '-y', '-i', str(w), '-af',
              'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
              'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
              'silenceremove=stop_periods=-1:stop_duration=0.35:stop_threshold=-45dB', str(t)])
    except Exception:
        return w
    from .voice import wav_sec
    return t if wav_sec(t) > 0.5 else w


def _breathe(w: Path, FF: str) -> Path:
    """컷 음성 끝에 **호흡(무음)** 을 붙인다 (2026-12-01 차니 ④: 0.15~0.2초).

    왜 음성에 넣나
      프레임 체류 시간에만 더하면 아래 `scale = total / sum(rows)` 가 그만큼 되돌린다 —
      실측 2026-12-01: 호흡 0.18×5 = 0.9초를 더했는데 영상은 41.27초, 음성은 41.20초였다.
      **들리지도 보이지도 않는 호흡**이었다. 음성에 넣으면 컷 사이에서 실제로 한 박자 쉰다.
    """
    if BREATH <= 0:
        return w
    out = w.with_name(w.stem + '_b.wav')
    try:
        _run([FF, '-y', '-i', str(w), '-af', f'apad=pad_dur={BREATH:.3f}', str(out)])
    except Exception:
        return w
    return out



def _gtts_natural(text: str, w: Path, FF: str) -> None:
    """gTTS 자연화 — 문장마다 따로 읽고 속도·높낮이를 조금씩 바꿔 이어 붙인다.

    gTTS 는 목소리 하나·속도 하나라 그대로 읽으면 AI 티가 난다(2026-12-17 차니).
    edge-tts 가 하던 문장별 rate/pitch 변주를 ffmpeg 로 흉내 낸다:
    문장별 atempo(속도) + asetrate(높낮이) 변주, 문장 사이 0.22초 쉼,
    마지막에 저음 보강·컴프레서로 방송 톤에 가깝게.
    """
    from gtts import gTTS
    sents = [x.strip() for x in re.split(r'(?<=[.?!])\s+', text) if x.strip()] or [text]
    pros = [(1.04, 1.012), (0.99, 0.992), (1.07, 1.02), (1.01, 1.0)]  # (속도, 높낮이)
    parts = []
    for i, sen in enumerate(sents):
        mp3 = w.with_name(f'{w.stem}_s{i}.mp3')
        gTTS(sen, lang='ko').save(str(mp3))
        tempo, pitch = pros[i % len(pros)]
        part = w.with_name(f'{w.stem}_s{i}.wav')
        _run([FF, '-y', '-i', str(mp3), '-af',
              f'asetrate=24000*{pitch},aresample=24000,atempo={tempo / pitch:.4f}',
              '-ar', '24000', '-ac', '1', str(part)])
        parts.append(part)
        if i < len(sents) - 1:
            gap = w.with_name(f'{w.stem}_g{i}.wav')
            _silence(0.22, gap, FF)
            parts.append(gap)
    lst = w.with_name(f'{w.stem}_list.txt')
    lst.write_text('\n'.join(f"file '{x.as_posix()}'" for x in parts), encoding='utf-8')
    _run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-af',
          'bass=g=3:f=120,treble=g=-1.5:f=6000,'
          'acompressor=threshold=-18dB:ratio=3:attack=5:release=120',
          '-ar', '24000', '-ac', '1', str(w)])

def narrate(cuts: list, out_dir: Path, FF: str, tts: bool = True) -> list:
    """컷마다 wav 를 만든다. **영상 하나는 목소리 하나** — 엔진이 섞이면 전부 다시 만든다.

    2026-12-01 사고 ①(목소리 섞임)
      컷1 만 Gemini(저음)로 나오고 컷2 에서 응답이 비어 edge 로 넘어가면서 컷2~5 목소리가
      바뀌었다. `report_shorts.tts` 가 **컷 단위로** 폴백했기 때문이다. 이제 엔진은
      여기서 **영상 단위로** 정한다:
        ① gemini 로 전 컷 → 한 컷이라도 실패하면
        ② 만든 것을 **전부 지우고** edge 로 전 컷 → 그래도 안 되면 무음

    2026-12-01 사고 ②(거짓 로그)
      첫 판은 쓰지도 않은 엔진 이름을 찍었다 — `--no-tts` 인데 '[edge]', 앞선 판의 wav 가
      남아 있으면 아무것도 안 돌고 '[gemini]'. 워크플로의 거짓 '영상 발송' 과 같은 병이다.
      이제 **그 wav 를 실제로 만든 것**을 적는다(gemini · edge · 무음).

    남은 wav 를 다시 쓰지 않는 이유
      앞선 판이 gemini 로 만든 wav 가 남아 있는데 이번 판이 edge 로 떨어지면, 다시
      목소리가 섞인다. 운영에서 out_dir 은 매번 새 임시 폴더라 캐시는 얻을 게 없다.
    """
    from .voice import wav_sec
    vo = out_dir / 'vo'
    vo.mkdir(parents=True, exist_ok=True)

    def _wipe():
        for f in vo.glob('c*.wav'):
            f.unlink(missing_ok=True)

    def _try(engine):
        """전 컷을 한 엔진으로. 하나라도 실패하면 만든 것을 지우고 None."""
        _wipe()
        made = []
        try:
            for i, c in enumerate(cuts, 1):
                w = vo / f'c{i:02d}.wav'
                if engine == 'gtts':
                    # Gemini 키·edge 접속이 막힌 환경의 마지막 대안 (2026-12-17 실측: gTTS 만 통과)
                    _gtts_natural(c['spoken'], w, FF)
                else:
                    import report_shorts as RS
                    RS.tts(c['spoken'], w, FF, engine=engine)
                made.append(_breathe(_trim(w, FF), FF))
            return made
        except Exception as e:
            print(f'  음성({engine}) 실패 → 전 컷 다시 만든다: '
                  f'{type(e).__name__}: {str(e)[:160]}', flush=True)
            _wipe()
            return None

    wavs, used = None, None
    if tts:
        for engine in (os.environ.get('SHORTS_TTS', 'gemini'), 'edge', 'gtts'):
            wavs = _try(engine)
            if wavs:
                used = engine
                break
    if not wavs:
        # 음성이 없어도 영상은 낸다 — 길이는 대본 기준. 발행이 멈추는 것보다 낫다.
        if tts:
            print('::warning::음성 생성 실패 — 무음으로 만든다', flush=True)
        _wipe()
        wavs = [_breathe(_silence(SP.est_sec(c['spoken']), vo / f'c{i:02d}.wav', FF), FF)
                for i, c in enumerate(cuts, 1)]
        used = '무음'
    out = []
    for i, w in enumerate(wavs, 1):
        sec = wav_sec(w)              # 호흡은 이미 음성 안에 들어 있다(_breathe)
        out.append((w, sec))
        print(f'  컷 {i}: {sec:4.1f}초  [{used}] {cuts[i - 1]["spoken"][:30]}…', flush=True)
    print(f'  음성 = {used} · 전 컷 동일', flush=True)
    return out


def _timeline(frames: list, secs: list) -> list:
    """[(png, 초)] — 모션 프레임은 1/30초씩, 마지막(완성) 프레임이 남은 시간을 채운다."""
    by = {}
    for p, s, i in frames:
        by.setdefault(i, []).append((p, s))
    rows = []
    for i, (_, dur) in enumerate(secs, 1):
        fr = by.get(i) or []
        motion = [(p, s) for p, s in fr[:-1]]
        hold = fr[-1][0]
        used = sum(s for _, s in motion)
        rows += motion + [(hold, max(0.5, dur - used))]
    return rows


def _check_cuts(FF: str, mp4, pngs: list, secs: list) -> list:
    """만든 mp4 에서 **컷마다 한 장 꺼내** 그 컷 화면이 맞는지 본다 (2026-12-02).

    길이만 재면 컷이 밀린 걸 못 잡는다 — 전체를 줄여 맞추면 숫자는 맞고 컷은 밀린다.
    실제로 그렇게 **컷④가 화면에서 사라진** 판을 내보냈다(#58). 그래서 영상 자체에 묻는다.
    돌려주는 값 = 어긋난 컷 설명 목록(비면 정상).
    """
    import tempfile
    try:
        from PIL import Image
    except Exception:
        return []
    bad, t0 = [], 0.0
    small = []
    for p in pngs:                     # 비교는 작게 — 색·배치만 보면 된다
        try:
            im = Image.open(p).convert('RGB').resize((24, 42))
            small.append(list(im.getdata()))
        except Exception:
            small.append(None)
    with tempfile.TemporaryDirectory() as td:
        for i, (_, dur) in enumerate(secs):
            mid = t0 + dur / 2
            t0 += dur
            if small[i] is None:
                continue
            f = Path(td) / f'{i}.png'
            try:
                subprocess.run([FF, '-v', 'error', '-ss', f'{mid:.2f}', '-i', str(mp4),
                                '-frames:v', '1', str(f), '-y'], capture_output=True, check=True)
                got = list(Image.open(f).convert('RGB').resize((24, 42)).getdata())
            except Exception:
                bad.append(f'컷{i + 1}: {mid:.1f}초에서 화면을 못 꺼냈다')
                continue
            dist = [sum(abs(a - b) for pa, pb in zip(got, s) for a, b in zip(pa, pb)) / len(got)
                    for s in small if s is not None]
            near = min(range(len(dist)), key=lambda k: dist[k])
            if near != i:
                bad.append(f'컷{i + 1}({mid:.1f}초)에 컷{near + 1} 화면이 보인다')
    return bad


def media_sec(FF: str, path) -> float:
    """미디어 길이(초). 못 재면 0.0.

    ⚠️ `FF.replace('ffmpeg', 'ffprobe')` 로 경로를 만들지 말 것 (2026-12-02 실측).
       이 저장소의 ffmpeg 는 imageio-ffmpeg 가 받아 둔 바이너리라
       `.../imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v7.1` 같은 이름이다 —
       치환하면 **없는 파일**을 가리켜 길이를 못 재고 경고만 찍힌다(그래서 33초짜리를
       27.9초라고 적었다). ffprobe 가 없으면 ffmpeg 자신에게 묻는다.
    """
    import shutil
    fp = shutil.which('ffprobe')
    if fp:
        try:
            out = subprocess.run([fp, '-v', 'error', '-show_entries', 'format=duration',
                                  '-of', 'csv=p=0', str(path)], capture_output=True, text=True).stdout
            return float((out or '').strip() or 0)
        except Exception:
            pass
    try:   # ffmpeg 는 반드시 있다 — 헤더를 읽고 'Duration: 00:00:33.27' 을 찍는다
        err = subprocess.run([FF, '-i', str(path)], capture_output=True, text=True).stderr
        m = re.search(r'Duration:\s*(\d+):(\d\d):(\d\d(?:\.\d+)?)', err or '')
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception as e:
        print(f'::warning::영상 길이를 재지 못했다: {type(e).__name__}: {e}', flush=True)
    return 0.0


def build(kind: str = 'kr', out_dir: Path | None = None, tts: bool | None = None,
          facts: dict | None = None, png_only: bool = False) -> dict:
    """대본부터 mp4 까지. 돌려주는 값 {mp4, pngs, script, sec}."""
    FF = ffmpeg()
    from . import sources as SRC
    fa = facts if facts else SRC.facts(kind)
    out_dir = Path(out_dir or (OUT / f"sihwang_{fa.get('kind') or kind}_{fa.get('date')}"))
    out_dir.mkdir(parents=True, exist_ok=True)

    # ── 그림은 **사이트 화면 캡처**가 원칙이다 (2026-12-01 차니).
    #   쇼츠가 히트맵·막대·칩을 다시 그리는 바람에 사이트와 다른 그림이 나갔고, 캡처였으면
    #   없었을 버그(넘침·줄바꿈·라벨 크기)를 열 번 넘게 고쳤다. 캡처를 못 하면 그때만 직접 그린다.
    # ⚠️ 캡처가 **대본보다 먼저**다 (2026-12-02 차니 1). 화면에서 읽은 값으로 재료를 덮은 뒤
    #   대본을 쓴다 — 그래야 "테마는 X가 앞섰습니다" 의 X 가 화면의 그 X 다.
    seen = {}
    shots = SHOTS.grab(list(SHOTS.CUT_SHOT), out_dir / 'shots',
                       'US' if (fa.get('kind') or kind) == 'daily' else 'KR', seen=seen,
                       regime=str(fa.get('regime') or ''))
    if SHOTS.other_day(fa, seen):       # 사이트가 아직 다른 판을 보여 준다 — 섞지 말고 전부 이 판의 자료로 그린다
        shots, seen = {}, {}
    fa = SHOTS.reconcile(fa, seen)

    s = SC.build(fa, kind=kind)
    problems = SC.lint(s)
    if problems:
        raise ScriptError(problems)
    doc = s.dump()
    (out_dir / 'script.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')

    cuts = doc['cuts']
    n = SHOTS.apply(cuts, shots)
    print(f'  그림: 사이트 캡처 {n}컷 · 직접 그린 것 {len(cuts) - n}컷', flush=True)
    frames = C9.shoot(cuts, out_dir, s.date, frames=not png_only)     # 넘치면 여기서 Overflow
    pngs = [p for p, _, _ in frames if re.fullmatch(r'cut\d\d\.png', p.name)]
    if png_only:
        return dict(mp4=None, pngs=pngs, script=doc, sec=s.sec, dir=out_dir)

    if tts is None:
        tts = not os.environ.get('SHORTS_NOTTS')
    secs = narrate(cuts, out_dir, FF, tts=tts)

    # ── 음성 이어 붙이고 음량 맞추기
    al = out_dir / '_a.txt'
    al.write_text('\n'.join(f"file '{w.as_posix()}'" for w, _ in secs), encoding='utf-8')
    raw, allwav = out_dir / '_raw.wav', out_dir / 'voice.wav'
    _run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(al), '-ar', '44100', str(raw)])
    m = subprocess.run([FF, '-i', str(raw), '-af', 'ebur128', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    li = re.findall(r'I:\s*(-?[\d.]+) LUFS', m)
    gain = (LUFS - float(li[-1])) if li and float(li[-1]) > -70 else 0.0
    _run([FF, '-y', '-i', str(raw), '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89', '-ar', '44100', str(allwav)])
    from .voice import wav_sec
    total = wav_sec(allwav)
    # ⚠️ 대본 린트는 **글자 수로 어림한** 길이를 본다. 실제 음성이 그 두 배여도 통과한다 —
    #   2026-12-01 #37 이 그랬다(대본 41초 · 실제 123초, TTS 가 스타일 지시문까지 읽었다).
    #   영상은 내되, 목표를 크게 벗어나면 **사람이 볼 수 있게** 찍는다.
    aim = SC.TOTAL_HI
    if total > aim * 1.3 or total < SC.TOTAL_LO * 0.7:
        print(f'::error::쇼츠 실제 길이 {total:.0f}초 — 목표 {SC.TOTAL_LO:.0f}~{aim:.0f}초를 크게 벗어났다'
              f'(대본 어림 {sum(SP.est_sec(c["spoken"]) for c in cuts):.0f}초). '
              f'TTS 가 읽지 말아야 할 것을 읽고 있지 않은지 확인할 것.', flush=True)

    # ── 프레임 타임라인 — 영상 길이를 음성 길이에 정확히 맞춘다
    rows = _timeline(frames, secs)
    mp4 = out_dir / f'sihwang_{s.kind}_{s.date}.mp4'
    # ── 느린 줌(켄 번스) — 2026-12-02 차니 5 "멈춘 사진처럼 보이지 않게".
    #   컷마다 따로 인코딩해 붙이는 대신 **전체에 아주 느린 확대** 하나를 건다. 글자가 주인공이라
    #   폭이 크면 떨려 보인다 — 1.00 → 1.035 면 '흐른다'로 읽히고 글자는 멀쩡하다.
    #   끄려면 SHORTS_ZOOMPAN=0.
    zp = float(os.environ.get('SHORTS_ZOOMPAN', '0.035'))
    #   ⚠️ **`fps=30` 을 zoompan 앞에 둬야 한다**(2026-12-02 실측). concat 데먹서는 사진마다
    #      `duration` 으로 체류 시간을 주는데, zoompan 은 입력 PTS 를 버리고 `d` 프레임씩만
    #      내보낸다 → 사진 80장이 80프레임(2.7초)이 돼 **24.6초 영상이 3.4초로 잘렸다.**
    #      앞에서 fps 로 실제 프레임을 채워 두면 체류 시간이 보존된다.
    vf = (f"fps=30,zoompan=z='min(1+{zp}*on/{max(total, 1.0) * 30:.0f},{1 + zp:.3f})':d=1"
          f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={C9.W}x{C9.H}:fps=30") if zp > 0 else ''

    # ── 길이 맞추기 — **자르지 않고, 재서 맞춘다** (2026-12-02).
    #   concat 데먹서는 목록 끝의 반복 프레임 때문에 영상을 더 길게 낸다(실측 +5.4초:
    #   음성 27.9초인데 파일은 33.3초 — 마지막 화면이 5초 넘게 소리 없이 멈춰 있었다).
    #   그 차이를 `-t`·`-shortest` 단독으로 자르면 **마지막 컷(결론·CTA)이 날아간다**
    #   — 'v1 끝 4.76초 잘림'의 기전이 그거였다. 그래서 자르는 대신 **체류 시간을 줄여
    #   다시 인코딩**한다. 한 번 더 인코딩하는 값은 5초지만, 5초짜리 멈춘 꼬리는 안 남는다.
    vl = out_dir / '_v.txt'
    scale, vsec = total / sum(d for _, d in rows), 0.0
    for k in range(3):
        # ⚠️ 목록 끝에 **마지막 파일을 한 번 더** 적는다. 빼면 마지막 `duration` 이 통째로
        #   무시돼 마지막 컷(결론·CTA)이 사라진다 — 2026-12-02 #60 실측: 28.5초 목록이
        #   23.17초로 나오고 컷⑤가 화면에 없었다. 반복을 두면 28.53초 · 다섯 컷 다 제자리다.
        #   (한때 이 반복이 꼬리 5초의 원인이라고 보고 뺐는데, 같은 모양으로 다시 재 보니
        #    아니었다. 그래서 이제는 **만든 파일에서 컷 위치를 직접 확인**한다 — 아래 _check_cuts.)
        #   꼬리를 **0.04초로 만든다**. concat 데먹서는 *마지막* `duration` 을 무시하고,
        #   끝에 한 번 더 적은 파일은 **그 앞 duration 만큼** 머문다. 그래서 그냥 반복만 적으면
        #   마지막 컷 길이(5.3초)가 통째로 더 붙는다(#62 실측 33.7초, 컷③ 자리에 컷④ 화면).
        #   '짧은 한 줄 + 반복' 으로 두면 꼬리가 0.04초가 된다(실측 28.57초 / 목록 28.50초).
        vl.write_text('\n'.join(x for p, d in rows
                                for x in (f"file '{p.as_posix()}'", f'duration {d * scale:.3f}'))
                      + f"\nfile '{rows[-1][0].as_posix()}'\nduration 0.040"
                      + f"\nfile '{rows[-1][0].as_posix()}'", encoding='utf-8')
        #   ⚠️ ffmpeg 인자는 **한 리스트 안에** 둔다 — `tests/test_card9.py` 가 소스에서 이 호출을
        #      통째로 찾아 `-af apad -shortest` 인지 검사한다(끝 잘림 재발 방지). 쪼개면 검사를 피한다.
        _run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(vl), '-i', str(allwav),
              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30',
              *(('-vf', vf) if vf else ('-s', f'{C9.W}x{C9.H}')),
              '-af', 'apad', '-shortest', '-c:a', 'aac', '-b:a', '160k', str(mp4)])
        vsec = media_sec(FF, mp4)
        if not vsec:
            print('::warning::영상 길이를 못 쟀다 — 길이 맞추기를 건너뛴다', flush=True)
            break
        off = vsec - total
        if abs(off) <= max(0.8, total * 0.04):
            break
        # ⚠️ **크게 어긋나면 늘였다 줄였다 하지 않는다.** 전체를 일괄로 줄이면 총 길이 숫자는
        #   맞지만 **컷이 전부 앞으로 밀린다** — #58·#62 가 그렇게 컷③ 자리에 컷④ 화면을 냈다.
        #   큰 차이는 구조 문제(꼬리·필터)라서 비율로 메울 수 없다. 맞추기를 포기하고 적는다 —
        #   싱크가 어긋난 영상보다 조금 긴 영상이 낫다.
        if abs(off) > total * 0.08:
            print(f'::error::영상 {vsec:.1f}초 · 음성 {total:.1f}초({off:+.1f}) — 차이가 커서 '
                  f'비율로 맞추지 않는다(맞추면 컷이 밀린다). concat 꼬리·필터를 볼 것.', flush=True)
            break
        print(f'  길이 {vsec:.1f}초 ≠ 음성 {total:.1f}초({off:+.1f}) — '
              f'체류 시간을 {total / vsec:.3f}배로 줄여 다시 ({k + 1}/3)', flush=True)
        scale *= total / vsec
    if vsec and abs(vsec - total) > max(1.5, total * 0.1):
        print(f'::error::영상 {vsec:.1f}초 ≠ 음성 {total:.1f}초 — 맞추지 못했다. '
              f'필터(zoompan)가 프레임 체류 시간을 먹었는지 먼저 볼 것.', flush=True)
    drift = _check_cuts(FF, mp4, pngs, secs)
    if drift:
        for x in drift:
            print(f'::error::{x}', flush=True)
        print('::error::컷이 음성과 어긋났다 — 길이만 맞추고 컷은 밀린 상태다(#58 과 같은 모양).',
              flush=True)
    else:
        print(f'  컷 위치 확인 — {len(secs)}컷 모두 제자리', flush=True)
    for f in (al, vl, raw):
        f.unlink(missing_ok=True)
    print(f"쇼츠 {vsec or total:.1f}초(음성 {total:.1f}초) · 컷 {len(cuts)} · "
          f"{mp4.stat().st_size / 1e6:.1f}MB · {mp4}")
    return dict(mp4=mp4, pngs=pngs, script=doc, sec=vsec or total, dir=out_dir)


class ScriptError(RuntimeError):
    """대본 린트 실패 — 영상을 만들기 전에 멈춘다."""

    def __init__(self, problems: list):
        self.problems = problems
        super().__init__(f'대본 {len(problems)}건: ' + ' | '.join(problems[:5]))


def main(argv) -> int:
    kind = next((a for a in argv if a in ('kr', 'daily')), 'kr')
    out = next((a for a in argv if '/' in a or '\\' in a), None)
    try:
        r = build(kind, out, tts=not ('--no-tts' in argv), png_only='--png' in argv)
    except C9.Overflow as e:
        print('화면 넘침 — 영상을 만들지 않았다:', file=sys.stderr)
        for x in e.problems:
            print('  ✗', x, file=sys.stderr)
        return 2
    except ScriptError as e:
        print('대본 린트 실패 — 영상을 만들지 않았다:', file=sys.stderr)
        for x in e.problems:
            print('  ✗', x, file=sys.stderr)
        return 3
    for p in r['pngs']:
        print(' ', p)
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
