---
name: issue
description: "Review the open issues of a project in the intranet Task system (queried through the `anc` skill / office-task MCP) and triage them — classify, summarize, and score each one's fix-worthiness against the project's own docs — then print a ranked report so you can decide which to act on. Source code is assumed to live on GitLab (`glab`). Read-only: it writes nothing (no files, no state/comment changes in Task, no GitLab changes). It never fixes, comments, closes, or opens MRs — judgment and the fix stay with you. Use when you want to review/triage Task issues or decide which are worth fixing, in contexts like 'issue triage', 'triage issues', 'which issues to fix', 'review open issues', '이슈 트리아지', '이슈 검토', 'Task 이슈 정리', '어떤 이슈 고칠지'."
---

# issue — read-only Task issue triage reporter

Run it on demand to look over a project's open issues in the intranet **Task** system and get a ranked, reasoned triage — then *you* pick what's worth doing and start the real work (or fix it directly). Source code is assumed to be hosted on **GitLab**.

**It is read-only.** It queries Task and prints a report. It **writes nothing** — no files, no Task state/comment/priority changes, no GitLab labels/comments, no MRs. It does **not** decide "this will be fixed" and it does **not** fix anything: the fix-worthiness call and the fix itself are yours.

**Language**: respond in the user's language (detect it from their messages) — this file is authored in English, but the report and any prompt you show are written in the user's language.

## Prerequisite — Task access via the `anc` skill

Issues are read through the **`anc` skill** (intranet API, token auth). Follow its rules for credentials and calls.

- Prefer the **`office-task` MCP** tools (`list_projects`, `get_project_meta`, `list_issues`, `get_issue`, `list_comments`, `list_activities`) when connected; otherwise call the REST API the way `anc` describes. Use **GET/read tools only**.
- If `OFFICE_API_URL` / `OFFICE_API_TOKEN` are missing, **stop with one line** of guidance pointing to the `anc` setup — do not work around it.
- Optional: `glab` (GitLab CLI, `glab auth status`) is used only to check whether an issue's work is already in flight. If `glab` is missing or unauthenticated, skip that check and say so — it never blocks triage.

## What it does

### 1. Pick the project and fetch open issues

- `list_projects`, then choose the project: use the one the user named; otherwise match the current repo/directory name; if still ambiguous, **ask the user** which project.
- `get_project_meta(project_id)` to learn the state IDs — issue filters take integer IDs, not names. "Open" means the states that are not completed/cancelled; confirm the mapping from the meta rather than guessing.
- `list_issues(project_id, state_ids=[open states…])` for the queue; keep to a manageable number (~50).
- For each issue you'll actually triage: `get_issue(project_id, issue)` for the body, and `list_comments` for the discussion.
- Closed/completed issues are out of the queue — Task's state *is* the queue; there is no local inbox.

### 2. Read the project's own bar

Skim what the project already decided so triage is measured against *this* project, not generic taste: `README`, `CLAUDE.md`, and any `docs/` or ADR-style decision records in the repo (`.forge/CONTEXT.md`, `.forge/adr/*.md` if present). An issue asking for something a recorded decision explicitly rejected is low-worth (cite it). If none exist, triage on general engineering judgment and say so.

### 3. Triage each issue

- **Classification** — `bug` / `feature` / `question` / `docs` / `noise` (spam, off-topic, duplicate).
- **Summary** — one line: what is actually being asked.
- **Fix-worthiness** — `high` / `medium` / `low` **with a one-line reason**: is it a real, reproducible problem? does it align with project scope/decisions? is there enough information to act? Severity × clarity × alignment. Task's own priority is an input, not the verdict.
- **Effort** — rough `S` / `M` / `L`.
- **Recommendation** — one of: `→ fix (worth grilling)` / `→ needs info (ask the reporter)` / `→ wontfix (reason)` / `→ already in flight`.

**Lightly filter what's already handled.** If `glab` works, search merge requests and branches for the issue's key/number (e.g. `glab mr list --search "<key>"`, also `--state merged` when relevant) and check Task activities; mark matches `→ already in flight` instead of re-triaging.

### 4. Print the ranked report

Sort by fix-worthiness (`high → medium → low`), then print a compact table (in the user's language), using Task's issue key:

```
Key    | Class   | Worth  | Effort | Issue (title)                    | Recommendation
PRJ-42 | bug     | high   | S      | crash on empty config            | → fix (worth grilling)
PRJ-39 | feature | medium | M      | add --json output                | → needs info (use case?)
PRJ-31 | feature | low    | L      | plugin marketplace mirror        | → wontfix (contradicts ADR-0011)
PRJ-28 | question| —      | —      | how to install on Windows?       | → answer in thread (no code)
```

Under the table, give a 2–3 line synthesis: how many are genuinely worth fixing now, any recurring theme, and the single one you'd start with — but make clear **the call is the user's**.

### 5. Hand off (you don't act)

Close by pointing out that the user picks a worthy issue and starts the real work (grill it into a plan, or fix it directly; reference the Task issue key in the GitLab branch/MR so it stays linked). issue stops here — it has only reported and pointed; it still writes nothing itself.

## What it does NOT do

- No writing of any kind — no files, no Task changes (state, comments, create/update), no GitLab changes, no MRs.
- No auto-fixing and no auto-deciding "this gets fixed" — that judgment is the user's.
- No scheduling/polling/webhooks — it runs only when you invoke it.
- Task (via `anc`) for issues and GitLab (via `glab`) for source only; no other tracker or host.
