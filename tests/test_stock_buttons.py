"""12-23 — 종목명만 보내도 다음 행동이 버튼으로 뜬다. 네트워크 없음."""
import pytest

import bot
import ir
import kr

NAMES = {'005930': '삼성전자', '009150': '삼성전기', '006400': '삼성SDI'}


@pytest.fixture
def sent(monkeypatch):
    out = []
    monkeypatch.setattr(bot.tg, 'send_message', lambda c, t, **k: out.append((t, k.get('reply_markup'))))
    monkeypatch.setattr(bot.db, 'upsert_user', lambda *a: None)
    monkeypatch.setattr(bot.history, 'log', lambda *a: None)
    monkeypatch.setattr('stats.log', lambda *a: None)
    monkeypatch.setattr(bot.prefs, 'remember_client_language', lambda *a: None)
    monkeypatch.setattr(bot.prefs, 'get', lambda c: dict(lang=out_lang[0], hour=8, tz='Asia/Seoul', onboarding=False))
    monkeypatch.setattr(kr, 'names', lambda refresh=False: NAMES)
    monkeypatch.setattr(kr, 'to_symbol', lambda c: (f'{c}.KS', '코스피'))
    monkeypatch.setattr(ir, 'resolve_ticker', lambda t: (1, 'Tesla, Inc.') if t == 'TSLA' else (None, None))
    monkeypatch.setattr(ir, 'watches_of', lambda c: watching)
    monkeypatch.setattr(ir, 'add_watch', lambda c, t: added.append(t))
    out_lang[0] = 'ko'; watching.clear(); added.clear()
    return out


out_lang, watching, added = ['ko'], [], []


def say(t):
    bot.handle({'chat': {'id': 7}, 'from': {}, 'text': t})


def keys(m):
    return [b['text'] for row in m[1]['keyboard'] for b in row]


@pytest.mark.parametrize('q,code', [('삼성전자', '005930'), ('005930', '005930'), ('tsla', 'TSLA'), ('$TSLA', 'TSLA')])
def test_bare_name_offers_buttons_and_each_button_works(sent, q, code):
    say(q)
    assert keys(sent[-1]) == [f'👁 감시 {code}', f'📊 분석 화면 {code}']
    watch, dash = keys(sent[-1])
    say(watch)
    assert added == [code if code == 'TSLA' else code + '.KS']
    n = len(sent); say(dash)
    assert len(sent) == n + 1 and '종목 이름이나 티커' not in sent[-1][0]


def test_ambiguous_name_lets_you_pick(sent):
    say('삼성')
    assert set(keys(sent[-1])) == set(NAMES.values())


def test_already_watching_does_not_offer_it_again(sent):
    watching.append('005930.KS'); say('삼성전자')
    assert keys(sent[-1]) == ['📊 분석 화면 005930'] and '이미 감시 중' in sent[-1][0]


def test_english_user(sent):
    out_lang[0] = 'en'; say('TSLA')
    assert keys(sent[-1]) == ['👁 Watch TSLA', '📊 Dashboard TSLA']
    say('👁 Watch TSLA')
    assert added == ['TSLA']


@pytest.mark.parametrize('t', ['안녕하세요 반갑습니다', 'hello', '오늘 시장 어때?', '/nope'])
def test_not_a_stock_gets_a_hint(sent, t):
    say(t)
    assert '종목 이름이나 티커' in sent[-1][0] and sent[-1][1] is None and not added


def test_lookup_failure_still_answers(sent, monkeypatch):
    def boom(t):
        raise OSError
    monkeypatch.setattr(ir, 'resolve_ticker', boom); say('NVDA')
    assert '종목 이름이나 티커' in sent[-1][0]
