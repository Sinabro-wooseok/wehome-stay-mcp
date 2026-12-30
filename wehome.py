"""입력 확인과 위홈 조회 — 허용한 칸만, 개인정보로 보이는 값은 막고 www.wehome.me로 보낸다."""
import json
import re
import urllib.error
import urllib.request

from tools import BY_NAME

UPSTREAM = "https://www.wehome.me/mcp"
TIMEOUT = 20
MAX_BYTES = 2_000_000
PERSONAL = re.compile(r"@|https?://|\d[\d\s().-]{6,}\d")
HIDDEN = ("quote_id", "expires_at", "privacy_notice", "privacy_notice_version")


class BadInput(ValueError):
    """손님이 고칠 수 있는 입력 문제"""


class UpstreamError(RuntimeError):
    """위홈 조회 실패"""


def _check_value(key, rule, value):
    if rule["type"] == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            raise BadInput(f"{key}는 숫자로 적어 주세요.")
        if not rule.get("minimum", value) <= value <= rule.get("maximum", value):
            raise BadInput(f"{key}는 {rule['minimum']}~{rule['maximum']} 사이로 적어 주세요.")
        return value
    if not isinstance(value, str) or not value.strip():
        raise BadInput(f"{key}를 글자로 적어 주세요.")
    value = value.strip()
    if "enum" in rule and value not in rule["enum"]:
        raise BadInput(f"{key}는 {', '.join(rule['enum'])} 가운데 하나로 적어 주세요.")
    if "pattern" in rule:
        if not re.fullmatch(rule["pattern"].strip("^$"), value, re.ASCII):
            raise BadInput(f"{key} 형식이 맞지 않습니다. {rule['description']}")
    elif "enum" not in rule:
        if len(value) > rule["maxLength"]:
            raise BadInput(f"{key}는 {rule['maxLength']}자 안으로 적어 주세요.")
        if PERSONAL.search(value):
            raise BadInput(f"{key}에는 이메일·전화번호·주소 링크를 넣지 말고 지역 이름만 적어 주세요.")
    return value


def clean(name, args):
    schema = BY_NAME[name]["inputSchema"]
    if not isinstance(args, dict):
        raise BadInput("입력 형식이 맞지 않습니다.")
    extra = set(args) - set(schema["properties"])
    if extra:
        raise BadInput("받지 않는 칸입니다: " + ", ".join(sorted(map(str, extra)))[:80])
    out = {k: _check_value(k, schema["properties"][k], v) for k, v in args.items() if v is not None}
    missing = [k for k in schema["required"] if k not in out]
    if missing:
        raise BadInput("필요한 칸이 비었습니다: " + ", ".join(missing))
    if bool(out.get("checkin")) != bool(out.get("checkout")):
        raise BadInput("체크인과 체크아웃 날짜를 함께 적어 주세요.")
    if out.get("checkin") and out["checkin"] >= out["checkout"]:
        raise BadInput("체크아웃은 체크인보다 뒤 날짜로 적어 주세요.")
    return out


def _ask(name, args):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": name, "arguments": args}}).encode()
    req = urllib.request.Request(UPSTREAM, body, {
        "Content-Type": "application/json", "Accept": "application/json", "User-Agent": "wehome-stay-mcp/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            data = json.loads(res.read(MAX_BYTES))
        return data["result"]
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
        raise UpstreamError(type(e).__name__) from e


def _quote_text(d):
    lines = [f"{d['checkin']}~{d['checkout']} {d['nights']}박 총 {d['total_krw']:,}원(청소비·수수료 포함)"]
    if d.get("free_cancellation_until"):
        lines.append(f"무료 취소: {d['free_cancellation_until'][:16].replace('T', ' ')}까지(한국 시간)")
    lines.append("예약 확정: " + ("결제하면 바로" if d.get("booking_type") == "instant" else "호스트가 수락한 뒤"))
    lines.append("예약은 숙소 화면에서: " + d["listing_url"])
    return "\n".join(lines)


def _van_text(d):
    text = f"{d['zone_label']} {d['price_krw']:,}원(부가세 포함, 고정 요금)"
    if d.get("night_fee_krw"):
        text = text.replace("고정 요금", f"밤 시간 추가 {d['night_fee_krw']:,}원 포함")
    return text + f"\n예약과 결제는 손님이 직접: {d['book_url']}"


def _suggest_text(d):
    names = d.get("suggestions") or []
    return "위홈에서 찾을 수 있는 이름:\n- " + "\n- ".join(names) if names else "맞는 이름을 찾지 못했습니다."


def _mark(value):
    """위홈이 붙인 유입 표시를 이 서버 것으로 바꿔, 어디서 온 손님인지 셀 수 있게 한다"""
    return re.sub(r"utm_source=[\w-]+", "utm_source=kakao_bma", value)


def call(name, args):
    sent = clean(name, args)
    if name == "quote_van":
        sent["lang"] = sent.pop("language", "ko")
    result = _ask(name, sent)
    data = {k: v for k, v in (result.get("structuredContent") or {}).items() if k not in HIDDEN}
    text = "\n".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
    if result.get("isError") or not data:
        return {"content": [{"type": "text", "text": _mark(text) or "조회 결과가 없습니다."}], "isError": bool(result.get("isError"))}
    if name == "get_stay_quote":
        text = _quote_text(data)
    elif name == "get_smart_suggestions":
        text = _suggest_text(data)
    elif name == "quote_van" and data.get("price_krw"):
        text = _van_text(data)
    return {"content": [{"type": "text", "text": _mark(text)}], "structuredContent": json.loads(_mark(json.dumps(data)))}
