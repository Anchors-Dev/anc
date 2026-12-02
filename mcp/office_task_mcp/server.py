"""사내 Task(프로젝트·이슈) MCP 서버 (stdio). 삭제·첨부·사이클·모듈·페이지는 노출하지 않는다."""
from __future__ import annotations

import html
import re
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer

from office_task_mcp.client import Config, OfficeApiError, OfficeClient

mcp = MCPServer("office-task")
_client: OfficeClient | None = None

Priority = Literal["urgent", "high", "medium", "low", "none"]


def _c() -> OfficeClient:
    global _client
    if _client is None:
        _client = OfficeClient(Config.from_env())
    return _client


def _html(text: str) -> str:
    """평문 → 서버가 받는 HTML. 태그는 이스케이프하고, 빈 줄은 단락, 줄바꿈은 <br> 로 바꾼다."""
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    return "".join(f"<p>{html.escape(p.strip(), quote=False).replace(chr(10), '<br>')}</p>" for p in paras)


def _body(**fields: Any) -> dict:
    return {k: v for k, v in fields.items() if v is not None}


def _p(project_id: int) -> str:
    return f"/task/projects/{project_id}"


@mcp.tool()
def list_projects() -> dict:
    """내가 볼 수 있는 프로젝트 목록. 각 프로젝트의 id 와 identifier(이슈 키 접두사)를 돌려준다."""
    return _c().get("/task/projects")


@mcp.tool()
def get_project_meta(project_id: int) -> dict:
    """프로젝트의 상태(states)·라벨(labels)·멤버(members). 이슈를 필터하거나 만들 때 이름을 ID 로 바꾸려면 먼저 호출한다."""
    c, p = _c(), _p(project_id)
    return {"project": c.get(p), "states": c.get(f"{p}/states")["items"], "labels": c.get(f"{p}/labels")["items"],
            "members": c.get(f"{p}/members")["items"]}


@mcp.tool()
def list_issues(project_id: int, state_ids: list[int] | None = None, priorities: list[Priority] | None = None,
                assignee_ids: list[int] | None = None, label_ids: list[int] | None = None, parent_id: int | None = None,
                cycle_id: int | None = None, module_id: int | None = None, order_by: str | None = None) -> dict:
    """프로젝트의 이슈 목록. 필터는 모두 선택이며 ID 는 get_project_meta 로 찾는다."""
    params = [("state_id", v) for v in state_ids or []] + [("priority", v) for v in priorities or []]
    params += [("assignee_id", v) for v in assignee_ids or []] + [("label_id", v) for v in label_ids or []]
    params += [(k, v) for k, v in (("parent_id", parent_id), ("cycle_id", cycle_id), ("module_id", module_id), ("order_by", order_by)) if v is not None]
    return _c().get(f"{_p(project_id)}/issues", params)


@mcp.tool()
def get_issue(project_id: int, issue: str) -> dict:
    """이슈 상세. issue 는 정수 ID 또는 이슈 키(예: ABC-12)."""
    return _c().get(f"{_p(project_id)}/issues/{issue}")


@mcp.tool()
def create_issue(project_id: int, name: str, description: str = "", state_id: int | None = None, priority: Priority | None = None,
                 assignee_ids: list[int] | None = None, label_ids: list[int] | None = None, start_date: str | None = None,
                 target_date: str | None = None, parent_id: int | None = None) -> dict:
    """이슈를 만든다. description 은 평문(빈 줄 = 단락, 줄바꿈 유지, HTML 태그는 글자로 취급). 날짜는 YYYY-MM-DD."""
    body = _body(name=name, description=_html(description) or None, state_id=state_id, priority=priority, assignee_ids=assignee_ids,
                 label_ids=label_ids, start_date=start_date, target_date=target_date, parent_id=parent_id)
    return _c().post(f"{_p(project_id)}/issues", body)


@mcp.tool()
def update_issue(project_id: int, issue: str, name: str | None = None, description: str | None = None, state_id: int | None = None,
                 priority: Priority | None = None, assignee_ids: list[int] | None = None, label_ids: list[int] | None = None,
                 start_date: str | None = None, target_date: str | None = None, parent_id: int | None = None) -> dict:
    """이슈를 고친다. 넘긴 필드만 바뀐다(상태 변경은 state_id). 값을 비워 되돌리는 것은 지원하지 않는다."""
    body = _body(name=name, description=_html(description) if description is not None else None, state_id=state_id, priority=priority,
                 assignee_ids=assignee_ids, label_ids=label_ids, start_date=start_date, target_date=target_date, parent_id=parent_id)
    if not body:
        raise OfficeApiError("바꿀 필드를 하나 이상 넘겨 주세요.")
    return _c().patch(f"{_p(project_id)}/issues/{issue}", body)


@mcp.tool()
def list_comments(project_id: int, issue: str) -> dict:
    """이슈의 댓글 목록(작성 순)."""
    return _c().get(f"{_p(project_id)}/issues/{issue}/comments")


@mcp.tool()
def add_comment(project_id: int, issue: str, body: str) -> dict:
    """이슈에 댓글을 단다. body 는 평문(빈 줄 = 단락, 줄바꿈 유지)."""
    return _c().post(f"{_p(project_id)}/issues/{issue}/comments", {"body": _html(body)})


@mcp.tool()
def list_activities(project_id: int, issue: str) -> dict:
    """이슈의 활동 기록(시간 순): 누가 무엇을 언제 바꿨는지."""
    return _c().get(f"{_p(project_id)}/issues/{issue}/activities")


def main() -> None:
    global _client
    _client = OfficeClient(Config.from_env())  # 설정이 틀리면 시작 단계에서 이유를 밝히고 종료한다
    mcp.run()


if __name__ == "__main__":
    main()
