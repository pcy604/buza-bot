# -*- coding: utf-8 -*-
"""한 영상 안에서 TTS 엔진이 섞이지 않는가 (2026-12-01 사고).

무슨 일이 있었나
  album-preview #31 실물 영상에서 **컷1만 Gemini 저음**이고 컷2~5는 edge 목소리였다.
  로그: 컷2 에서 `'NoneType' object has no attribute 'parts'` → 그 컷부터 edge 로 폴백.
  `report_shorts.tts` 가 **컷 단위로** 자기 안에서 폴백했기 때문이다. 이미 만든 컷1 은
  그대로 남아 영상 중간에 사람이 바뀐다.

고친 방식
  · `report_shorts.tts(engine=...)` — 엔진을 지정하면 그 안에서 폴백하지 않는다.
  · `social.render.narrate` 가 **영상 단위로** 결정한다: gemini 로 전 컷 → 한 컷이라도
    실패하면 만든 wav 를 전부 지우고 edge 로 전 컷 다시.

이 테스트가 실제 TTS 를 부르지 않는 이유
  이 컨테이너는 Gemini·edge 호스트에 못 닿는다. 그래서 `report_shorts.tts` 를 **가짜로
  바꿔** 컷2 에서 터지게 만들고, 결과 wav 가 전부 한 엔진에서 나왔는지만 본다.
  즉 검사 대상은 '폴백 결정 로직'이고, 음성 품질이 아니다.
"""
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

CUTS = [{'spoken': f'{i}번째 컷입니다.', 'say': f'{i}번째 컷'} for i in range(1, 6)]


def _wav(p: Path, tag: str):
    """어느 엔진이 만들었는지 알아볼 수 있는 wav — 채널 수로 표시한다."""
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(1 if tag == 'gemini' else 2)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b'\0\0' * (24000 * (1 if tag == 'gemini' else 2)))


def _engine_of(p: Path) -> str:
    with wave.open(str(p), 'rb') as w:
        return 'gemini' if w.getnchannels() == 1 else 'edge'


@pytest.fixture
def stub(monkeypatch):
    """report_shorts.tts 를 가짜로. fail_on 번째 컷에서 지정 엔진이 터진다."""
    import report_shorts as RS
    from social import render as RD
    calls = []

    def make(fail_on: int, fail_engine: str = 'gemini'):
        def tts(text, w, FF, engine=None):
            calls.append((engine, text))
            n = len([c for c in calls if c[0] == engine])
            if engine == fail_engine and n == fail_on:
                raise RuntimeError('Gemini TTS 응답에 오디오가 없다(finish=OTHER)')
            _wav(Path(w), engine)
        monkeypatch.setattr(RS, 'tts', tts)
        monkeypatch.setattr(RD, '_trim', lambda w, FF: w)      # ffmpeg 없이
        return calls
    return make


def test_all_cuts_come_from_one_engine_when_cut2_fails(stub, tmp_path, monkeypatch):
    """컷2 가 터져도 **다섯 컷 전부** 같은 엔진 — 이게 #31 버그다."""
    from social import render as RD
    monkeypatch.setenv('SHORTS_TTS', 'gemini')
    calls = stub(fail_on=2)
    out = RD.narrate(CUTS, tmp_path, 'ffmpeg', tts=True)
    assert len(out) == 5
    got = {_engine_of(w) for w, _ in out}
    assert got == {'edge'}, f'엔진이 섞였다: {got}'
    # gemini 는 컷1·2 만 시도하고 포기, edge 가 다섯 컷 전부
    assert [e for e, _ in calls].count('gemini') == 2
    assert [e for e, _ in calls].count('edge') == 5


def test_gemini_cut1_leftover_is_wiped(stub, tmp_path, monkeypatch):
    """컷1 gemini wav 가 **지워져야** 한다 — 안 지우면 `w.exists()` 로 재사용돼 섞인다."""
    from social import render as RD
    monkeypatch.setenv('SHORTS_TTS', 'gemini')
    stub(fail_on=2)
    out = RD.narrate(CUTS, tmp_path, 'ffmpeg', tts=True)
    assert _engine_of(out[0][0]) == 'edge', '컷1 에 gemini 잔재가 남았다'


def test_no_failure_keeps_gemini(stub, tmp_path, monkeypatch):
    """다 되면 gemini 그대로 — 멀쩡한데 edge 로 떨어지면 품질 손해다."""
    from social import render as RD
    monkeypatch.setenv('SHORTS_TTS', 'gemini')
    calls = stub(fail_on=99)
    out = RD.narrate(CUTS, tmp_path, 'ffmpeg', tts=True)
    assert {_engine_of(w) for w, _ in out} == {'gemini'}
    assert [e for e, _ in calls].count('edge') == 0


def test_both_engines_dead_falls_back_to_silence(stub, tmp_path, monkeypatch):
    """둘 다 죽어도 영상은 낸다(무음) — 발행이 멈추는 것보다 낫다."""
    from social import render as RD
    monkeypatch.setenv('SHORTS_TTS', 'gemini')
    calls = []

    def tts(text, w, FF, engine=None):
        calls.append(engine)
        raise RuntimeError('죽었다')
    import report_shorts as RS
    monkeypatch.setattr(RS, 'tts', tts)
    monkeypatch.setattr(RD, '_silence', lambda sec, w, FF: (_wav(Path(w), 'edge'), Path(w))[1])
    out = RD.narrate(CUTS, tmp_path, 'ffmpeg', tts=True)
    assert len(out) == 5 and set(calls) == {'gemini', 'edge'}


def test_report_shorts_tts_does_not_fall_back_when_engine_is_pinned(monkeypatch, tmp_path):
    """`engine='gemini'` 면 **그 안에서** edge 로 넘어가지 않는다 — 폴백은 호출자 책임.

    edge 경로는 `edge_tts.Communicate(...)` 를 부른다. 가짜 모듈을 sys.modules 에 끼워
    **불렸는지**를 센다(실제 호출 수를 보는 단언이다 — 없는 함수를 patch 하면 장식이다).
    """
    import types
    import report_shorts as RS
    from social import voice as VO
    monkeypatch.setattr(VO, 'tts', lambda t, w: (_ for _ in ()).throw(RuntimeError('빈 응답')))
    hits = []
    fake = types.ModuleType('edge_tts')
    fake.Communicate = lambda *a, **k: hits.append(a) or types.SimpleNamespace(save=lambda p: None)
    monkeypatch.setitem(sys.modules, 'edge_tts', fake)
    with pytest.raises(RuntimeError):
        RS.tts('안녕하세요.', tmp_path / 'a.wav', 'ffmpeg', engine='gemini')
    assert hits == [], f'engine 을 못 박았는데도 edge 를 {len(hits)}번 불렀다'


def test_report_shorts_tts_edge_pinned_skips_gemini(monkeypatch, tmp_path):
    """`engine='edge'` 면 Gemini 를 **아예 시도하지 않는다** — 재생성이 느려지지 않게."""
    import types
    import report_shorts as RS
    from social import voice as VO
    tried = []
    monkeypatch.setattr(VO, 'tts', lambda t, w: tried.append(1))
    async def _save(p):
        Path(p).write_bytes(b'')          # 코루틴이어야 한다 — 아니면 edge 가 4회 재시도(21초)
    fake = types.ModuleType('edge_tts')
    fake.Communicate = lambda *a, **k: types.SimpleNamespace(save=_save)
    monkeypatch.setitem(sys.modules, 'edge_tts', fake)
    try:
        RS.tts('안녕하세요.', tmp_path / 'a.wav', 'ffmpeg', engine='edge')
    except Exception:
        pass                      # ffmpeg 가 없어 뒤에서 터지는 건 이 테스트의 관심이 아니다
    assert tried == [], 'edge 를 못 박았는데 Gemini 를 불렀다'


# ── 워크플로 안정성 (#5) ────────────────────────────────────────────────────
def test_review_video_fails_loudly_when_there_is_no_recipient(tmp_path, monkeypatch, capsys):
    """옛 워크플로는 `send_video(...) && echo '영상 발송'` 이었다. send_video 는 실패해도
    False 를 **돌려줄 뿐**이라 OWNER_CHAT 이 비어도 '영상 발송'이 찍혔다(2026-12-01 #31 로그)."""
    sys.path.insert(0, str(ROOT / 'tools'))
    import send_review_video as SV
    monkeypatch.setenv('OWNER_CHAT', '')
    import config
    monkeypatch.setattr(config, 'OWNER_CHAT', '', raising=False)
    f = tmp_path / 'a.mp4'
    f.write_bytes(b'x' * 4096)
    assert SV.main(['x', str(f)]) == 2
    assert '::error::' in capsys.readouterr().out


def test_review_video_fails_when_the_file_is_missing(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / 'tools'))
    import send_review_video as SV
    monkeypatch.setenv('OWNER_CHAT', '12345')
    assert SV.main(['x', str(tmp_path / 'nope.mp4')]) == 3


def test_review_video_fails_when_telegram_refuses(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / 'tools'))
    import report_shorts as RS
    import send_review_video as SV
    monkeypatch.setenv('OWNER_CHAT', '12345')
    monkeypatch.setattr(RS, 'send_video', lambda *a, **k: False)
    f = tmp_path / 'a.mp4'
    f.write_bytes(b'x' * 4096)
    assert SV.main(['x', str(f)]) == 4


def test_review_video_succeeds_only_on_a_real_send(tmp_path, monkeypatch, capsys):
    sys.path.insert(0, str(ROOT / 'tools'))
    import report_shorts as RS
    import send_review_video as SV
    monkeypatch.setenv('OWNER_CHAT', '12345')
    sent = []
    monkeypatch.setattr(RS, 'send_video', lambda chat, p, cap: sent.append(chat) or True)
    f = tmp_path / 'a.mp4'
    f.write_bytes(b'x' * 4096)
    assert SV.main(['x', str(f)]) == 0 and sent == ['12345']
    assert '영상 발송' in capsys.readouterr().out


def test_workflow_no_longer_installs_fonts_through_with_deps():
    """#32 는 `playwright install --with-deps` 안의 fonts-ipafont-gothic apt 에서 죽었다."""
    wf = (ROOT / '.github/workflows/album-preview.yml').read_text(encoding='utf-8')
    # 주석에는 옛 명령이 **왜 사라졌는지** 적혀 있다 — 실행되는 줄만 본다
    cmds = '\n'.join(l for l in wf.splitlines() if not l.lstrip().startswith('#'))
    assert '--with-deps' not in cmds, 'apt 미러 하나에 무인 실행이 걸린다'
    assert 'tools/apt_install.sh' in cmds and 'playwright install chromium' in cmds
    assert "&& echo '영상 발송'" not in cmds, '거짓 성공 로그'
    assert 'tools/send_review_video.py' in cmds
    assert 'sudo apt-get install' not in cmds, '맨 apt 설치가 남아 있다 — apt_install.sh 를 쓸 것'


def test_apt_helper_never_fails_the_job_but_says_so():
    """없어도 되는 꾸러미 하나로 잡이 죽으면 안 된다 — 대신 ::warning 을 남긴다."""
    sh = (ROOT / 'tools/apt_install.sh').read_text(encoding='utf-8')
    assert '::warning::' in sh and 'exit 0' in sh and 'archive.ubuntu.com' in sh


# ── 거짓 로그 (#31 과 같은 병) ───────────────────────────────────────────────
def test_notts_run_says_silent_not_an_engine_name(tmp_path, monkeypatch, capsys):
    """`--no-tts` 는 무음이다. '[edge]' 라고 찍으면 로그가 거짓말을 한다(2026-12-01 실측)."""
    from social import render as RD
    monkeypatch.setattr(RD, '_silence', lambda sec, w, FF: (_wav(Path(w), 'edge'), Path(w))[1])
    RD.narrate(CUTS, tmp_path, 'ffmpeg', tts=False)
    out = capsys.readouterr().out
    assert '무음' in out and '[edge]' not in out and '[gemini]' not in out


def test_leftover_wavs_from_an_earlier_build_are_not_reused(stub, tmp_path, monkeypatch):
    """앞 판이 남긴 gemini wav 를 이번 판이 집어 쓰면 다시 목소리가 섞인다."""
    from social import render as RD
    monkeypatch.setenv('SHORTS_TTS', 'gemini')
    vo = tmp_path / 'vo'
    for i in range(1, 6):
        _wav(vo / f'c{i:02d}.wav', 'gemini')       # 앞 판의 잔재
    stub(fail_on=1)                                 # 이번 판은 gemini 가 죽는다
    out = RD.narrate(CUTS, tmp_path, 'ffmpeg', tts=True)
    assert {_engine_of(w) for w, _ in out} == {'edge'}, '잔재를 다시 썼다'


def test_gemini_retries_the_cut_before_giving_up_on_the_engine(monkeypatch, tmp_path):
    """#33: `finish=OTHER` 로 한 컷이 비었다. 요청 단위로 가끔 비는 것이라 먼저 다시 묻는다.

    한 컷 때문에 영상 전체를 edge 로 내리면 좋은 목소리를 공짜로 버린다.
    """
    import time as _t
    import report_shorts as RS
    from social import voice as VO
    monkeypatch.setattr(_t, 'sleep', lambda s: None)
    monkeypatch.setattr(RS.time, 'sleep', lambda s: None)
    n = []

    def flaky(text, w):
        n.append(1)
        if len(n) < 3:
            raise RuntimeError('Gemini TTS 응답에 오디오가 없다(finish=FinishReason.OTHER)')
        Path(w).write_bytes(b'')
    monkeypatch.setattr(VO, 'tts', flaky)
    RS.tts('안녕하세요.', tmp_path / 'a.wav', 'ffmpeg', engine='gemini')
    assert len(n) == 3, f'다시 묻지 않았다(호출 {len(n)}회)'


def test_gemini_still_gives_up_after_the_retries(monkeypatch, tmp_path):
    """끝내 안 되면 올려 보낸다 — 여기서 edge 로 넘어가면 목소리가 섞인다."""
    import report_shorts as RS
    from social import voice as VO
    monkeypatch.setattr(RS.time, 'sleep', lambda s: None)
    n = []
    monkeypatch.setattr(VO, 'tts', lambda t, w: n.append(1) or (_ for _ in ()).throw(RuntimeError('비었다')))
    with pytest.raises(RuntimeError):
        RS.tts('안녕하세요.', tmp_path / 'a.wav', 'ffmpeg', engine='gemini')
    assert len(n) == 3


def test_review_bundle_is_pushed_before_the_telegram_send():
    """#33: 발송이 먼저라 OWNER_CHAT 이 비어 멈췄고, 영상을 받을 두 번째 길까지 막혔다."""
    wf = (ROOT / '.github/workflows/album-preview.yml').read_text(encoding='utf-8')
    cmds = '\n'.join(l for l in wf.splitlines() if not l.lstrip().startswith('#'))
    assert cmds.index('review-shorts') < cmds.index('tools/send_review_video.py')


def test_breath_goes_into_the_audio_not_just_the_frame_times(tmp_path, monkeypatch):
    """컷 사이 호흡은 **음성에 들어가야** 들린다 (2026-12-01 차니 ④).

    프레임 체류 시간에만 더하면 `build` 의 `scale = total / sum(rows)` 가 그만큼 되돌린다.
    실측: 호흡 0.18×5=0.9초를 더했는데 영상 41.27초 · 음성 41.20초 — 아무 데도 없었다.
    """
    from social import render as RD
    assert 0.15 <= RD.BREATH <= 0.2, RD.BREATH
    made = []
    monkeypatch.setattr(RD, '_silence', lambda sec, w, FF: (_wav(Path(w), 'edge'), Path(w))[1])
    monkeypatch.setattr(RD, '_breathe', lambda w, FF: made.append(w) or w)
    RD.narrate(CUTS, tmp_path, 'ffmpeg', tts=False)
    assert len(made) == len(CUTS), '무음 판에도 호흡이 붙어야 한다'

    src = (ROOT / 'social/render.py').read_text(encoding='utf-8')
    assert 'apad=pad_dur' in src, '호흡을 wav 에 붙이는 코드가 없다'
    assert 'sec = wav_sec(w)              #' in src, '프레임 시간에 호흡을 또 더하면 길이가 어긋난다'


def test_style_goes_in_speech_metadata_not_into_the_spoken_text(monkeypatch, tmp_path):
    """#37: 컷당 24초(목표 8초) · 쇼츠 123초. 3.8 계열은 텍스트를 **그대로** 읽는다.

    2.5 처럼 스타일 문장을 앞에 붙이면 그 151자를 소리 내어 읽는다 — 그게 3배의 정체다.
    스타일은 `Part.speech_metadata.style` 에 들어가야 한다.
    """
    import config
    from google.genai import types as T
    from social import voice as VO
    seen = {}

    class _M:
        def generate_content(self, model, contents, config):
            seen['model'], seen['contents'] = model, contents
            raise RuntimeError('여기까지만')

    class _C:
        models = _M()

    monkeypatch.setattr(config, 'GEMINI_KEY', 'x', raising=False)
    monkeypatch.setattr(VO.genai if hasattr(VO, 'genai') else T, 'x', 0, raising=False)
    import google.genai as g
    monkeypatch.setattr(g, 'Client', lambda **k: _C())
    with pytest.raises(RuntimeError):
        VO._ask('gemini-3.8-flash-tts', '오늘 코스피가 올랐습니다.')
    c = seen['contents']
    assert isinstance(c, list) and c[0].parts[0].text == '오늘 코스피가 올랐습니다.', c
    assert VO.STYLE not in c[0].parts[0].text, '스타일이 읽히는 글에 섞였다'
    assert c[0].parts[0].speech_metadata.style == VO.STYLE


def test_style_is_an_instruction_not_a_sentence_to_read():
    """'…읽어 주세요:' 로 끝나면 그 자체가 읽힐 말처럼 보인다 — 지시문으로 쓴다."""
    from social import voice as VO
    assert not VO.STYLE.rstrip().endswith(':'), VO.STYLE[-20:]
    assert '읽어 주세요' not in VO.STYLE


def test_real_audio_length_is_checked_against_the_script_target():
    """#37: 대본 린트는 글자 수 어림만 본다 — 실제 123초가 그대로 나갔다."""
    src = (ROOT / 'social/render.py').read_text(encoding='utf-8')
    i = src.index('total = wav_sec(allwav)')
    seg = src[i:i + 900]
    assert '::error::' in seg and 'TOTAL_HI' in seg, '실제 길이를 재는 검사가 없다'


def test_a_quota_exhausted_model_is_not_retried_every_cut(monkeypatch, tmp_path):
    from social import voice as VO
    VO._DEAD.clear()
    # 2026-12-02 — 한도가 **분 단위**라 한 실행에서 **한 번은** 기다렸다 다시 부른다
    #   (#54: 진단 1회는 성공, 연속 5컷에서 429). 여기서는 그 한 번을 쓴 것으로 두고
    #   '그 뒤로는 컷마다 다시 부르지 않는가' 를 본다 — #37 의 교훈은 그것이다.
    monkeypatch.setattr(VO, 'QUOTA_WAITS', 0)
    calls = []

    def ask(model, text):
        calls.append(model)
        raise RuntimeError('429 RESOURCE_EXHAUSTED')
    monkeypatch.setattr(VO, '_ask', ask)
    for _ in range(3):
        try:
            VO.tts('안녕하세요.', tmp_path / 'a.wav')
        except Exception:
            pass
    assert calls == [VO.MODEL, VO.MODEL_FALLBACK], f'한도 걸린 모델을 다시 불렀다: {calls}'
    VO._DEAD.clear()


def test_one_minute_quota_gets_one_wait_then_falls_back(monkeypatch, tmp_path):
    """#54·#55 — 진단용 한 번은 성공하는데 연속 5컷에서 429. 한도가 **분 단위**다.

    그 1분을 한 번 기다려 보는 쪽이 전 컷을 기계음으로 내보내는 것보다 낫다.
    다만 컷마다 1분씩 쉬면 영상 하나에 5분이 든다 — **한 실행에 한 번만**이다.
    """
    from social import voice as VO
    VO._DEAD.clear()
    VO._WAITED[0] = 0
    monkeypatch.setattr(VO, 'QUOTA_WINDOW', 0.01)      # 테스트에서 진짜로 1분 쉬지 않는다
    monkeypatch.setattr(VO, 'QUOTA_WAITS', 1)
    calls = []

    def ask(model, text):
        calls.append(model)
        raise RuntimeError('429 RESOURCE_EXHAUSTED')
    monkeypatch.setattr(VO, '_ask', ask)
    for _ in range(4):
        try:
            VO.tts('안녕하세요.', tmp_path / 'a.wav')
        except Exception:
            pass
    # 첫 바퀴 2번(주·보조) + 기다린 뒤 한 바퀴 2번 = 4번. 그 뒤로는 한 번도 안 부른다.
    assert len(calls) == 4, f'부른 횟수 {len(calls)}: {calls}'
    assert VO._WAITED[0] == 1
    VO._DEAD.clear()
    VO._WAITED[0] = 0
