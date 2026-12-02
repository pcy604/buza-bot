# -*- coding: utf-8 -*-
"""Gemini TTS 진단 — **왜** 기계음(edge)으로 떨어지는지 한 줄로 답한다 (2026-12-02).

쓰는 법:  python tools/tts_probe.py        (GEMINI_KEY 필요 · 네트워크 필요)

왜 필요한가
  2026-12-01 #48~#51 에서 쇼츠 음성이 전부 edge-tts(기계음)로 나왔다. 로그에는
  `쓸 수 있는 TTS 모델이 없다` 만 찍혀, "모델 ID 가 틀렸나?" 를 사람이 추측하게 만들었다.
  원인은 모델 ID 가 아니다 — 두 모델 다 **429 RESOURCE_EXHAUSTED**,
  즉 "You exceeded your current quota, please check your plan and billing details" 다.
  404 NOT_FOUND 면 ID 문제고, 429 면 한도·과금 문제다. 그 둘을 구별해 적는다.

무엇을 보나
  ① 이 키가 **볼 수 있는** 모델 목록에 TTS 모델이 있는가  → 없으면 ID/권한 문제
  ② 같은 키로 **글(텍스트)** 생성이 되는가               → 되면 키는 멀쩡, TTS 한도만 소진
  ③ 짧은 TTS 한 번                                      → 404 / 429 / 성공을 그대로 적는다
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WANT = ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts']


def main() -> int:
    key = os.environ.get('GEMINI_KEY') or os.environ.get('GOOGLE_API_KEY') or ''
    if not key:
        print('::error::GEMINI_KEY 가 없다 — 진단할 수 없다')
        return 2
    from google import genai
    from google.genai import types
    cl = genai.Client(api_key=key, http_options=types.HttpOptions(api_version='v1beta'))

    # ① 보이는 모델
    try:
        names = [m.name.split('/')[-1] for m in cl.models.list()]
    except Exception as e:
        print(f'::warning::모델 목록을 못 받았다: {type(e).__name__}: {str(e)[:200]}')
        names = []
    tts = sorted(n for n in names if 'tts' in n)
    print(f'① 이 키가 보는 TTS 모델 {len(tts)}개: {tts or "없음"}')
    for w in WANT:
        print(f'   {"있음" if w in names else "목록에 없음"} — {w}')

    # ② 같은 키로 글은 되나 (키 자체가 죽었는지 가린다)
    try:
        cl.models.generate_content(model='gemini-3.8-flash', contents='한 단어로 답해: 하늘색')
        print('② 글 생성: 된다 → 키는 살아 있다')
        alive = True
    except Exception as e:
        print(f'② 글 생성: 안 된다 ({type(e).__name__}: {str(e)[:160]})')
        alive = False

    # ③ 짧은 TTS 한 번
    verdict = []
    for m in WANT:
        try:
            cl.models.generate_content(
                model=m, contents='테스트.',
                config=types.GenerateContentConfig(
                    response_modalities=['AUDIO'],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name='Kore')))))
            print(f'③ {m}: 성공 — 음성이 나온다')
            verdict.append((m, 'ok'))
        except Exception as e:
            msg = str(e)[:240]
            code = ('429' if '429' in msg or 'RESOURCE_EXHAUSTED' in msg else
                    '404' if '404' in msg or 'NOT_FOUND' in msg else
                    '403' if '403' in msg or 'PERMISSION' in msg else '?')
            print(f'③ {m}: 실패 [{code}] {msg}')
            verdict.append((m, code))

    print('—' * 60)
    if any(v == 'ok' for _, v in verdict):
        print('진단: TTS 가 된다. 쇼츠가 edge 로 떨어졌다면 그건 다른 이유다.')
        return 0
    codes = {v for _, v in verdict}
    if codes == {'429'}:
        print('진단: **모델 ID 는 맞다. 한도·과금 문제다.**'
              ' Gemini TTS 는 무료 등급에 한도가 없거나 매우 작다 —'
              ' Google AI Studio 의 해당 프로젝트에서 결제를 켜고(유료 등급) 다시 돌려야 한다.'
              f' (키 자체는 {"살아 있다" if alive else "글 생성도 안 된다"})')
    elif '404' in codes:
        print('진단: 모델 ID 가 이 키에서 안 보인다 — ①의 목록에 있는 이름으로 '
              'social/voice.py 의 MODEL 을 바꿀 것.')
    elif '403' in codes:
        print('진단: 권한 문제 — 이 키에 TTS 사용 권한이 없다.')
    else:
        print('진단: 위 오류 그대로가 원인이다.')
    return 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
