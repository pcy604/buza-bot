# -*- coding: utf-8 -*-
"""TSLA 딥리포트 데이터셋 — autogen.py 자동 초안(⚠️ 검수 전 발행 금지).

TECH·VALUATION·QUANT 섹션은 라이브 계산이라 이 파일엔 없음
(deck_pages.py의 live.technical_snapshot / _valuation_note / _quant_note 참고).

생성: autogen.py, 2026-12-20 (반영 공시 2026-10-22)
출처 코드
  ANNUAL = 10-K(2026-01-29 제출)
  EARN   = 10-Q 공시(2026-10-22)
  YF     = Yahoo Finance 비공식 chart API
"""

AS_OF = '2026-10-22'          # 반영한 최신 실적 공시일(표지 라벨)
BUILT_AT = '2026-12-20'       # 초안 생성일(신선도 게이트·차트 기준연도)
# PRICE_ASOF 는 더 쓰지 않는다 — 가격은 렌더 시점에 새로 받아오므로 날짜도 그때 유도한다.
# 여기 박아두면 최신 가격에 옛 날짜가 붙는다(TSLA 실측 25일, 발행된 IONQ 11일 어긋남).

SRC = {
    'PR': '10-Q 공시(2026-10-22)',
    'DECK': '10-Q 공시(2026-10-22)',
    'YF': 'Yahoo Finance chart API',
}

COMPANY = {'ticker': 'TSLA', 'name': 'Tesla, Inc.', 'exchange': 'Nasdaq',
           'sector': '전기차·에너지저장·AI', 'cik': 1318605}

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
CARRIED_OVER = {'HISTORY.founders': '2026-11-29', 'LEADERSHIP.ceo.bio': '2026-11-29', 'LEADERSHIP.ceo.since': '2026-11-29', 'SEGMENTS.by_geo': '2026-11-29', 'SEGMENTS.competitors': '2026-11-29', 'TAM.note': '2026-11-29'}

# 비전문가용 3줄 — 무엇을 파나 / 누가 사나 / 어떻게 돈을 버나. 1p 종합평가 맨 위에 뜬다.
BUSINESS = [
    '2025년 전기차 164만 대 인도(매출 $65.8B)',
    'Megapack 등 에너지저장 46.7GWh 배치',
    'FSD 및 2025년 6월 로보택시 플랫폼 개시'
]

# ⚠️ 자동생성 초안 — 아래 전 항목 사람 검수 필요(특히 timeline·note류)
HISTORY = {
    'founded': 2003,
    'listed': 2017,
    'listing_type': 'IPO',
    'listing_date': '2017-01-27',
    'founders': 'Martin Eberhard, Marc Tarpenning',
    'timeline': [
        ('2003', '델라웨어주에서 법인 설립'),
        ('2010', '나스닥 증권거래소 신규 상장(IPO)', True),
        ('2021', '실시간 운전 데이터 기반 자체 자동차 보험 상품 출시'),
        ('2022', '상용 전기 트럭 테슬라 세미(Semi) 초기 인도 개시'),
        ('2024', '본사 및 법인 관할지를 텍사스주로 공식 이전'),
        ('2025', '자율주행 승차공유 서비스 로보택시(Robotaxi) 공식 런칭', True),
        ('2025', '신형 모델 Y 출시로 전 차종 라인업 리프레시 완료'),
        ('2026', '텍사스 자체 리튬 정제공장 상업 가동 개시', True)
    ],
    'employees': [('December 31, 2025', 134785)],
    'employee_src': 'December 31, 2025 공식 집계',
    'chart_annotations': [
        (2020, 3, '1 +375% 변동'),
        (2022, 7, '2 -59% 변동')
    ],
    'note': '2025년 총 매출 $94.8B(전년비 3% 감소) 및 당기순이익 $3.79B(전년비 47% 감소)를 기록하며 전기차 수요 둔화와 OBBBA에 따른 세제 혜택 축소 영향에 직면함. 반면 에너지 저장 부문은 46.7GWh를 배치하며 매출 $12.8B(27% 증가) 및 29.8%의 매출총이익률을 기록해 차세대 수익원으로 안착함. 2025년 6월 로보택시 서비스 개시와 슈퍼컴퓨터 Cortex 증설 등 피지컬 AI 및 자율주행 중심의 사업 모델 고도화에 주력 중임.',
}

# 급등/급락 구간 자동탐지(가격만) + 과거 뉴스RSS 검색(구글뉴스 after:/before: 연산자,
# API 키 불필요)으로 이유 추정 — reason이 "단일 계기 미확인"이면 뉴스에서 명확한
# 계기를 못 찾았다는 뜻(지어내지 않음).
PRICE_MOVES = [
    {"no": 1, "dir": 'up', "period": '2020.03→2020.08', "pct": '+375%', "range": '$34.93→$166.11', "reason": '단일 계기 미확인 — 공장 가동 중단 악재와 배터리데이 기대감 혼재됨.'},
    {"no": 2, "dir": 'down', "period": '2022.07→2022.12', "pct": '-59%', "range": '$297.15→$123.18', "reason": '머스크의 대규모 지분 매각과 성장 둔화 우려, 자율주행 수사 직면함'}
]

# 경쟁사 CIK — 10-K 언급 이름 중 시총이 비슷한 자릿수(0.05~20배)인 후보만 자동 매칭
# (판단이 필요한 부분을 시총비교라는 결정론적 기준으로 대체). 후보가 없으면 빈 dict —
# 그러면 사업부문 페이지의 경쟁사 비교 섹션이 조용히 생략됨(가짜 비교 안 보여줌).
# 'ciks'는 build.py가 자동등록 시 peers=로 그대로 넘길 CIK 맵.
PEERS = {
    'names': {},
    'ciks': {},
}

# build.py 자동등록용 메타(웹사이트·CEO명) — 로고·CEO 사진 검색에 쓰임.
SITE = ''

LEADERSHIP = {
    'ceo': {'name': 'Elon Musk', 'role': 'CEO', 'since': 2008,
            'bio': '2008년 CEO 취임. 스페이스X, xAI, 뉴럴링크 등 다수 기업 경영'},
    # 위임장(DEF 14A) 'Executive Officers' 대목에서 자동 추출 — 못 찾으면 빈 배열이고
    # 그러면 4p의 '주요 경영진' 표가 통째로 생략된다(가짜 명단 안 만듦).
    'people': [
        ('Vaibhav Taneja', 'CFO', ''),
        ('Xiaotong Zhu', 'SVP', '')
    ],
    'note': 'CEO인 Elon Musk가 SpaceX, xAI 등 다수 기업의 경영을 겸임하여 Tesla 업무에 전업으로 집중하지 않는 경영 분산 위험 존재함.',
    'rsu_note': '시가총액 마일스톤과 운영 마일스톤을 동시 달성해야 베스팅되는 12개 트랜치의 2025 CEO Performance Award 부여됨(미인식 주식보상비용 최대 $120.37B).',
}

SHARES = {
    'note': '2024년 워런트 결제 내역 존재하며, 12개 트랜치로 구성된 대규모 2025 CEO 성과주식보상 부여에 따른 잠재적 주식 희석 요인 존재함.',
    'dilution': [],
    'src': SRC['PR'],
}

SEGMENTS = {
    'by_line': [('Automotive', 24259.8, 86.5), ('Energy generation and storage', 3786.2, 13.5)],
    'detail': [
        ('Automotive',
         '완성차 설계·제조·판매·리스, 탄소 규제 크레딧 판매, 슈퍼차저·부품·정비 등 서비스 포괄함', 24259.8, 0),
        ('Energy generation and storage',
         'Megapack 및 Powerwall 등 에너지 저장장치와 태양광 발전 시스템의 제조·판매·리스 및 관련 서비스 제공함', 3786.2, 0)
    ],
    'by_geo': [('미국(FY25)', 47630.0, 50), ('중국(FY25)', 20960.0, 22), ('기타(FY25)', 26240.0, 28)],
    'competitors': ['Panasonic', 'Contemporary Amperex Technology Co. Limited (CATL)'],
    'note': '부문 비중은 최근 분기 공시 기준, 절대금액은 전사 매출×비중으로 환산한 값 — 부문별 전년동기 비교는 공시에 없어 미표시',
    'src': SRC['DECK'],
}

RESULTS = {
    'period': 'Q3 2026',
    'kpis': [
        ('매출', '$28.05B', '-0% YoY', 'dn'),
        ('영업이익', '$718.0M', '-56% YoY', 'dn'),
        ('순이익', '$787.0M', '-43% YoY', 'dn'),
        ('영업현금흐름', '$3.94B', '+83% YoY', 'up'),
        ('현금', '$17.85B', '-2% YoY', 'dn')
    ],
    'facts': [
        ('총매출액', '전년 동기 대비 보합세 유지', '$28.0B'),
        ('순이익', '보통주 귀속 분기 순이익', '$787.0M'),
        ('자동차마진', '규제 배출권 포함 매출총이익률', '18.5%'),
        ('연구개발비', 'SI 및 차세대 플랫폼 개발 투자', '$2.8B'),
        ('설비투자', '2026년 연간 CapEx 가이던스', '>$20.0B'),
        ('신용공여', '선순위 무담보 여신 약정 총액', '$30.0B'),
        ('배출권환입', '규제 프로그램 제한에 따른 매출 반환', '$475.0M'),
        ('에너지배치', '2026년 누적 에너지 스토리지 공급', '36.0GWh')
    ],
    'quotes': [
        ('경영진', '당사는 컴퓨팅 인프라 및 데이터 센터 투자, 제조 및 R&D 생산라인 증설, 자체 운용 SI 자산 플릿 성장에 힘입어 2026년 자본 지출이 $20.0B를 초과할 것으로 예상하고 있습니다.', 'We currently expect our capital expenditures to be in excess of $20 billion in 2026, driven by our SI initiatives, including investments in compute infrastructure and data centers, the expansion and ramp of our manufacturing and R&D production lines and facilities, and growth in our fleet of company-operated SI-enabled assets and our retail, service and charging footprint.'),
        ('경영진', '생산 성장의 다음 단계는 자율주행의 진보와 차세대 차량 플랫폼 기반의 신제품 출시, 그리고 고용량·저비용 배터리 셀의 자체 대량 양산 능력에 의해 촉발될 것입니다.', 'The next phase of production growth will be initiated by advances in autonomy and the introduction of new products, including those built on our next generation vehicle platform, as well as our ability to efficiently manufacture and rapidly scale our own cells that we are developing to have high-volume output, lower capital and production costs and longer range.')
    ],
    'src': SRC['PR'],
}

# C·A는 canslim.py가 render 시점에 XBRL로 직접 계산 — N만 여기서 채운다.
# 각 항목의 산출 근거는 CANSLIM_N_DETAIL에 문장으로 남아 카드에 그대로 표시된다
# (점수만 있고 근거가 없으면 지어낸 것과 구분이 안 되므로).
CANSLIM_N = {'top_tier': 0, 'growth_years': 0, 'competitors': 0, 'governance': 0, 'market_cagr': None}
CANSLIM_N_DETAIL = {'글로벌 탑티어': '동급 경쟁사(시총 0.05~20배) 매칭 0곳 — 순위 비교 불가로 0점', '20%+ 성장 가능 연수': '컨센서스·실적 어디서도 20%+ 성장 근거 없음 → 0점', '경쟁기업 수': '10-K Competition 절에 언급된 경쟁사 0곳 → 0점', '지배구조 개편': '최근 중대한 지배구조 개편 근거 없음 → 0점', 'New Market CAGR': '뉴스 검색에서 시장 CAGR 명시된 헤드라인 못 찾음 → 0점'}
CANSLIM_NOTE = 'N은 계산 가능한 항목만 자동 채점 — 각 항목의 근거는 위 표에 그대로 표기함. 근거를 못 찾아 0점 처리한 항목: 글로벌 탑티어, 성장 가능 연수, 신시장 CAGR.'

INCOME_NOTE = '매출은 2021년 $53.8B에서 2024년 $97.7B까지 지속 성장했으나 2025년 $94.8B로 역성장 전환됨. 순이익은 2023년 $15.0B로 고점을 기록한 이후 2024년 $7.2B, 2025년 $3.9B로 급감하며 수익성 악화 추세 뚜렷함.'
BALANCE_NOTE = '현금성 자산은 2021년 $17.6B에서 2025년 $16.5B로 5개년 동안 $16.1B~$17.6B 범위 내에서 안정적으로 유지됨. 순이익 급감 국면에서도 안정적인 유동성 버퍼를 확보하여 견조한 재무 완충력 유지 중.'
CASHFLOW = {
    'note': '영업현금흐름은 2021년 $11.5B에서 2022년 $14.7B로 증가한 뒤 2025년 $14.7B까지 높은 수준을 지속 방어함. 2025년 순이익($3.9B) 급감에도 불구하고 $14.7B의 탄탄한 영업현금흐름을 창출하며 실질적인 현금 창출력 유지됨.',
    'src': 'SEC XBRL companyfacts',
}

TAM = {
    'label': 'electric vehicles 시장',
    'estimates': [   # 구글뉴스 검색(시장조사기관 보도자료 헤드라인)에서 실제 추출 — 지어낸 값 아님
        ('Precedence Research', 393.33, 2036)
    ],
    'note': '로보택시·Optimus·FSD 셋 다 2030년 기준 EV 시장($1.3T)보다 훨씬 작지만(각각 $4~46B), CAGR은 13~92%로 EV 시장(25%)보다 대체로 높음 — "지금은 작지만 빨리 크는 시장"이라는 공통점. 다만 셋 다 아직 TSLA의 실제 매출로 거의 안 잡힘(FSD 구독료 정도만 서비스·기타 매출에 일부 포함) — 시장 존재와 TSLA의 실제 점유·매출 증명은 별개 문제.' or '기관마다 시장 정의·방법론이 달라 추정치 편차가 큼 — 참고용',

}

CHECKPOINTS = [
    ('2026년 12월', 'SpaceX 보통주 IPO 락업 해제', '장부가 $2.87B 상당의 SpaceX 지분 유동화 가능 여부 확인 및 추가 평가손익 발생으로 비영업손익 변동성 확대', 'mid'),
    ('2026년 Q4', '연간 자본 지출 $20.0B 집행 및 잉여현금흐름 방어', '자체 영업현금흐름을 통한 대규모 인프라 투자 감당 가능성 입증 실패 시 추가 외부 차입 의존도 심화', 'high'),
    ('2027년 9월', '텀론 $20.0B 미인출 한도 1차 감축 시점 도래', '12개월 내 최대 $10.0B 규모 인출 실행 여부를 통해 AI 및 로보택시 인프라 실제 투자 속도와 재무 계획 확인', 'mid'),
    ('2028년 1월', '머스크 CEO 재직 조건 충족 및 성과 보상 베스팅', '지배구조 안정성 확보 및 주식 보상 관련 잔여 주주 희석 우려 해소', 'high'),
    ('2027년 1월', '분기 실적발표 (예정일 추정치)', 'EPS 컨센서스 $0.50 (범위 $0.36~$0.88) 대비 실제치 확인', 'high'),
    ('FY2026', '연간 컨센서스 달성 여부', '매출 $107.2B · EPS $1.73 (애널리스트 34명)', 'high')
]
CHECKPOINT_NOTE = '2026년 연간 $20.0B 초과 CapEx 집행을 통한 SI·로보택시 인프라 확보와 오토파일럿 항소심을 둘러싼 법적 불확실성 해소가 투자논리의 핵심 축을 형성함.'

# 산업 지도(deck_guru.industry_page) — 밸류체인 위치·업황 국면. 업종 내 순위는 렌더 시 결정론 계산.
VALUE_CHAIN = {'industry': '전기차 및 에너지저장', 'chain': ['원자재 정제', '배터리·부품 제조', '완성차 제조·조립', '직영 유통·충전', '자율주행·AI서비스'], 'position': 2, 'spans': [0, 1, 2, 3, 4], 'position_note': '자체 리튬 정제공장부터 배터리셀, 완성차 조립, 직영 판매망, 슈퍼차저 및 FSD 소프트웨어까지 전 밸류체인을 수직계열화함.', 'cycle': '전기차 보조금 축소(OBBBA) 및 관세 인상에 따른 공급망 비용 증가와 완성차 판가 하락으로 마진 압박 국면임.', 'drivers': ['각국 정부의 친환경차 보조금 및 세제 혜택', '배터리 핵심 광물 가격 및 관세 정책', 'AI 자율주행 및 에너지 저장장치 채택률']}

# 피터 린치 2분 점검(deck_guru.lynch_page) — 이야기·맞으려면·깨지는 신호. 유형·PEG 는 렌더 시 결정론 계산.
LYNCH = {'story': '테슬라는 전기차 제조와 36.0GWh 규모의 에너지 저장장치 판매를 기반으로 분기 $28.0B의 매출을 창출하고 있습니다. 기존 차량 인도량 성장세가 둔화되고 탄소배출권 수익이 73% 급감하자, 회사는 연간 $20.0B 이상의 설비투자를 집행하며 수퍼인텔리전스(SI) 및 로보택시 중심의 비즈니스 모델로 체질을 전환하고 있습니다. 최근 사이버캡 출시와 $30.0B 신규 여신 한도 확보를 통해 차량 하드웨어 제조사를 넘어 자율주행 서비스 및 지능형 로봇 생태계로 진화하는 국면입니다.', 'must_happen': ['2026년 Q4 누적 자본 지출 $20.0B 초과 집행과 동시에 연간 영업현금흐름 $18.0B 이상 유지', '2026년 12월 락업 해제 후 보유 중인 $2.87B 규모 SpaceX 지분 가치 보전 및 전략적 협력 구체화', '2027년까지 텍사스 코어텍스 클러스터 확장과 사이버캡 상용 플릿 배치를 통한 유의미한 서비스 매출 발생'], 'breaks_if': ['분기 영업현금흐름이 급감하며 $30.0B 신용공여 한도에서 대규모 차입 실행 및 이자비용 급증', 'Benavides 소송 항소심 패소로 오토파일럿 결함에 대한 $329.0M 손해배상 최종 확정 및 FSD 규제 강화', '관세 환입 일회성 효과($786.0M) 소멸 후 에너지 및 자동차 부문 통합 매출총이익률 17.0% 미만으로 하락']}

# 종합평가 — 이미 이 파일에 있는 숫자만 종합(LLM 호출 G, 새 주장 없음). \n으로 줄바꿈.
SUMMARY = 'FY2025 매출 $94.8B(전년 대비 -2.9%), 영업이익 $4.4B(OPM 4.6%), 순이익 $3.9B.\n영업이익은 FY2020에 흑자로 전환됨.\n영업활동 현금흐름 $14.7B · 보유 현금 $16.5B.'
