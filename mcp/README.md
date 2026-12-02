# Task 이슈 MCP (`office-task-mcp`)

AI 도구(Claude Code 등)가 인트라넷 **Task의 프로젝트·이슈**를 읽고 쓰게 하는 **로컬 stdio MCP 서버**입니다.
서버(`server/`)의 일부가 아니라, 사용자 PC에서 실행되어 **내 API 토큰**으로 `/api/v1`을 호출하는 얇은 층입니다.
AI는 토큰 주인의 권한 그대로 동작합니다(범위 제한 없음).

## 1. API 토큰 발급

인트라넷 `내 메뉴 > API 토큰`(`/my-menu/api-token`)에서 발급합니다. 원문(`ofc_…`)은 발급 직후 한 번만 보이니 바로 복사하세요.
만료는 30일·90일·1년·만료 없음 중 고르고 기본은 1년입니다. 퇴사하거나 비활성이 되면 토큰은 즉시 막힙니다.

> AI에 붙이는 토큰은 **비관리자 계정**으로 발급하길 권합니다. 토큰은 계정의 권한을 그대로 갖기 때문에, 프롬프트 인젝션을 받은 AI가 관리자 작업을 할 수 있습니다. 이 MCP는 삭제 도구를 노출하지 않지만 토큰 자체의 권한을 줄여 주지는 않습니다.

## 2. 환경변수

| 이름 | 설명 |
|---|---|
| `OFFICE_API_URL` | 인트라넷 주소. 예: `http://localhost:5173`(로컬 개발) 또는 운영 주소. 끝의 `/`와 `/api/v1`은 붙이지 않습니다 |
| `OFFICE_API_TOKEN` | 위에서 발급한 `ofc_`로 시작하는 토큰. 없거나 형식이 다르면 시작할 때 이유를 밝히고 종료합니다 |

## 3. 실행·등록

[uv](https://docs.astral.sh/uv/)가 필요합니다. 저장소를 클론하지 않고 git에서 바로 실행합니다(private 저장소라 SSH 키 또는 `gh auth` 필요).

```bash
# Claude Code에 등록
claude mcp add office-task \
  --env OFFICE_API_URL=https://<인트라넷 주소> \
  --env OFFICE_API_TOKEN=ofc_여기에_토큰 \
  -- uvx --from "git+ssh://git@github.com/Anchors-Dev/intranet-skill.git#subdirectory=mcp" office-task-mcp
```

저장소를 클론해 둔 경우에는 마지막 줄을 `uv run --directory /절대/경로/intranet-skill/mcp office-task-mcp`로 바꿉니다.
직접 실행해 보려면 `OFFICE_API_URL=… OFFICE_API_TOKEN=… uv run --directory mcp office-task-mcp` 입니다(stdio로 대기합니다).

## 4. 도구 9개와 서버 API 매핑

경로는 모두 `/api/v1` 아래입니다. 이슈 필터는 이름이 아니라 **정수 ID**라서, 이름을 ID로 바꾸려면 `get_project_meta`를 먼저 호출합니다.

| 도구 | 서버 호출 | 비고 |
|---|---|---|
| `list_projects` | `GET /task/projects` | 내가 멤버인 프로젝트 |
| `get_project_meta` | `GET /task/projects/{id}` + `/states` + `/labels` + `/members` | 4번 호출해 합쳐서 돌려줌 |
| `list_issues` | `GET /task/projects/{id}/issues` | `state_ids`·`priorities`·`assignee_ids`·`label_ids`·`parent_id`·`cycle_id`·`module_id`·`order_by` |
| `get_issue` | `GET /task/projects/{id}/issues/{issue}` | `issue`는 정수 ID 또는 이슈 키(`ABC-12`) |
| `create_issue` | `POST /task/projects/{id}/issues` | `description`은 평문 |
| `update_issue` | `PATCH /task/projects/{id}/issues/{issue}` | 넘긴 필드만 변경. 상태 변경은 `state_id` |
| `list_comments` | `GET …/issues/{issue}/comments` | |
| `add_comment` | `POST …/issues/{issue}/comments` | `body`는 평문 |
| `list_activities` | `GET …/issues/{issue}/activities` | 변경 이력 |

- 설명·댓글은 평문으로 받고 서버가 요구하는 HTML로 바꿉니다(빈 줄 = 단락, 줄바꿈 유지, HTML 태그는 글자로 취급).
- 오류는 한국어로 돌려줍니다. 401이면 토큰이 만료·폐기됐을 수 있다는 안내가 나옵니다.
- **지원하지 않음(의도적)**: 이슈 삭제, 댓글 수정·삭제, 첨부 업로드, 사이클·모듈·페이지, 필드를 비워 되돌리기.

## 5. 개발

```bash
cd mcp && uv run pytest -q
```

테스트는 `httpx.MockTransport`로 서버를 대신하므로 서버를 띄우지 않아도 됩니다. 서버 코드를 import하지 않고 HTTP만 씁니다.
