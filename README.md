# 위홈 숙소 찾기 MCP 서버

한국 숙소와 인천공항 밴 요금을 조회하는 MCP 서버입니다(Streamable HTTP, 포트 8000, 경로 `/mcp`).

| 도구 | 하는 일 | 위홈으로 보내는 값 |
|---|---|---|
| `search_accommodations` | 숙소 찾기 | 지역, 날짜, 인원, 요금 범위 |
| `get_smart_suggestions` | 지역 이름 추천 | 지역 이름 앞부분 |
| `get_stay_quote` | 숙소 총액과 무료 취소 기한 | 숙소 번호, 날짜, 인원 |
| `quote_van` | 공항 밴 요금 | 동네 이름, 날짜, 인원, 짐 수 |

## 데이터 처리

- 보내는 곳은 `https://www.wehome.me/mcp` 한 곳입니다. 용도는 빈 숙소와 요금 조회입니다.
- 이름·연락처·결제 정보는 받는 칸이 없습니다. 검색어에 이메일이나 전화번호가 들어 있으면 보내지 않고 돌려보냅니다.
- 예약과 결제는 하지 않습니다. 손님이 위홈 화면에서 직접 합니다.
- 검색어와 결과를 저장하거나 기록에 남기지 않습니다.

## 실행

```bash
docker build -t wehome-stay-mcp . && docker run -p 8000:8000 wehome-stay-mcp
```
