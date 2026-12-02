"""사내 API(/api/v1) 호출 클라이언트. 토큰은 Authorization 헤더로만 보내고 어떤 출력·오류에도 싣지 않는다."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import httpx

TOKEN_PREFIX = "ofc_"


class OfficeApiError(Exception):
    """AI 도구에 그대로 보여 줄 한국어 오류 메시지."""


@dataclass(frozen=True)
class Config:
    base_url: str
    token: str = field(repr=False)

    @classmethod
    def from_env(cls) -> "Config":
        url = os.environ.get("OFFICE_API_URL", "").strip().rstrip("/")
        token = os.environ.get("OFFICE_API_TOKEN", "").strip()
        if not url:
            raise SystemExit("환경변수 OFFICE_API_URL 이 필요합니다. 예: https://work.example.com")
        if not token:
            raise SystemExit("환경변수 OFFICE_API_TOKEN 이 필요합니다. 인트라넷 '내 메뉴 > API 토큰'에서 발급하세요.")
        if not token.startswith(TOKEN_PREFIX):
            raise SystemExit(f"OFFICE_API_TOKEN 은 '{TOKEN_PREFIX}'로 시작하는 API 토큰이어야 합니다. 로그인 세션 토큰이 아닙니다.")
        return cls(url, token)


_HINTS = {
    401: "인증에 실패했습니다. API 토큰이 만료·폐기됐거나 잘못됐을 수 있습니다. '내 메뉴 > API 토큰'에서 확인해 주세요.",
    403: "이 계정의 권한으로는 할 수 없는 작업입니다(권한 부족).",
    404: "대상을 찾을 수 없습니다. 프로젝트 ID나 이슈 키를 확인해 주세요.",
    400: "요청이 올바르지 않습니다.",
    409: "현재 상태와 충돌합니다.",
    422: "입력값이 올바르지 않습니다.",
}


def _describe(resp: httpx.Response) -> str:
    status = resp.status_code
    msg, fields = "", ""
    try:
        err = resp.json().get("error", {})
        msg = err.get("message") or ""
        if err.get("fields"):
            fields = " / ".join(f"{k}: {', '.join(v)}" for k, v in err["fields"].items())
    except (ValueError, AttributeError):
        pass
    head = _HINTS.get(status, "서버 오류가 발생했습니다." if status >= 500 else "요청에 실패했습니다.")
    return " ".join(p for p in (f"[{status}] {head}", msg if msg and msg not in head else "", f"({fields})" if fields else "") if p)


class OfficeClient:
    def __init__(self, cfg: Config, transport: httpx.BaseTransport | None = None) -> None:
        self._http = httpx.Client(base_url=f"{cfg.base_url}/api/v1", headers={"Authorization": f"Bearer {cfg.token}"},
                                  timeout=30.0, transport=transport)

    def request(self, method: str, path: str, *, params: list[tuple[str, Any]] | None = None, json: Any = None) -> Any:
        try:
            resp = self._http.request(method, path, params=params or None, json=json)
        except httpx.HTTPError as e:  # 메시지에 요청 헤더가 들어가지 않도록 종류만 알린다
            raise OfficeApiError(f"서버에 연결하지 못했습니다({type(e).__name__}). OFFICE_API_URL 을 확인해 주세요.") from None
        if resp.status_code >= 400:
            raise OfficeApiError(_describe(resp))
        return resp.json() if resp.content else None

    def get(self, path: str, params: list[tuple[str, Any]] | None = None) -> Any:
        return self.request("GET", path, params=params)

    def post(self, path: str, body: dict) -> Any:
        return self.request("POST", path, json=body)

    def patch(self, path: str, body: dict) -> Any:
        return self.request("PATCH", path, json=body)
