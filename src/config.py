"""종목·투자자 분류 등 고정 설정."""
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")

STOCKS = [
    {"code": "010060", "name": "OCI홀딩스", "isin": "KR7010060002"},
    {"code": "456040", "name": "OCI", "isin": "KR7456040005"},
]

# KRX [12009] 투자자별 거래실적(개별종목) 상세 컬럼 (stock_price_auto에서 KRX 화면과 대조 확인, 2026.10.21)
#  TRDVAL1 금융투자, 2 보험, 3 투자신탁, 4 사모펀드, 5 은행, 6 기타금융, 7 연기금등,
#  8 기타법인, 9 개인, 10 외국인, 11 기타외국인(제외)
# (표시 이름, 합산할 컬럼, 기관 세부 여부) — 순서는 기존 메일 수급표와 동일
INST = ["TRDVAL1", "TRDVAL2", "TRDVAL3", "TRDVAL4", "TRDVAL5", "TRDVAL6", "TRDVAL7"]
INVESTORS = [
    ("개인",     ["TRDVAL9"],  False),
    ("외국인",   ["TRDVAL10"], False),
    ("기관계",   INST,         False),
    ("금융투자", ["TRDVAL1"],  True),
    ("투자신탁", ["TRDVAL3"],  True),
    ("보험",     ["TRDVAL2"],  True),
    ("은행",     ["TRDVAL5"],  True),
    ("기타금융", ["TRDVAL6"],  True),
    ("연기금등", ["TRDVAL7"],  True),
    ("사모펀드", ["TRDVAL4"],  True),
    ("기타법인", ["TRDVAL8"],  False),
]

MAIN_GROUPS = ["개인", "외국인", "기관계"]
SUB_INST = ["금융투자", "투자신탁", "보험", "은행", "기타금융", "연기금등", "사모펀드"]

# 흐름 차트·누적 기간(거래일)
WINDOW = 20

# 이미지 사이즈 (카카오 피드 카드가 잘리지 않는 3:4 비율)
IMG_W, IMG_H = 1080, 1440
