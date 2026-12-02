---
name: office-api
description: 인트라넷(근무관리·영업·프로젝트·Task) REST API(/api/v1)를 내 API 토큰(Bearer, ofc_…)으로 직접 호출하는 방법과 규칙. Task 프로젝트·이슈는 office-task MCP 도구가 있으면 그것을 먼저 쓰고, 그 밖의 영역이나 MCP에 없는 동작일 때 이 skill로 curl 호출한다. 'API 토큰으로 호출', '인트라넷 API', '사내 API 호출', 'office api', '/api/v1', '토큰으로 조회' 같은 요청에 쓴다.
---

# office-api — API 토큰으로 인트라넷 API 호출

사용자가 `내 메뉴 > API 토큰`(`/my-menu/api-token`)에서 발급한 토큰으로 `/api/v1`을 호출한다. 토큰은 **발급자의 권한 그대로** 동작한다(범위 제한 없음).

## 준비

- 환경변수 `OFFICE_API_URL`(예: `http://localhost:5173`, 끝에 `/`·`/api/v1` 없이)과 `OFFICE_API_TOKEN`(`ofc_`로 시작)이 필요하다. 없으면 사용자에게 설정을 안내하고 멈춘다. 토큰을 대신 만들거나 추측하지 않는다.
- 토큰 값을 출력·로그·파일·커밋에 쓰지 않는다. 명령에는 `$OFFICE_API_TOKEN`으로만 쓴다.

## 호출 방법

```bash
# 읽기
curl -sS -H "Authorization: Bearer $OFFICE_API_TOKEN" "$OFFICE_API_URL/api/v1/me"
# 쓰기 (JSON)
curl -sS -X POST -H "Authorization: Bearer $OFFICE_API_TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"..."}' "$OFFICE_API_URL/api/v1/task/projects"
```

- 인증은 `Authorization: Bearer` 헤더 하나다. **CSRF 토큰·쿠키는 필요 없다.**
- 모든 경로는 `/api/v1` 아래다. 회사 범위는 토큰이 발급된 회사로 자동 정해진다(`company_id`를 보내지 않는다).
- 목록은 대개 `{items, total, page, size}`이고 `page`·`size` 쿼리를 받는다.
- 오류는 `{"error": {"code", "message", "fields"}}`다. `message`를 사용자에게 그대로 전하고, `fields`가 있으면 어느 입력이 문제인지 알려 준다.

| 상태 | 뜻 | 할 일 |
|---|---|---|
| 401 `UNAUTHENTICATED` | 토큰이 만료·폐기됐거나 잘못됨, 또는 계정이 퇴사·비활성 | 재시도하지 말고 `내 메뉴 > API 토큰`에서 확인하라고 안내 |
| 403 `API_TOKEN_FORBIDDEN` | 토큰으로 호출할 수 없는 경로 | 우회하지 않는다. 아래 차단 경로 참고 |
| 403 `FORBIDDEN` | 이 계정의 권한으로는 불가 | 권한을 늘리려 하지 말고 사용자에게 보고 |
| 404 / 422 | 대상 없음 / 입력 오류 | `message`·`fields`를 읽고 고쳐서 한 번만 다시 시도 |

## 토큰으로 호출할 수 없는 경로

`/api/v1/auth/*`, `/api/v1/me/password`, `/api/v1/me/api-tokens*`는 항상 403이다(토큰 발급·폐기, 비밀번호 변경은 웹 로그인 세션만). 이 경로를 다른 방법으로 우회하려 하지 않는다.

## 어떤 API가 있는지 찾기

1. API 서버를 직접 볼 수 있으면(로컬 개발 `http://localhost:8000/openapi.json`) OpenAPI가 계약이다. `curl -s http://localhost:8000/openapi.json | jq '.paths | keys[]'` 처럼 경로를 본다. 배포 환경은 `/api/*`만 프록시되어 `/openapi.json`이 안 보일 수 있다.
2. 안 보이면 저장소의 `specs/index.md`(기능 → 스펙)와 `server/app/routers/`·`server/app/modules/*/router.py`의 `@router.<method>` 줄을 읽는다. 경로를 지어내지 않는다.

## 행동 규칙

- **읽기(GET)는 바로 한다. 쓰기·삭제(POST·PATCH·PUT·DELETE)는 무엇을 바꾸는지 한 줄로 알리고 사용자 확인을 받은 뒤 한다.** 토큰이 사용자 권한 그대로라 관리자 계정이면 관리자 작업도 가능하다는 점에 유의한다.
- 삭제와 되돌릴 수 없는 호출(결재 승인·반려, 구성원 변경 등)은 사용자가 명시적으로 요청했을 때만 한다.
- 응답에 개인정보(주민번호·연락처 등)가 있어도 요청과 관련 없으면 옮겨 적지 않는다.
- 같은 호출을 실패 후 자동으로 반복하지 않는다.

## Task 프로젝트·이슈

`office-task` MCP(`mcp/`, 도구 9개)가 연결돼 있으면 **그 도구를 먼저 쓴다**(`list_projects`, `get_project_meta`, `list_issues`, `get_issue`, `create_issue`, `update_issue`, `list_comments`, `add_comment`, `list_activities`). 이슈 필터는 이름이 아니라 정수 ID라서 `get_project_meta`로 ID를 먼저 찾는다. MCP에 없는 동작(삭제·첨부·사이클·모듈·페이지)만 이 skill로 REST를 호출하며, 이때는 위 쓰기 확인 규칙을 지킨다.
