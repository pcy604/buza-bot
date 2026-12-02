# -*- coding: utf-8 -*-
"""내레이션 음성 + 소리 있는 숏츠 영상 (2026-11-24).

  python -m social.voice content/sihwang_2026-11-20.json
  → <slug>_voiced.mp4   (1080x1920 · 소리 있음)

흐름
  ① 컷마다 Gemini TTS 로 wav 생성 (social/out/frames/<slug>/vo/cut01.wav ...)
  ② 실제 음성 길이를 재서 **컷 체류 시간을 그 길이에 맞춘다**
     — 글자 수 추정으로 맞추면 말이 잘리거나 빈 시간이 생긴다.
  ③ ffmpeg 으로 프레임 PNG + 음성을 묶어 mp4

ffmpeg 위치
  PATH 에 없고 winget 패키지 폴더에 있다(2026-11-24 확인):
  %LOCALAPPDATA%\\Microsoft\\WinGet\\Packages\\Gyan.FFmpeg_*\\ffmpeg-*\\bin\\ffmpeg.exe
  그래서 찾아 쓴다. PATH 에 있으면 그걸 먼저 쓴다.
"""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRAMES = ROOT / 'social' / 'out' / 'frames'

VOICE = os.environ.get('GEMINI_VOICE', 'Charon')          # 차분한 남성 — 시황 낭독에 맞는다. 30종 기본 음성 중 하나
# 2026-12-01 — `gemini-2.5-flash-preview-tts` 를 버린다.
#   그 모델은 200 을 주면서 오디오 없이 `finishReason: OTHER` 를 돌려주는 일이 잦다(널리 보고된 버그).
#   #31 은 컷1 만 되고 컷2 가 비었고, #33·#34 는 재시도 3회가 전부 같은 식으로 비었다.
#   현행 안정판은 `gemini-3.8-flash-tts`(2026-09-23 출시, Stable). 바꾸려면 GEMINI_TTS_MODEL.
MODEL = os.environ.get('GEMINI_TTS_MODEL', 'gemini-3.8-flash-tts')
MODEL_FALLBACK = 'gemini-3.8-flash-lite-tts'   # 3.8 계열이 막히면 — 같은 응답 형식이라 코드가 그대로 돈다
LANG = os.environ.get('GEMINI_TTS_LANG', 'ko-KR')
_DEAD: set = set()        # 지금 한도에 걸린 모델 — 한도 창이 지나면 비운다
_DEAD_AT = [0.0]          # 처음 429 를 맞은 시각
# Gemini TTS 한도는 분 단위로 찬다. 65초면 창이 넘어간다(60초 + 여유).
QUOTA_WINDOW = float(os.environ.get('TTS_QUOTA_WINDOW', '65'))
# **한 실행에서 기다려 볼 횟수.** #37 의 교훈은 '컷마다 429 를 맞지 말라' 였다 —
#   컷마다 1분씩 쉬면 영상 하나에 5분이 든다. 한 번만 기다려 보고, 그래도 막히면 edge 로 간다.
QUOTA_WAITS = int(os.environ.get('TTS_QUOTA_WAITS', '1'))
_WAITED = [0]
# 2026-11-28 'AI가 읽는 티' 줄이기 — 앵커 낭독(균일한 속도·억양)이 기계처럼 들렸다.
#   사람 진행자처럼: 핵심 숫자 앞에서 반 박자 쉼, 문장 끝을 내리고, 접속어(그런데·그래서)는 가볍게.
# ⚠️ 이 문장은 **읽히는 글이 아니라 지시문**이다. `Part.speech_metadata.style` 에 들어간다.
#   텍스트 앞에 붙이면 3.8 계열이 이것까지 소리 내어 읽는다(2026-12-01 #37: 컷당 24초).
STYLE = ('여의도 증권사 리서치센터장이 아침 방송에서 시장을 짚어 주듯. 낮고 신뢰감 있는 목소리로, '
         '핵심 숫자와 원인 단어에 힘을 주고 그 앞에서 반 박자 쉬며, 문장마다 속도와 높낮이를 달리한다. '
         '문장 끝은 단정하게 내리고, 기계처럼 일정한 속도로 읽지 않는다.')
STYLE_PREFIX = STYLE + ' 다음을 읽어 주세요: '      # speech_metadata 가 없는 옛 SDK·모델용


def ffmpeg() -> str:
    p = shutil.which('ffmpeg')
    if p:
        return p
    try:                                   # 2026-11-30 GitHub 러너(run.yml)에는 ffmpeg 가 없다 → pip 의 정적 바이너리
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    base = Path(os.environ.get('LOCALAPPDATA', '')) / 'Microsoft' / 'WinGet' / 'Packages'
    for c in base.rglob('ffmpeg.exe'):
        return str(c)
    raise RuntimeError('ffmpeg 을 못 찾았다 — winget install Gyan.FFmpeg')


def _write_audio(data: bytes, mime: str, out: Path) -> Path:
    """응답 오디오를 wav 파일로. **형식은 바이트로 판별한다 — 모델마다 다르다.**

    2026-12-01: 3.8 계열은 `generateContent` 에 **완성된 WAV**(audio/wav · 16bit · 24kHz · 모노 ·
    44바이트 RIFF 헤더)를 준다. 2.5 preview 는 헤더 없는 raw PCM 이었다.
    옛 코드는 받은 것을 무조건 PCM 으로 보고 헤더를 한 번 더 씌웠다 — 3.8 로 바꾸면 옛 헤더
    44바이트가 소리로 재생돼 맨 앞에 '틱' 이 난다. 그래서 모델 이름이 아니라 **바이트**를 본다.
    """
    if data[:4] == b'RIFF':
        out.write_bytes(data)                     # 이미 WAV — 그대로 쓴다
        return out
    m = re.search(r'rate=(\d+)', str(mime or ''))     # 'audio/L16;codec=pcm;rate=24000'
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(m.group(1)) if m else 24000)
        w.writeframes(data)
    return out


def _ask(model: str, text: str):
    """한 문장 → 응답. **스타일은 텍스트에 붙이지 않는다.**

    2026-12-01 #37: 컷마다 24초가 나왔다(목표 8초). 3.8 계열은 넘긴 텍스트를 **그대로**
    읽는다(docs: "the verbatim transcript to be spoken") — 2.5 처럼 앞에 스타일 문장을
    붙이면 그 151자를 소리 내어 읽는다. 쇼츠가 123초가 된 원인이 이것이다.
    → 스타일은 `Part.speech_metadata.style` 에 넣는다. 그 자리가 없는 옛 SDK·모델에서는
      옛 방식(앞에 붙이기)으로 내려간다.
    """
    import config
    from google import genai
    from google.genai import types
    # 음성 출력은 v1beta 에만 있다(2026-11-28 Actions 400 'Unknown name speechConfig'). 판을 못 박는다.
    cl = genai.Client(api_key=config.GEMINI_KEY, http_options=types.HttpOptions(api_version='v1beta'))
    cfg = types.GenerateContentConfig(
        response_modalities=['AUDIO'],
        speech_config=types.SpeechConfig(
            language_code=LANG,               # 한국어를 못 박는다 — 영문 약어에서 발음이 흔들렸다
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOICE))))
    try:
        part = types.Part(text=text, speech_metadata=types.SpeechMetadata(style=STYLE))
        return cl.models.generate_content(model=model,
                                          contents=[types.Content(role='user', parts=[part])],
                                          config=cfg)
    except (AttributeError, TypeError, ValueError) as e:
        print(f'  speech_metadata 를 못 써서 옛 방식으로: {type(e).__name__}', flush=True)
        return cl.models.generate_content(model=model, contents=STYLE_PREFIX + text, config=cfg)


def tts(text: str, out: Path):
    """Gemini TTS → wav. 모델이 비면 보조 모델로 한 번 더 묻는다.

    응답에 오디오가 없을 때 무엇이 비었는지 보이게 한다(한도·안전필터·빈 응답이 구분된다) —
    `'NoneType' object has no attribute 'parts'` 는 원인을 안 알려 준다(2026-12-01).
    """
    last = None
    # 한 번 한도(429)에 걸린 모델은 이 실행 안에서 다시 부르지 않는다 —
    #   #37 에서 컷마다 429 를 한 번씩 맞고 보조 모델로 넘어갔다(컷 수만큼 헛걸음).
    # ⚠️ 다만 Gemini 의 TTS 한도는 **분 단위**다(2026-12-02 #54·#55 실측: 진단용 한 번은
    #   성공하는데 연속 5컷에서 429). 그래서 '죽었다'를 영구로 보지 않고, 분이 바뀌면 되살린다.
    #   그 1분을 기다리는 쪽이 전 컷을 기계음으로 내보내는 것보다 낫다.
    if _DEAD and _WAITED[0] < QUOTA_WAITS and QUOTA_WINDOW > 0:
        wait = QUOTA_WINDOW - (time.time() - _DEAD_AT[0])
        _WAITED[0] += 1
        if wait > 0:
            print(f'  TTS 한도 — {wait:.0f}초 쉬고 같은 모델로 다시 (분당 한도 · 이 실행에서 한 번만)',
                  flush=True)
            time.sleep(wait)
        else:
            print('  TTS 한도 창이 이미 지났다 — 모델을 되살린다', flush=True)
        _DEAD.clear()
    for model in [m for m in (MODEL, MODEL_FALLBACK) if m not in _DEAD]:
        try:
            r = _ask(model, text)
            cand = (getattr(r, 'candidates', None) or [None])[0]
            parts = getattr(getattr(cand, 'content', None), 'parts', None)
            blob = getattr(parts[0], 'inline_data', None) if parts else None
            if not blob or not getattr(blob, 'data', None):
                raise RuntimeError(f'{model}: 응답에 오디오가 없다'
                                   f'(finish={getattr(cand, "finish_reason", None)} · '
                                   f'prompt_feedback={getattr(r, "prompt_feedback", None)})')
            return _write_audio(blob.data, getattr(blob, 'mime_type', ''), out)
        except Exception as e:
            last = e
            if '429' in str(e) or 'RESOURCE_EXHAUSTED' in str(e):
                if not _DEAD:
                    _DEAD_AT[0] = time.time()
                _DEAD.add(model)
            if model != MODEL_FALLBACK:
                print(f'  Gemini TTS {model} → {MODEL_FALLBACK}: {str(e)[:160]}', flush=True)
    raise last if last else RuntimeError('쓸 수 있는 TTS 모델이 없다')


def wav_sec(p: Path) -> float:
    with wave.open(str(p), 'rb') as w:
        return w.getnframes() / w.getframerate()


def build(doc_path, pad=0.45):
    doc = json.loads(Path(doc_path).read_text(encoding='utf-8'))
    d = FRAMES / doc['slug']
    pngs = sorted(d.glob('cut*.png'))
    if not pngs:
        raise RuntimeError(f'프레임이 없다 — 먼저 `python -m social.frame {doc_path}`')
    vo = d / 'vo'
    vo.mkdir(parents=True, exist_ok=True)
    FF = ffmpeg()

    secs = []
    for i, p in enumerate(pngs):
        c = doc['cards'][i] if i < len(doc['cards']) else {}
        line = c.get('short_say') or c.get('say') or ''
        w = vo / f'cut{i + 1:02d}.wav'
        if not w.exists():
            # Gemini 무료 티어는 TTS 가 **분당 3건**이다(2026-11-24 실측 429).
            #   이미 만든 wav 는 건너뛰므로 중간에 끊겨도 다시 돌리면 이어진다.
            for attempt in range(6):
                try:
                    print(f'  [{i + 1}/{len(pngs)}] 음성 생성…', flush=True)
                    tts(line, w)
                    break
                except Exception as e:
                    m = re.search(r"retryDelay': '(\d+)s", str(e)) or re.search(r'retry in ([\d.]+)s', str(e))
                    if '429' not in str(e) and 'RESOURCE_EXHAUSTED' not in str(e):
                        raise
                    wait = float(m.group(1)) + 3 if m else 25
                    print(f'      한도 — {wait:.0f}초 쉬고 재시도 ({attempt + 1}/6)', flush=True)
                    time.sleep(wait)
            else:
                raise RuntimeError(f'컷 {i + 1} 음성 생성 실패 — 한도가 계속 막는다')
        s = wav_sec(w) + pad          # 말 끝나고 조금 쉰다
        secs.append(s)
        print(f'  컷 {i + 1}: {s:.1f}초  {line[:34]}…', flush=True)

    # 음성 이어 붙이기
    lst = d / '_vo.txt'
    lst.write_text('\n'.join(f"file '{(vo / f'cut{i + 1:02d}.wav').as_posix()}'" for i in range(len(pngs))),
                   encoding='utf-8')
    allwav = d / '_vo_all.wav'
    subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(lst),
                    '-af', f'apad=pad_dur={pad}', str(allwav)], check=True, capture_output=True)

    # 프레임 목록(컷별 체류 시간 = 그 컷 음성 길이)
    flist = d / '_frames.txt'
    # 2026-12-01 — 영상 끝이 잘리던 원인. 컷마다 쉼(+pad)을 **영상에만** 넣고 음성에는
    #   끝에 한 번만 넣었다. 그래서 영상이 음성보다 `쉼 × (컷수-1)` 만큼 길었고,
    #   `-shortest` 가 그 차이를 **마지막 컷에서** 잘라 냈다(결론·CTA 가 날아간다).
    #   → v2·v3 처럼 프레임 체류 시간을 음성 길이에 맞춰 스케일하고, 자르는 옵션을 뺀다.
    #   길이가 어긋나도 이제는 마지막 프레임이 멈출 뿐 말이 잘리지는 않는다.
    total = wav_sec(allwav)
    scale = total / (sum(secs) or 1)
    rows = []
    for i, p in enumerate(pngs):
        rows.append(f"file '{p.as_posix()}'")
        rows.append(f'duration {secs[i] * scale:.3f}')
    rows.append(f"file '{pngs[-1].as_posix()}'")      # concat 규격: 마지막 파일 한 번 더
    flist.write_text('\n'.join(rows), encoding='utf-8')

    out = d / f"{doc['slug']}_voiced.mp4"
    subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', str(flist),
                    '-i', str(allwav),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-r', '30',
                    '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,'
                           'pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=0xF1F3F6',
                    '-af', 'apad', '-shortest', '-c:a', 'aac', '-b:a', '128k', str(out)],
                   check=True, capture_output=True)
    for f in (lst, flist):
        f.unlink(missing_ok=True)
    return out, sum(secs)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    out, total = build(sys.argv[1])
    print(out)
    print(f'— {total:.1f}초 · {out.stat().st_size / 1e6:.1f}MB · 소리 있음')
