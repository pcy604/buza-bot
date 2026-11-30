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
from . import speech as SP

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'social' / 'out' / 'shorts'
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


def narrate(cuts: list, out_dir: Path, FF: str, tts: bool = True) -> list:
    """컷마다 wav 를 만들고 [(wav, 초)] 를 돌려준다. 실패하면 예상 길이의 무음으로 이어 간다."""
    from .voice import wav_sec
    vo = out_dir / 'vo'
    vo.mkdir(parents=True, exist_ok=True)
    out = []
    for i, c in enumerate(cuts, 1):
        w = vo / f'c{i:02d}.wav'
        spoken = c['spoken']
        if w.exists():
            pass
        elif not tts:
            _silence(SP.est_sec(spoken), w, FF)
        else:
            try:
                import report_shorts as RS
                RS.tts(spoken, w, FF)
                w = _trim(w, FF)
            except Exception as e:
                print(f'  [{i}] 음성 실패 → 무음으로 대체: {type(e).__name__}: {str(e)[:160]}', flush=True)
                _silence(SP.est_sec(spoken), w, FF)
        sec = wav_sec(w) + 0.25         # 말 끝나고 반 박자
        out.append((w, sec))
        print(f'  컷 {i}: {sec:4.1f}초  {spoken[:34]}…', flush=True)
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


def build(kind: str = 'kr', out_dir: Path | None = None, tts: bool | None = None,
          facts: dict | None = None, png_only: bool = False) -> dict:
    """대본부터 mp4 까지. 돌려주는 값 {mp4, pngs, script, sec}."""
    FF = ffmpeg()
    s = SC.build(facts, kind=kind) if facts else SC.build(kind=kind)
    problems = SC.lint(s)
    if problems:
        raise ScriptError(problems)
    out_dir = Path(out_dir or (OUT / f'sihwang_{s.kind}_{s.date}'))
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = s.dump()
    (out_dir / 'script.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')

    cuts = doc['cuts']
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

    # ── 프레임 타임라인 — 영상 길이를 음성 길이에 정확히 맞춘다
    rows = _timeline(frames, secs)
    scale = total / sum(d for _, d in rows)
    vl = out_dir / '_v.txt'
    vl.write_text('\n'.join(x for p, d in rows
                            for x in (f"file '{p.as_posix()}'", f'duration {d * scale:.3f}'))
                  + f"\nfile '{rows[-1][0].as_posix()}'", encoding='utf-8')
    mp4 = out_dir / f'sihwang_{s.kind}_{s.date}.mp4'
    _run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(vl), '-i', str(allwav),
          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '30',
          '-s', f'{C9.W}x{C9.H}', '-c:a', 'aac', '-b:a', '160k', str(mp4)])
    # ⚠️ `-t {total}` 를 걸지 않는다. 프레임 체류 시간은 이미 음성 길이에 맞춰 스케일했으므로
    #   (바로 위 `scale`) 자를 이유가 없고, 자르는 옵션은 둘이 어긋나는 날 **말이 먼저 끝나게** 만든다.
    #
    #   ※ 2026-11-30 보고된 '끝 4.76초 잘림'의 원인은 **여기가 아니었다.** -t 를 되돌려 재현해 보니
    #     영상 39.67초 · 음성 39.68초로 있으나 없으나 같았다(차이 0.01초). 잘린 영상은 폴백 경로일
    #     가능성이 크다 — `social/voice.py` 와 `report_shorts.py` 는 `-shortest` 를 쓰고(짧은 쪽에
    #     맞춰 자른다), `shorts_v2.py` 는 아직 `-t` 를 쓴다. 그쪽은 이 판에서 건드리지 않았다.
    for f in (al, vl, raw):
        f.unlink(missing_ok=True)
    print(f"쇼츠 {total:.1f}초 · 컷 {len(cuts)} · {mp4.stat().st_size / 1e6:.1f}MB · {mp4}")
    return dict(mp4=mp4, pngs=pngs, script=doc, sec=total, dir=out_dir)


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
