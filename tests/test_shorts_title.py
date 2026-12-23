"""12-23 — 쇼츠·릴스 제목과 늦게 도착한 발행 승인."""
import pytest

from social import auto as A

KR = ('코스피 +1.0%(5,223), 코스닥 -0.5%. 코스피는 장중 +2.7%까지 올랐다가 +1.0%로 마감했다(고점에서 1.7%p 반납). 종목 63%가 올랐다.')


@pytest.mark.parametrize('kind,date,s,want', [
    ('kr', '2026-12-23', KR, '코스피 장중 +2.7% → +1.0% 마감 | 12/23(수) 한국 증시'),
    ('kr', '2026-12-17', '코스피 +2.3%(5,154), 코스닥 +1.5%. 종목 56%가 올랐다.', '코스피 +2.3% · 코스닥 +1.5% | 12/17(목) 한국 증시'),
    ('daily', '2026-12-22', 'S&P500 -0.4%, 나스닥 -1.1%, 필라델피아 반도체 -4.6%. 종목 55%가 내렸다.',
     'S&P500 -0.4% · 나스닥 -1.1% · 반도체 -4.6% | 12/22(화) 미국 증시'),
    ('kr', '2026-12-23', '', '마감 시황 | 12/23(수) 한국 증시'),
])
def test_title(kind, date, s, want):
    t = A.shorts_text(kind, date, s)
    assert t['title'] == want and t['youtube'][0] == want + ' #Shorts' and len(t['youtube'][0]) <= 86
    assert t['reels'][0].startswith(want) and '권유가 아닙니다' in t['reels'][0] and '권유가 아닙니다' in t['youtube'][1]


def test_late_approval_asks_again(monkeypatch):
    import tg
    from social import cli, queue
    sent, pub = [], []
    monkeypatch.setattr(A.config, 'OWNER_CHAT', '1')
    monkeypatch.setattr(tg, 'send_message', lambda c, t, **k: sent.append((t, k.get('reply_markup'))))
    monkeypatch.setattr(queue, 'get', lambda i: dict(status='draft', platform='youtube', payload=dict(texts=['t'], images=['u'])))
    monkeypatch.setattr(queue, 'set_status', lambda *a, **k: None)
    monkeypatch.setattr(cli, '_publisher', lambda p: lambda t, i: pub.append(1) or 'VID')
    assert A.handle_owner_text('1', '✅ 발행 #5', age_s=7 * 3600) and not pub
    assert '다시 눌러' in sent[-1][0] and sent[-1][1]['keyboard'][0][0]['text'] == '✅ 발행 #5'
    assert A.handle_owner_text('1', '✅ 발행 #5', age_s=20) and pub and 'youtube.com/shorts/VID' in sent[-1][0]
