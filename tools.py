"""도구 정의 — 이름·설명·입력 형식. 릴리즈 때 고정되므로 바꾸면 새 릴리즈를 만든다."""

DATE = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"}
LANGUAGE = {"type": "string", "enum": ["ko", "en", "ja", "zh"], "default": "ko", "description": "안내와 예약 화면 언어"}
READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True}


def _tool(name, title, description, properties, required):
    schema = {"type": "object", "properties": properties, "required": required, "additionalProperties": False}
    return {"name": name, "title": title, "description": description, "inputSchema": schema,
            "annotations": dict(READ_ONLY, title=title)}


TOOLS = [
    _tool(
        "search_accommodations", "한국 숙소 찾기",
        "한국에서 묵을 숙소를 지역이나 분위기로 찾을 때 쓴다. 날짜를 함께 주면 그 날짜에 비어 있는 숙소만 나온다. "
        "숙소 이름, 지역, 1박 요금과 총액(원), 평점, 상세 주소를 돌려준다. 예약은 하지 않는다.",
        {
            "keyword": {"type": "string", "maxLength": 40, "description": "지역·역·분위기. 예: 홍대, 부산, 한옥, Hongdae"},
            "checkin": dict(DATE, description="체크인 날짜 YYYY-MM-DD. checkout과 함께 준다"),
            "checkout": dict(DATE, description="체크아웃 날짜 YYYY-MM-DD"),
            "num_guests": {"type": "integer", "minimum": 1, "maximum": 20, "default": 1, "description": "인원"},
            "price_range": {"type": "string", "pattern": r"^\d{1,8};\d{1,8}$", "description": "1박 요금 범위(원). 예: 50000;150000"},
            "sort": {"type": "string", "enum": ["recommend", "price_asc", "price_desc"], "default": "recommend",
                     "description": "정렬: 추천, 낮은 요금, 높은 요금"},
            "page": {"type": "integer", "minimum": 1, "maximum": 50, "default": 1, "description": "쪽 번호"},
        },
        ["keyword"],
    ),
    _tool(
        "get_smart_suggestions", "지역 이름 추천",
        "손님이 말한 지역 이름이 짧거나 분명하지 않을 때, 위홈에서 찾을 수 있는 지역·숙소 이름을 알려 준다.",
        {"q": {"type": "string", "maxLength": 40, "description": "지역 이름의 앞부분. 예: 홍, Hon"}},
        ["q"],
    ),
    _tool(
        "get_stay_quote", "숙소 총액 보기",
        "손님이 고른 숙소의 날짜별 총액과 무료 취소 기한을 알려 준다. 숙소 번호는 search_accommodations 결과에서 가져온다. "
        "예약은 하지 않고, 예약하려는 손님에게는 상세 주소를 안내한다.",
        {
            "listing_id": {"type": "string", "pattern": r"^\d{5,10}$", "description": "숙소 번호"},
            "checkin": dict(DATE, description="체크인 날짜 YYYY-MM-DD"),
            "checkout": dict(DATE, description="체크아웃 날짜 YYYY-MM-DD"),
            "adults": {"type": "integer", "minimum": 1, "maximum": 20, "default": 1, "description": "어른(13세 이상)"},
            "children": {"type": "integer", "minimum": 0, "maximum": 20, "default": 0, "description": "어린이(2~12세)"},
            "infants": {"type": "integer", "minimum": 0, "maximum": 10, "default": 0, "description": "아기(2세 미만)"},
            "pets": {"type": "integer", "minimum": 0, "maximum": 5, "default": 0, "description": "반려동물 수"},
            "language": LANGUAGE,
        },
        ["listing_id", "checkin", "checkout"],
    ),
    _tool(
        "quote_van", "공항 밴 요금 보기",
        "인천공항과 서울 숙소 사이를 오가는 위홈 밴의 고정 요금을 동네 이름으로 알려 준다. 부가세가 들어 있고 양방향 요금이 같다. "
        "밤에는 11,000원이 더해진다. 예약과 결제는 하지 않는다. 상세 주소·이름·전화번호는 받지 않는다.",
        {
            "area": {"type": "string", "maxLength": 40, "description": "동네나 구 이름. 예: 홍대, 강남, Myeongdong"},
            "direction": {"type": "string", "enum": ["pickup", "dropoff"], "default": "pickup",
                          "description": "pickup은 공항에서 숙소로, dropoff는 숙소에서 공항으로"},
            "date": dict(DATE, description="타는 날짜 YYYY-MM-DD"),
            "time": {"type": "string", "pattern": r"^\d{2}:\d{2}$", "description": "타는 시각 HH:MM(한국 시간)"},
            "pax": {"type": "integer", "minimum": 1, "maximum": 6, "default": 1, "description": "타는 사람 수"},
            "bags": {"type": "integer", "minimum": 0, "maximum": 8, "default": 0, "description": "짐 개수"},
            "language": LANGUAGE,
        },
        ["area"],
    ),
]
BY_NAME = {t["name"]: t for t in TOOLS}
