# -*- coding: utf-8 -*-
"""RBLX 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-17 (반영 공시 2026-10-29)
출처 코드
  ANNUAL = 10-K(2026-02-11 제출)
  EARN   = 10-Q 공시(2026-10-29)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-10-29'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-17'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-10-29)',
    'DECK': '10-Q 공시(2026-10-29)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'RBLX', 'name': 'Roblox Corp', 'exchange': 'NYSE',
           'sector': '가상 세계·메타버스 플랫폼', 'cik': 1315098}

# 이 필드는 autogen.py를 다시 돌려도 덮어쓰지 않는다 — 사람이 확인·보정한 값을 지키는
# 장치. 검수하다가 "이 값은 이게 맞다"고 확정한 필드의 경로를 여기 추가하면 된다.
# (경로 형식: 'HISTORY.founded', 'LEADERSHIP.ceo.bio', 'TAM.estimates' …)
# 여기 없어도, 새로 뽑은 값이 비었는데 기존 값이 있으면 기존 값이 자동으로 유지된다.
LOCKED = []

# 이번 재생성에서 **새로 뽑지 못해 옛 값을 그대로 쓴** 필드와, 그 값이 만들어진 날.
# 비어 있으면 이 파일의 모든 값이 이번 생성분이라는 뜻이다.
# 예전에는 이 정보가 콘솔에만 찍혀서, 파일은 BUILT_AT=오늘 인데 내용의 절반이
# 한 달 전 값인 상태를 아무도 알 수 없었다(러너 실행분은 로그도 안 본다).
# 완전히 새로 뽑고 싶으면: python decks/autogen.py TICKER --fresh
CARRIED_OVER = {'SHARES.note': '2026-11-16'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    'DAU 127.0백만 명 대상 몰입형 가상 경험 및 창작 플랫폼 제공',
    '가상 통화 Robux 판매 및 개발자 수익 배분 구조 운영',
    '프로그램 방식의 인게임 광고 및 지식재산권(IP) 라이선싱 사업'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 2004,
    'listed': 2021,
    'listing_type': 'IPO',
    'listing_date': '',
    'founders': 'David Baszucki, Erik Cassel',
    'timeline': [
        ('2004', '회사 설립'),
        ('2021', '뉴욕증권거래소(NYSE) 직상장(RBLX)', True),
        ('2025', '네바다주로 본사 재설립 완료'),
        ('2025', 'Creator Rewards Program 출시'),
        ('2025', '연령 확인(Age-check) 시스템 도입', True)
    ],
    'employees': [('FY2025 10-K', 3065)],
    'employee_src': 'FY2025 10-K 공식 집계',
    'chart_annotations': [
        (2025, 3, '1 +136% 변동'),
        (2021, 11, '2 -74% 변동')
    ],
    'note': '로블록스는 DAU 127.0백만 명과 연간 참여 시간 123.9십억 시간을 기록하며 확장 중이나, 2025 회계연도 기준 $1.1B의 순손실을 기록함. 전 세계적인 아동 보호 규제와 연령 확인 시스템(Age-check) 도입에 따라 운영 비용이 증가하고 있음. 개발자 생태계 확장을 위해 Creator Rewards Program 도입 및 Developer Exchange Program 환전율 인상을 단행함.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2025.03→2025.07', "pct": '+136%', "range": '$52.96→$125.03', "reason": '1분기 실적 호조와 DAU 급증, 구글과의 광고 파트너십 등으로 주가 급등.'},
    {"no": 2, "dir": 'down', "period": '2021.11→2022.05', "pct": '-74%', "range": '$113.79→$30.00', "reason": '단일 계기 미확인 — 메타버스 기대감과 코로나 수혜 감소 혼재'}
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {'TME': 'Tencent Music Entertainment Group', 'RBLX': 'Roblox Corp'},
    'ciks': {'TME': 1744676, 'RBLX': 1315098},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'David Baszucki', 'role': 'CEO', 'since': 2004,
            'bio': '2004년 로블록스 공동 창업. 창립 이후 현재까지 사장 겸 CEO이자 이사회 의장직을 역임 중이며 회사의 전략적 비전을 총괄함.'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Amy Marie Rawlings', 'CAO', ''),
        ('Mark Reinstra', 'Chief Legal Off. · Corp. Sec.', ''),
        ('Sean Jack Buckley', 'Chief People · Systems Officer', ''),
        ('Matthew D Kaufman', 'Chief Safety Officer', ''),
        ('Naveen K. Chopra', 'CFO', '')
    ],
    'note': '데이비드 바주스키(David Baszucki) 대표가 차등 의결권 구조를 통해 지배력을 집중하고 있음.',
    'rsu_note': '',
}

SHARES = {
    'note': '주식기준보상(RSU/스톡옵션) 행사 및 잠재적 주식 발행에 따른 기존 주주지분 희석 가능성이 원문에 기술됨.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Roblox Platform', None, None)],
    'detail': [
        ('Roblox Platform',
         '가상 경험 탐색, 소셜 연결, 창작 툴 및 클라우드 인프라를 포함하는 단일 운영 부문.', None, 0)
    ],
    'by_geo': [],
    'competitors': ['Amazon', 'Apple', 'Meta Platforms', 'Google', 'Microsoft', 'Tencent', 'Epic Games', 'Valve', 'Roblox competitors'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2026',
    'kpis': [
        ('매출', '$1.57B', '+16% YoY', 'up'),
        ('영업이익', '$-283.0M', '+4% YoY', 'up'),
        ('순이익', '$-227.0M', '+11% YoY', 'up'),
        ('영업현금흐름', '$629.0M', '+42% YoY', 'up'),
        ('현금', '$1.09B', '+7% YoY', 'up')
    ],
    'facts': [
        ('DAU', '평균 일간 활성 사용자', '138.0M'),
        ('매출', '전년 동기 대비 증가한 분기 매출', '$1,572.0M'),
        ('부킹', '해당 분기 총 부킹', '$1,697.0M'),
        ('현금', '보유 중인 현금 및 현금성 자산', '$1,093.0M'),
        ('인프라비', '인프라 및 트러스트앤세이프티 비용', '$385.0M'),
        ('연구개발', '연구개발 비용', '$435.0M'),
        ('자사주', '9개월 누적 자사주 매입 규모', '$576.0M')
    ],
    'quotes': [
        
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 10, 'growth_years': 2, 'competitors': 9, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '10-K가 지목한 동급 경쟁사 2곳 중 시총 1위($49.7B) → 10점', '20%+ 성장 가능 연수': '2년 (2026 +43% · 과거 2023~2025 CAGR +32%) → 4점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 9곳 → -2점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 신시장 CAGR.'

INCOME_NOTE = '2021년 $1.9B 규모였던 매출이 2025년 $4.9B까지 꾸준히 확장. 같은 기간 순이익은 2021년 -$0.5B에서 2023년 -$1.2B로 적자 폭이 확대된 후 2025년 -$1.1B를 기록하며 지속적인 손실 구조 고착화.'
BALANCE_NOTE = '현금성 자산은 2021년 $3.0B에서 2023년 $0.7B 수준까지 급감했다가 2025년 $1.2B로 일부 회복. 대규모 적자 누적에도 불구하고 플랫폼 생태계 확장을 통한 자본 유지 구조 형성.'
CASHFLOW = {
    'note': '영업현금흐름은 2021년 $0.6B에서 2022년 $0.4B로 둔화되었으나, 2023년 $0.5B, 2024년 $0.8B를 거쳐 2025년 $1.8B로 급증. 현금 창출력이 본격적으로 개선되는 추세.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'metaverse gaming platform 시장',
    'estimates': [],  # ⚠️ 자동생성: 뉴스 검색에서도 명확한 시장규모 숫자를 못 찾음
    'note': '' or '',

}

CHECKPOINTS = [
    ('2027년 Q1', '앱스토어 직접 출판 프레임워크 출시', '자체 플랫폼 외 유통 채널 다변화를 통한 수수료 절감 여부 확인', 'high'),
    ('2027년 Q4', 'Universal Player 통한 외부 게임 이식 속도', '타사 IP 유입이 실제 플랫폼 체류 시간과 부킹 성장으로 직결되는지 검증', 'high'),
    ('2026년 Q4~', 'Q4 부킹 YoY 10~15% 감소 가이던스 현실화 여부', '높은 기저효과와 대작 게임 출시 영향이 단기 실적에 미치는 충격 강도 측정', 'mid'),
    ('2027년~', 'AI 및 인프라 고정비용의 영업 레버리지 전환', '인프라 투자 증가세 대비 매출 성장 속도가 비용을 추월하여 수익성이 개선되는지 확인', 'high'),
    ('2027년 2월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $-0.49 (범위 $-0.52~$-0.44) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $7.0B · EPS $-1.43 (애널리스트 26명)', 'high')
]
CHECKPOINT_NOTE = 'Universal Player를 통한 외부 게임 대량 유입과 AI 기반 제작 생산성 향상이 고정비 부담을 상쇄하고 실질적 부킹 성장으로 이어지는지가 투자 논리의 핵심임.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '메타버스·게임 플랫폼', 'chain': ['클라우드 인프라', '엔진·개발 툴', '콘텐츠 제작·운영', '플랫폼 유통·결제', '최종 유저'], 'position': 3, 'spans': [1, 2, 3, 4], 'position_note': '로블록스는 무료 개발 툴(Roblox Studio), 클라우드 인프라, 자체 가상 통화(Robux) 결제 시스템을 수직 통합하여 개발자와 유저를 연결하는 플랫폼 독점력을 보유함.', 'cycle': '전 세계 청소년 및 고연령층의 모바일·콘솔 참여 시간이 증가하는 추세이나, 지역별 거시경제 요인 및 아동 보호 규제 강화에 영향을 받음.', 'drivers': ['일일 활성 사용자(DAU) 및 총 참여 시간', '개발자 생태계 보상 및 수익화 정책', '글로벌 아동 보호 및 개인정보 규제']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': '로블록스는 이용자가 직접 가상 세계를 만들고 즐기는 글로벌 메타버스 플랫폼으로 소액 결제를 통한 가상화폐(Robux) 판매로 돈을 번다. 최근 인공지능 기반 제작 도구 도입과 외부 대형 게임의 플랫폼 이식을 지원하는 Universal Player 전략을 통해 콘텐츠 생태계를 확장하고 있다. 다만 강화된 아동 안전 규제와 의무 연령 확인 시스템 도입으로 단기적인 성장 정체기를 거치는 중이다.', 'must_happen': ['2027년 Q1 앱스토어 직접 출판 프레임워크 론칭', '2027년 Q4 Universal Player를 통한 외부 IP 게임 이식 가시화', '연간 일간 활성 사용자(DAU) 1억 5천만 명 돌파'], 'breaks_if': ['연속 2개 분기 이상 일간 활성 사용자(DAU) 증가세 둔화 또는 감소', '규제 대응 및 법적 소송 관련 비용이 매출 증가 속도를 지속적으로 상회', '일일 유료 결제 사용자(Daily Payer) 수의 지속적인 하향 추세']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $4.9B(전년 대비 +35.8%), 영업이익 $-1.2B(OPM -25.2%), 순이익 $-1.1B.\n매출은 최근 6개 회계연도 연속 증가.\n영업활동 현금흐름 $1.8B · 보유 현금 $1.2B.'
