"""도구 9개: 요청·응답 변환, 오류 처리, 설정, 토큰 비노출. 서버는 httpx.MockTransport 로 대신한다."""
from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from office_task_mcp import server
from office_task_mcp.client import Config, OfficeApiError, OfficeClient

TOKEN = "ofc_SECRET_TOKEN_VALUE"
BASE = "http://office.test"
P = "/api/v1/task/projects"


class Fake:
    """요청을 기록하고, (method, path) → 응답을 돌려준다."""

    def __init__(self, routes: dict[tuple[str, str], httpx.Response | dict | list]):
        self.routes, self.calls = routes, []
        self.client = OfficeClient(Config(BASE, TOKEN), transport=httpx.MockTransport(self.handle))

    def handle(self, req: httpx.Request) -> httpx.Response:
        self.calls.append(req)
        r = self.routes.get((req.method, req.url.path))
        if r is None:
            return httpx.Response(404, json={"error": {"code": "NOT_FOUND", "message": "없음"}})
        return r if isinstance(r, httpx.Response) else httpx.Response(200, json=r)

    def body(self, i: int = -1):
        return json.loads(self.calls[i].content)


@pytest.fixture
def fake(monkeypatch):
    def make(routes):
        f = Fake(routes)
        monkeypatch.setattr(server, "_client", f.client)
        return f

    return make


def test_exactly_nine_tools_and_no_destructive_ones():
    names = {t.name for t in asyncio.run(server.mcp.list_tools())}
    assert names == {"list_projects", "get_project_meta", "list_issues", "get_issue", "create_issue", "update_issue",
                     "list_comments", "add_comment", "list_activities"}
    assert not [n for n in names if "delete" in n or "remove" in n or "upload" in n]


def test_every_request_sends_bearer_token(fake):
    f = fake({("GET", P): {"items": []}})
    server.list_projects()
    assert f.calls[0].headers["authorization"] == f"Bearer {TOKEN}"


def test_list_projects(fake):
    f = fake({("GET", P): {"items": [{"id": 1, "name": "A", "identifier": "ABC"}], "total": 1}})
    assert server.list_projects()["items"][0]["identifier"] == "ABC"
    assert f.calls[0].url.path == P


def test_get_project_meta_combines_project_states_labels_members(fake):
    f = fake({("GET", f"{P}/3"): {"id": 3, "name": "A", "my_role": "member"},
              ("GET", f"{P}/3/states"): {"items": [{"id": 9, "name": "진행 중"}]},
              ("GET", f"{P}/3/labels"): {"items": [{"id": 5, "name": "bug"}]},
              ("GET", f"{P}/3/members"): {"items": [{"user_id": 2, "user": {"name": "홍길동"}}]}})
    meta = server.get_project_meta(3)
    assert set(meta) == {"project", "states", "labels", "members"}
    assert meta["states"][0]["id"] == 9 and meta["labels"][0]["name"] == "bug" and meta["members"][0]["user_id"] == 2
    assert len(f.calls) == 4


def test_list_issues_sends_repeated_filters_and_skips_empty(fake):
    f = fake({("GET", f"{P}/3/issues"): {"items": [], "total": 0}})
    server.list_issues(3, state_ids=[1, 2], priorities=["high"], assignee_ids=[7], label_ids=[4, 5], parent_id=11, order_by="created_at")
    q = f.calls[0].url.params
    assert q.get_list("state_id") == ["1", "2"] and q.get_list("priority") == ["high"] and q.get_list("assignee_id") == ["7"]
    assert q.get_list("label_id") == ["4", "5"] and q["parent_id"] == "11" and q["order_by"] == "created_at"
    server.list_issues(3)
    assert dict(f.calls[1].url.params) == {}


def test_get_issue_accepts_id_or_key(fake):
    f = fake({("GET", f"{P}/3/issues/ABC-12"): {"id": 12, "name": "x"}})
    assert server.get_issue(3, "ABC-12")["id"] == 12
    assert f.calls[0].url.path == f"{P}/3/issues/ABC-12"


def test_create_issue_sends_only_given_fields_and_escapes_description(fake):
    f = fake({("POST", f"{P}/3/issues"): httpx.Response(201, json={"id": 1, "name": "버그"})})
    server.create_issue(3, "버그", description="첫 줄\n둘째 줄\n\n<b>단락</b>", priority="high", assignee_ids=[2])
    body = f.body()
    assert body["name"] == "버그" and body["priority"] == "high" and body["assignee_ids"] == [2]
    assert body["description"] == "<p>첫 줄<br>둘째 줄</p><p>&lt;b&gt;단락&lt;/b&gt;</p>"
    assert "state_id" not in body and "label_ids" not in body and "parent_id" not in body


def test_update_issue_patches_only_given_fields(fake):
    f = fake({("PATCH", f"{P}/3/issues/ABC-1"): {"id": 1}})
    server.update_issue(3, "ABC-1", state_id=9, priority="low")
    assert f.body() == {"state_id": 9, "priority": "low"}
    with pytest.raises(OfficeApiError):  # 바꿀 필드가 없으면 서버를 부르지 않고 거절
        server.update_issue(3, "ABC-1")
    assert len(f.calls) == 1


def test_comments_and_activities(fake):
    f = fake({("GET", f"{P}/3/issues/ABC-1/comments"): {"items": [{"id": 1}]},
              ("POST", f"{P}/3/issues/ABC-1/comments"): httpx.Response(201, json={"id": 2}),
              ("GET", f"{P}/3/issues/ABC-1/activities"): {"items": [{"id": 3}]}})
    assert server.list_comments(3, "ABC-1")["items"][0]["id"] == 1
    assert server.add_comment(3, "ABC-1", "안녕\n반가워")["id"] == 2
    assert f.body(1)["body"] == "<p>안녕<br>반가워</p>"
    assert server.list_activities(3, "ABC-1")["items"][0]["id"] == 3


@pytest.mark.parametrize("status,code,hint", [(401, "UNAUTHENTICATED", "토큰"), (403, "API_TOKEN_FORBIDDEN", "권한"),
                                              (404, "NOT_FOUND", "찾을 수 없"), (422, "VALIDATION_ERROR", "name")])
def test_errors_become_korean_messages_without_token(fake, status, code, hint):
    fake({("GET", f"{P}/3/issues/X-1"): httpx.Response(status, json={"error": {"code": code, "message": "서버 메시지", "fields": {"name": ["필수"]}}})})
    with pytest.raises(OfficeApiError) as e:
        server.get_issue(3, "X-1")
    assert hint in str(e.value) and str(status) in str(e.value) and TOKEN not in str(e.value)


def test_non_json_error_and_network_error_are_reported(fake):
    fake({("GET", f"{P}/3/issues/X-1"): httpx.Response(502, text="bad gateway")})
    with pytest.raises(OfficeApiError, match="502"):
        server.get_issue(3, "X-1")

    def boom(req):
        raise httpx.ConnectError("refused", request=req)

    c = OfficeClient(Config(BASE, TOKEN), transport=httpx.MockTransport(boom))
    with pytest.raises(OfficeApiError, match="연결") as e:
        c.get("/task/projects")
    assert TOKEN not in str(e.value)


def test_config_requires_both_env_vars_and_never_prints_token(monkeypatch):
    monkeypatch.delenv("OFFICE_API_URL", raising=False)
    monkeypatch.setenv("OFFICE_API_TOKEN", TOKEN)
    with pytest.raises(SystemExit) as e:
        Config.from_env()
    assert "OFFICE_API_URL" in str(e.value) and TOKEN not in str(e.value)
    monkeypatch.setenv("OFFICE_API_URL", BASE + "/")
    monkeypatch.delenv("OFFICE_API_TOKEN")
    with pytest.raises(SystemExit) as e:
        Config.from_env()
    assert "OFFICE_API_TOKEN" in str(e.value)
    monkeypatch.setenv("OFFICE_API_TOKEN", TOKEN)
    cfg = Config.from_env()
    assert cfg.base_url == BASE and TOKEN not in repr(cfg)  # repr 에도 토큰이 없다
    monkeypatch.setenv("OFFICE_API_TOKEN", "not-an-api-token")
    with pytest.raises(SystemExit, match="ofc_"):
        Config.from_env()
