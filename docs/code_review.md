# Code Review — 2026-07-25

Full-repo review of the Kanban Project Management MVP (Next.js static frontend +
FastAPI backend, SQLite persistence, OpenRouter AI sidebar). Scope covered every
tracked file: backend routes/DB layer, frontend reducer/components/pages, Docker
packaging, CI-adjacent config (ESLint/Vitest/Playwright), and docs.

Each finding below is marked with its status after remediation:
**Fixed** (changed in this pass), or **Noted** (left as-is, with rationale).

---

## Critical

### 1. Real OpenRouter API key committed to git — Fixed

`.env` (containing a live `OPENROUTER_API_KEY`) was tracked in git, added in commit
`2b63760`. Root cause: the root `.gitignore` was corrupted — saved as UTF-16LE text
(apparently leftover from an unrelated tool's scaffolding, mixed with `.refact/`
artifacts also cleaned up in that same commit) — so every pattern in it, including
`.env`, silently matched nothing. `git check-ignore -v .env` returned "not ignored"
before the fix.

The leaking commit had **not** been pushed to `origin/main` (confirmed via
`git branch -r --contains 2b63760` and `git rev-list`), so exposure was local-only.

**Actions taken** (all approved by the user before running):
- Rewrote `.gitignore` in plain UTF-8 with correct entries (`.env`, `node_modules/`,
  Python caches/venv, `backend/data/`, `backend/static/`, OS/editor cruft).
- Added `.env.example` with a placeholder value.
- Rewrote local git history: `git reset --soft` back to the parent commit,
  unstaged `.env`, and recommitted the same legitimate changes (new hash `055900f`)
  without the secret. Expired reflogs and ran `git gc --prune=now` to physically
  remove the old commit and blob from the local object database — verified via
  `git fsck --unreachable` (clean) and `git cat-file -p 2b63760` (no longer resolves).
- `.env` remains present and untracked in the working tree, so local dev/Docker
  keep working unchanged.

**Action still required from you:** rotate the `OPENROUTER_API_KEY` at OpenRouter.
Even though the commit wasn't pushed, the key sat in plaintext in a git object on
disk; rotating is the only way to be fully certain it's no longer valid. This is
outside what I can do — I don't have access to your OpenRouter account.

---

## High

### 2. Authentication bypass via hardcoded session cookie value — Fixed

`backend/app/main.py` previously defined:
```python
SESSION_COOKIE_VALUE = "user-session"
```
and `is_authenticated()` did a plain `==` check against it. Because this value was
a fixed literal baked into source code (not generated from the login step in any
way), anyone with read access to the repository could set
`Cookie: pm_session=user-session` directly and reach every authenticated route —
`/api/board/me`, `/api/ai/board`, etc. — without ever calling `/api/login` or
knowing the credentials. This is strictly worse than the already-accepted
"hardcoded `user`/`password`" MVP simplification (documented and fine for this
project's scope), because it requires no guessing at all and is visible to anyone
who reads the code.

**Fix:** the session value is now generated once per process via
`secrets.token_urlsafe(32)` and compared with `secrets.compare_digest`. Restarting
the backend invalidates all sessions, which is acceptable for this single-user MVP
and adds no new moving parts (no session store, no expiry logic — still just one
process-wide token, matching the existing "one board, one user" design).

Regression test added: `test_session_cookie_is_not_a_guessable_static_value` in
`backend/tests/test_main.py` asserts the value isn't the old literal and that
guessed cookie values are rejected.

---

## Medium

### 3. ESLint was linting generated coverage artifacts — Fixed
`frontend/eslint.config.mjs`'s `globalIgnores` covered `.next/**`, `out/**`,
`build/**`, `next-env.d.ts` but not `coverage/**`, so `npm run lint` was scanning
`frontend/coverage/block-navigation.js` (a v8-generated report file) and emitting
an "unused eslint-disable directive" warning on generated code. Added
`"coverage/**"` to the ignore list.

### 4. No backend test suite existed — Fixed
Despite `CLAUDE.md` ("Backend business logic changes require backend unit tests")
and `backend/AGENTS.md` ("Add backend unit tests for route behavior when backend
logic changes") explicitly requiring it, there were zero backend tests — no
coverage of auth, board CRUD/validation, or the AI read-only enforcement. Since
this review changes backend auth logic (finding #2), tests were required by the
project's own rules.

Added `backend/tests/test_main.py` (18 tests, `pytest` + FastAPI `TestClient`,
each test isolated against a fresh temp SQLite file via `monkeypatch`):
- health check
- login success/failure, cookie issuance, logout
- the session-bypass regression test (#2)
- board GET/POST auth gating, unknown-user-id rejection
- board payload validation: mismatched column keys, a card listed in two columns,
  blank card title
- AI endpoint: auth gating, empty-question rejection, structured-response parsing,
  and rejection of any response containing a `boardUpdate` key

Added `pytest`/`httpx` as a `test` extra in `backend/pyproject.toml`, and
documented the run command in `CLAUDE.md`.

### 5. Vitest coverage scope was implicit, not declared — Fixed
`vitest.config.ts`'s coverage block had no `include`, so the reported 80% gate was
only meaningful because v8's default behavior happens to skip files nothing ever
imports — i.e., it silently mirrors "only `src/lib/kanban/` has tests today."
`CLAUDE.md` scopes the requirement to `src/lib/kanban/` explicitly ("Any change to
`src/lib/kanban/` must include or update unit tests"), so made that scope explicit
with `include: ["src/lib/kanban/**"]` rather than relying on incidental behavior
that would silently stop working the moment any other file gets imported by a test.

---

## Low / Informational (not changed)

These are accepted tradeoffs or cosmetic issues, left as-is to avoid scope creep
beyond the stated MVP:

- **No `Secure` flag on the session cookie.** Fine for the documented
  `http://localhost:8000` Docker-first runtime; would matter if this were ever
  exposed on a non-localhost origin. Not changed because forcing `Secure` could
  break the documented local HTTP workflow on some browsers/hosts.
- **No rate limiting on `/api/login` or the AI endpoints.** Consistent with
  `CLAUDE.md`'s explicit acceptance of hardcoded single-user credentials for MVP
  scope; adding throttling here would be defensive code beyond what's asked.
- **Minor information disclosure:** `request_openrouter_messages` propagates raw
  upstream HTTP error bodies into the 502 response, and `POST /api/ai/test`
  returns the full raw OpenRouter response to the (already-authenticated) caller.
  Low impact, only reachable by the one logged-in user.
- **`validate_board_payload` doesn't enforce a fixed column count.** The business
  requirement ("columns are fixed in count but can be renamed") is only enforced
  by the UI, not the API — a direct API call could add/remove columns. Not
  exploitable beyond what the single authenticated user could already do to their
  own board.
- **`@app.on_event("startup")` is deprecated** in the installed FastAPI version in
  favor of lifespan handlers. Still fully functional; cosmetic modernization only.
- **Root `package.json` name is `"second-project"`**, mismatched with the repo
  name. Cosmetic.
- **`docs/PLAN.md` is stale** relative to the actual (correct) implementation: it
  still lists "a sidebar AI chat can create, edit, or move one or more cards" as a
  business requirement, but `CLAUDE.md`, `docs/ai-schema.md`, and the code all
  correctly agree the AI sidebar is read-only, and the backend enforces that
  structurally (rejects any response containing a `boardUpdate` key, not just via
  prompt instructions — solid defense-in-depth against prompt injection through
  card titles/details too). The code is right; the planning doc just wasn't
  updated. Worth a doc pass later to avoid confusing future contributors.

---

## What's already solid (no action needed)

- All SQL access in `backend/app/db.py` is parameterized — no injection risk.
- `validate_board_payload` is thorough: rejects duplicate/mismatched column keys,
  cards referenced by more than one column, orphaned card references, and blank
  titles.
- The AI endpoint's read-only guarantee doesn't rely solely on the system prompt —
  it structurally rejects any parsed response containing a `boardUpdate` key,
  which also defends against prompt-injection attempts smuggled in via card
  titles/details in the board JSON sent to the model.
- `resolve_authorized_username` correctly restricts `/api/board/{user_id}` to
  `"me"` or the one valid username — no IDOR via arbitrary user IDs.
- Frontend reducer (`src/lib/kanban/reducer.ts`) is a pure function with solid
  unit test coverage of edge cases (out-of-range indices, unknown columns/cards,
  blank input trimming).

---

## Retest results (after all fixes)

| Check | Result |
|---|---|
| `npm run lint` | Clean, 0 warnings/errors |
| `npm run typecheck` | Clean |
| `npm run test:unit -- --coverage` | 17/17 passed; 95.2% stmts / 94.1% branches / 100% funcs / 95.2% lines (≥ 80% gate) |
| `python -m pytest backend/tests` | 18/18 passed |
| `npm run test:e2e` (Playwright, against rebuilt Docker container) | 2/2 passed |
| `docker compose up --build` | Rebuilds and starts cleanly with all fixes |
