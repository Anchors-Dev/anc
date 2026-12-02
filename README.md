# anc

앵커스 인트라넷을 AI 에이전트(Claude Code 등)에서 쓰기 위한 스킬 모음 저장소다.
[skills.sh](https://skills.sh)의 `npx skills` CLI로 어떤 프로젝트에서든 설치해 쓸 수 있다.

## 스킬 목록

| 스킬 | 설명 | 필요한 것 |
|---|---|---|
| [`office-api`](skills/office-api/SKILL.md) | 내 API 토큰(`ofc_…`)으로 인트라넷 REST API(`/api/v1`: 근무관리·영업·프로젝트·Task)를 직접 호출하는 방법과 규칙 | 환경변수 `OFFICE_API_URL`, `OFFICE_API_TOKEN` |
| [`issue-triage`](skills/issue-triage/SKILL.md) | 현재 레포의 열린 GitHub 이슈를 분류·요약·수정 가치 점수화해 순위 리포트로 출력 (읽기 전용, 수정·코멘트·라벨 변경 없음) | `gh` CLI (`gh auth login`) |

## 빠른 시작

설치할 프로젝트 루트에서 실행한다.

```bash
# 1. 어떤 스킬이 있는지 확인
npx skills add Anchors-Dev/anc --list

# 2. 설치 (대화형으로 대상 에이전트 선택)
npx skills add Anchors-Dev/anc
```

> 이 저장소는 public이라 별도 인증 없이 설치된다. HTTPS가 막힌 환경에서는 SSH 주소를 쓴다: `npx skills add git@github.com:Anchors-Dev/anc.git`

## 설치 옵션

| 목적 | 명령 |
|---|---|
| 특정 스킬만 설치 | `npx skills add Anchors-Dev/anc --skill office-api` |
| 전역(사용자 단위) 설치 | `npx skills add Anchors-Dev/anc -g` |
| 특정 에이전트에만 설치 | `npx skills add Anchors-Dev/anc -a claude-code` |
| 전체 스킬·전체 에이전트, 질문 없이 | `npx skills add Anchors-Dev/anc --all` |
| 심볼릭 링크 대신 파일 복사 | `npx skills add Anchors-Dev/anc --copy` |

프로젝트 설치는 해당 프로젝트에서만, `-g` 전역 설치는 모든 프로젝트에서 스킬이 보인다.

## 관리

```bash
npx skills list                 # 설치된 스킬 목록
npx skills update               # 최신 버전으로 갱신
npx skills remove office-api    # 제거
```

## 사용 준비 (office-api)

`office-api`는 환경변수 두 개가 있어야 동작한다. 없으면 스킬이 안내 후 멈춘다.

1. 인트라넷 `내 메뉴 > API 토큰`(`/my-menu/api-token`)에서 토큰을 발급한다.
2. 셸 프로필(`~/.zshrc` 등)이나 프로젝트의 `.env`(커밋 금지)에 설정한다.

```bash
export OFFICE_API_URL="https://<인트라넷 주소>"   # 끝에 / 나 /api/v1 없이
export OFFICE_API_TOKEN="ofc_..."
```

- 토큰은 발급자의 권한 그대로 동작한다. 유출되지 않게 주의하고, 코드·로그·커밋에 넣지 않는다.
- 읽기(GET)는 바로 실행하고, 쓰기·삭제는 에이전트가 사용자 확인을 받은 뒤 실행한다.
- 로그인·비밀번호 변경·토큰 발급 경로는 토큰으로 호출할 수 없다.

### Claude Code 프로젝트별 설정 (`.claude/settings.local.json`)

셸 프로필 대신 프로젝트마다 따로 설정하려면 사용하는 프로젝트의 `.claude/settings.local.json`에 `env`로 넣는다. 이 파일은 개인용(커밋 대상 아님)이라 토큰을 두기에 맞다. 프로젝트 공용인 `.claude/settings.json`에는 토큰을 넣지 않는다.

```json
{
  "env": {
    "OFFICE_API_URL": "https://<인트라넷 주소>",
    "OFFICE_API_TOKEN": "ofc_..."
  }
}
```

1. 프로젝트 루트에 `.claude/settings.local.json`을 만들고 위 내용을 넣는다. 이미 파일이 있으면 기존 키는 두고 `env`만 합친다.
2. `.gitignore`에 `.claude/settings.local.json`이 있는지 확인한다. Claude Code가 이 파일을 만들 때 보통 자동으로 추가하지만, 직접 만들었다면 `git check-ignore .claude/settings.local.json`으로 확인한다.
3. Claude Code를 다시 시작한다(실행 중인 세션에는 반영되지 않는다).

```
.claude/settings.local.json 작성 → gitignore 확인 → Claude Code 재시작 → 스킬이 $OFFICE_API_TOKEN 사용
```

- 이 `env`는 Claude Code가 실행하는 명령에 전달되므로 `office-api`의 `curl … $OFFICE_API_TOKEN`이 그대로 동작한다.
- 아래 MCP 서버(`.mcp.json`의 `${OFFICE_API_TOKEN}` 참조)가 이 값을 읽는지는 확인하지 못했다. MCP는 `claude mcp add --env …`로 값을 직접 넘기는 방법이 확실하다.

## MCP 서버 (office-task)

`mcp/`에는 Task 프로젝트·이슈를 읽고 쓰는 로컬 stdio MCP 서버(`office-task-mcp`, 도구 9개)가 들어 있다. `office-api` 스킬은 이 MCP가 연결돼 있으면 Task 작업에 MCP 도구를 먼저 쓰고, MCP에 없는 동작만 REST로 호출한다. `npx skills`는 MCP 서버를 설치하지 않으므로 별도로 등록한다. [uv](https://docs.astral.sh/uv/)가 필요하다.

```bash
claude mcp add office-task \
  --env OFFICE_API_URL=https://<인트라넷 주소> \
  --env OFFICE_API_TOKEN=ofc_... \
  -- uvx --from "git+ssh://git@github.com/Anchors-Dev/anc.git#subdirectory=mcp" office-task-mcp
```

프로젝트 파일로 공유하려면 프로젝트 루트의 `.mcp.json`에 넣는다. 토큰은 환경변수로만 참조하고 파일에 쓰지 않는다.

```json
{
  "mcpServers": {
    "office-task": {
      "command": "uvx",
      "args": ["--from", "git+ssh://git@github.com/Anchors-Dev/anc.git#subdirectory=mcp", "office-task-mcp"],
      "env": {
        "OFFICE_API_URL": "${OFFICE_API_URL}",
        "OFFICE_API_TOKEN": "${OFFICE_API_TOKEN}"
      }
    }
  }
}
```

도구 목록, 환경변수, 개발 방법은 [mcp/README.md](mcp/README.md)를 본다. AI에 붙이는 토큰은 비관리자 계정으로 발급하길 권한다.

## 저장소 구조

`npx skills`는 `skills/<스킬명>/SKILL.md`를 찾아 스킬로 인식한다.

```
anc/
├── README.md
├── mcp/                   # office-task MCP 서버 (Python, uv)
│   ├── pyproject.toml
│   ├── office_task_mcp/
│   └── tests/
└── skills/
    ├── office-api/
    │   └── SKILL.md
    └── issue-triage/
        └── SKILL.md
```

## 스킬 추가·수정

스킬을 추가하거나 고치면 push만 하면 된다. 사용하는 쪽은 `npx skills update`로 받아간다.

```
스킬 작성 → 로컬 검증 → push → 사용 프로젝트에서 update
```

1. `skills/<스킬명>/SKILL.md`를 만든다. `npx skills init <스킬명>`으로 뼈대를 만들 수도 있다.
2. 파일 맨 위 frontmatter에 `name`과 `description`을 넣는다. `name`은 폴더명과 같게 한다.
3. **description에 `: `(콜론+공백)이 들어가면 큰따옴표로 감싼다.** 그렇지 않으면 YAML 오류로 스킬이 조용히 무시된다.
4. 로컬에서 인식되는지 확인한다.
   ```bash
   npx skills add . --list    # 목록에 보이고 SKIPPED 경고가 없어야 한다
   ```
5. 이 README의 스킬 목록 표에 한 줄 추가하고 commit·push 한다.

```markdown
---
name: my-skill
description: "무엇을 하는 스킬인지, 언제 써야 하는지(트리거 문구 포함)"
---

# my-skill

에이전트가 따를 지침…
```
