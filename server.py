"""위홈 숙소 찾기 MCP 서버(Streamable HTTP, 상태 없음). 표준 라이브러리만 쓴다."""
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import wehome
from tools import BY_NAME, TOOLS

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
INFO = {"name": "wehome-stay-mcp", "title": "위홈 숙소 찾기", "version": "1.0.1"}
GUIDE = ("한국 숙소와 인천공항 밴 요금을 조회한다. 예약·결제·개인정보 수집은 하지 않는다. "
         "예약하려는 손님에게는 결과에 있는 위홈 주소를 안내한다.")
MAX_BODY = 64_000
ORIGIN_HOSTS = tuple(os.environ.get("ALLOWED_ORIGIN_HOSTS", "be-myagent.ai").split(","))
log = logging.getLogger("wehome-stay-mcp")


def origin_ok(origin):
    """브라우저가 붙이는 Origin은 허용한 사이트만 받는다. 서버끼리 부르는 요청에는 Origin이 없다(MCP 규격 필수 항목)"""
    if origin is None:
        return True
    try:
        parts = urlsplit(origin)
        host = parts.hostname or ""
    except ValueError:
        return False
    return parts.scheme == "https" and any(host == h or host.endswith("." + h) for h in ORIGIN_HOSTS)


def run_tool(params):
    name = params.get("name")
    if name not in BY_NAME:
        raise LookupError("없는 도구입니다.")
    try:
        return wehome.call(name, params.get("arguments") or {})
    except wehome.BadInput as e:
        message = str(e)
    except wehome.UpstreamError as e:
        log.warning("위홈 조회 실패 tool=%s reason=%s", name, e)
        message = "지금은 위홈에서 답을 받지 못했습니다. 잠시 뒤 다시 시도해 주세요."
    return {"content": [{"type": "text", "text": message}], "isError": True}


def answer(msg):
    """요청 하나의 답. 알림이면 None"""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "잘못된 요청입니다."}}
    if "id" not in msg:
        return None
    method, params = msg["method"], msg.get("params") if isinstance(msg.get("params"), dict) else {}
    reply = {"jsonrpc": "2.0", "id": msg["id"]}
    if method == "initialize":
        asked = params.get("protocolVersion")
        reply["result"] = {"protocolVersion": asked if asked in VERSIONS else VERSIONS[0],
                           "capabilities": {"tools": {"listChanged": False}}, "serverInfo": INFO, "instructions": GUIDE}
    elif method == "ping":
        reply["result"] = {}
    elif method == "tools/list":
        reply["result"] = {"tools": TOOLS}
    elif method == "tools/call":
        try:
            reply["result"] = run_tool(params)
        except LookupError as e:
            reply["error"] = {"code": -32602, "message": str(e)}
    else:
        reply["error"] = {"code": -32601, "message": "지원하지 않는 요청입니다."}
    return reply


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def _send(self, status, payload=None):
        body = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        if body:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        if status == 405:
            self.send_header("Allow", "POST")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send(*((200, {"status": "ok"}) if self.path in ("/", "/health") else (405, None)))

    def do_DELETE(self):
        self._send(405)

    def do_POST(self):
        if not origin_ok(self.headers.get("Origin")):
            log.warning("허용하지 않은 출처")
            self.close_connection = True
            return self._send(403)
        size = self.headers.get("Content-Length", "")
        if self.path.split("?")[0].rstrip("/") not in ("", "/mcp") or not size.isdigit() or int(size) > MAX_BODY:
            self.close_connection = True
            return self._send(413 if size.isdigit() and int(size) > MAX_BODY else 404)
        try:
            msg = json.loads(self.rfile.read(int(size)))
        except ValueError:
            return self._send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON 형식이 아닙니다."}})
        asked = self.headers.get("MCP-Protocol-Version")
        if asked and asked not in VERSIONS and not (isinstance(msg, dict) and msg.get("method") == "initialize"):
            return self._send(400, {"jsonrpc": "2.0", "id": None, "error": {
                "code": -32000, "message": "지원하는 규격: " + ", ".join(VERSIONS)}})
        reply = answer(msg)
        return self._send(202) if reply is None else self._send(200, reply)

    def log_message(self, fmt, *args):
        """요청 본문(검색어)은 남기지 않고 경로와 결과 번호만 남긴다"""
        log.info("%s %s", self.command, args[1] if len(args) > 1 else "")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    port = int(os.environ.get("MCP_PORT", "8000"))
    log.info("시작 port=%s", port)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
