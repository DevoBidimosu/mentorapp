# DEVLOG — MentorApp
Developer log: decisions, problems solved, patterns established.

---

## 2026-03-24 — Session 14 (S14): Route Alignment + Version Consistency Audit

### What This Session Did

Performed the deepest audit yet of MentorApp at the v1.3 boundary. Session ran
cold-start — inputs were `mentorapp_v3.zip`, `SEVENTH_ITERATION_MASTER_ARCHIVE.md`,
and `SESSION_S13_COMPLETE_SUMMARY.md`.

---

### Bug 1: Quiz Route Field Name Mismatch (CRITICAL — silent data corruption)

**The pattern:** `api.ts` sends `source_text` and `skill_name` to `/api/quiz/generate`.
The route was implemented as `payload: dict` and called `payload.get("text", "")` and
`payload.get("skill", "general")` — wrong key names.

**Why it was silent:** FastAPI accepts any `dict` without validation. The route never
errored. It just silently passed `""` as `source_text` to the quiz generator, which
then generated quiz questions from nothing. No crash, no 422 — just nonsense output.

**The lesson:** Every route that accepts `dict` is a liability. A raw `dict` parameter
has no validation, no field names enforced, and no IDE autocomplete. Any mismatch
between caller and callee is invisible until you compare field names manually.

**Fix:** Replaced `payload: dict` with a typed `GenerateQuizRequest(BaseModel)`.
Pydantic now rejects any request that doesn't include `source_text` — the client gets
a 422 immediately instead of AI-generated nonsense.

**Rule added to canon:** Every route must use a Pydantic model for request bodies.
`dict` as a route parameter is never acceptable.

---

### Bug 2: Version Triple Mismatch

Three places had the version wrong simultaneously:
- `backend/main.py` FastAPI app init: `version="1.0.0"` (stale by 2 releases)
- `backend/main.py` health endpoint dict: `"version": "1.1.0"` (stale by 1)
- `tests/backend/test_mentorapp.py:605`: asserted `"1.1.0"` — test would fail once fixed

Root cause: the test was written to assert the current state, not the intended state.
When the health version was updated from `"1.0.0"` to `"1.1.0"` in a prior session,
the test was updated to match — but then the version was never updated again.

**Fix:** All three updated to `"1.2.0"`. `frontend/package.json` and `App.tsx` sidebar
also updated. Added a regression test that checks `app.version` directly so future
version bumps can't slip past the test suite again.

---

### Pattern: Stub Routes That api.ts Calls (13 missing endpoints)

This is the third session in a row to find routes that `api.ts` calls but don't exist
in the backend. The pattern:

1. `api.ts` is written to call a complete API surface
2. Backend route stubs are written quickly for startup validation
3. The stubs don't implement all endpoints `api.ts` expects
4. Frontend silently gets 404s on those endpoints

**S14 endpoints added:** `/quiz/answer`, `/quiz/due/{user_id}`, `/users/{user_id}`,
`/users/{user_id}/stats`, `/skills/{user_id}`, `/skills/onboarding`, `/skills/gaps`,
`/character/{user_id}`, `/character/{user_id}/react`, `/gamification/badges`,
`/gamification/{user_id}/badges`, `/gamification/{user_id}/leaderboard-stats`.

**New protocol added to S14 audit standard:** After every stub-route session,
compare every call in `api.ts` against every route registered in all router files.
Any call with no matching route is a bug.

---

### Decision: Stub vs. Wire-to-DB

For endpoints like `/quiz/answer` and `/quiz/due`: the `QuizAttempt` DB model exists,
but the spaced-repetition scheduling logic (`calculate_next_review`) hasn't been wired
to DB writes yet. Decision: implement the route with correct request/response shapes,
return sensible stub data (empty list for `due`, `{recorded: true}` for `answer`),
and mark as `# TODO: wire to DB in v1.4`. This gives `api.ts` a working target
without blocking the SM-2 implementation which deserves its own session.

---

### S14 Eighth-Iteration Prompt Improvement

Prior iterations added the route→service boundary verification mandate. The gap
that survives all seven prior passes:

**Gap:** No protocol for verifying that route request bodies match what `api.ts` sends.
Prior audits verified service ↔ route alignment (service signatures vs. route callers).
No prior audit verified frontend ↔ route alignment (frontend field names vs. route models).

**Eighth-order addition — FRONTEND→ROUTE FIELD NAME VERIFICATION:**
- Step F1: For every `api.ts` function, list the exact field names sent in the request body
- Step F2: For every route that receives that request, list the field names the Pydantic model expects (or dict keys extracted)
- Step F3: Cross-check. Any mismatch is a SILENT BUG (no crash, silent empty/wrong value)
- Step F4: If `dict` parameter found anywhere in a route: automatically classify as MEDIUM risk, replace with Pydantic model
- Step F5: Add a test that sends the exact `api.ts` payload shape and verifies a non-error response


## 2026-03-24 — Session 2: AI Provider Migration + Project Restructure

### Problem: Flat file dump, corrupted names
The original zip contained 29 files in a single `/a/` folder with corrupted names
(`config (12).py`, `db (1).py`, `package (1).json`, `index (41).html`).
Root cause: browser download numbering of duplicate filenames from the previous session's
file creation workflow.

**Fix:** Rebuilt the entire directory tree from scratch, then placed each file
in its correct location by purpose rather than by name.

---

### Decision: Groq as primary AI provider

**Options considered:**
1. Keep Anthropic Claude — requires paid API key, not beginner-friendly
2. OpenAI — also paid, similar lock-in
3. Groq — free tier (14,400 req/day), OpenAI-compatible API, fastest inference
4. OpenRouter — free models available, acts as a router itself, also OpenAI-compatible
5. Ollama — fully local, but requires user to install and run locally

**Decision:** Groq primary → OpenRouter fallback → Local optional → Mock

**Rationale:**
- Groq is genuinely free for development, no credit card required
- OpenAI-compatible endpoint means all three providers use identical request format
- Adding OpenRouter as fallback means near-zero downtime even if Groq rate-limits
- Local option keeps the project usable offline / air-gapped
- Mock fallback means the app runs without any API key (reduced features)

**Implementation:** `backend/services/ai_router.py` — single `AIRouter` class
with `_call_provider()` using `httpx.AsyncClient` for all providers.
Provider selection is a simple ordered list; first success wins.

---

### Decision: OpenAI-compatible API format for all providers

Groq, OpenRouter, and Ollama all support the `/v1/chat/completions` endpoint
with the same request schema as OpenAI. This means:
- `ai_router.py` has ONE `_call_provider()` method used for all providers
- Switching providers is just changing the `base_url` + `api_key` + `model`
- No provider-specific SDKs needed — just `httpx`

This was the key insight: remove `anthropic` package (which uses a different
message format with `system` as a separate field) and replace with raw HTTP
calls that work identically across all three providers.

---

### Decision: `json_mode=True` for structured outputs

Project generator and quiz generator need JSON arrays back. Groq and OpenRouter
both support `response_format: {"type": "json_object"}` which forces JSON output.

However: this returns a JSON *object*, not an array. So the system prompts for
both generators say "respond with a JSON object with a 'projects' key containing
an array" (or "questions" key). The parser checks for this wrapper and unwraps it.

Fallback: if the model returns a bare array anyway (valid JSON), that also works.
If JSON parse fails entirely: mock data is returned and the error is logged.

---

### Problem: Missing route files

The original project had `projects.py` as a stub that tried to import routes
for quiz, character, gamification, skills, users — but those files didn't exist.
FastAPI would fail to start entirely.

**Fix:** Created all missing route files:
- `skills.py` — CRUD for skill nodes
- `quiz.py` — generate quiz + list quizzes
- `users.py` — user profile (returns demo user for now)
- `character.py` — character stage + evolution
- `gamification.py` — XP stats + award endpoint

These are stubs with correct route structure — ready to wire to DB models in v1.1.

---

### Pattern: Service layer receives primitives, not ORM models

In v1.0, service functions took SQLAlchemy ORM objects (`user: User`, `project: Project`).
This made them hard to test without a database.

**Fix in v1.1:** Service functions now accept primitive types (strings, ints, lists of dicts).
This means:
- Tests can call service functions without setting up a test DB
- API routes do the ORM lookup and pass primitives to services
- Services are pure logic — no DB dependency

Example before:
```python
async def chat(user: User, project: Optional[Project], ...)
```
Example after:
```python
async def chat(username: str, level: int, project_title: str, ...)
```

---

### Problem: `db.py` import issue

`init_db()` imported from `backend.models import user, skill_graph, session, project, quiz, character`
but `project`, `quiz`, `character` models weren't in the models directory.

**Fix:** Removed non-existent model imports from `init_db()`. Models directory currently
has: `user.py`, `skill_graph.py`, `session.py`. The missing models will be added in the
next sprint when the DB schema is fully designed.

---

## 2026-03-23 — Session 1: Concept → Architecture

### Merged concepts: Gamified Productivity App + Maker Maker Mentor

Both concepts were developed independently across ChatGPT sessions. Key shared mechanics:
- Gamification (XP, badges, levels)
- Character-based engagement
- Session tracking
- Quiz generation
- Open-source extensibility

**Merge decision:** Rather than a feature flag or plugin toggle, the two concepts
are baked into a single unified UX:
- The Avatar (from Gamified Prod) is always present and always watching
- The Mentor Engine (from MMM) powers the chat interface
- The Skill Graph (from MMM) feeds both the avatar's behavior profiling and the mentor
- The Archive (from MMM) stores both session logs and gamification records

**The Avatar IS the mentor.** When it escalates (blade sharpen, doom approach), it's
not a separate system — it's the same entity the user is mentoring with. This creates
coherent UX: the mentor knows why you're distracted because it saw your mouse leave.

---

### Architecture choice: FastAPI + React (not Next.js)

**Rationale:**
- Separate frontend/backend keeps AI calls in the backend (no API key exposure)
- FastAPI's async support matches the async AI calls perfectly
- Vite dev server is faster than Next.js for component-focused development
- SSR not needed for an app that's user-specific and not SEO-driven

**Database:** SQLite default (zero-config), `DATABASE_URL` swap for Postgres in production.
Using `aiosqlite` driver for async compatibility with FastAPI.

---

### Design principle: Graceful degradation everywhere

Every AI call has a mock fallback. Every route works with demo data.
Rationale: someone who just cloned the repo and hasn't set up API keys should still
be able to run the app and understand what it does. The mock responses aren't
placeholder text — they demonstrate the actual behavior.

---

### Open questions (carried forward)

1. **Skill graph self-report vs. inference:** Currently v1.0 seeds from onboarding
   (5-question self-report). Inference from session outputs would be more accurate
   but requires analyzing code quality — a harder ML problem. Phase 2.

2. **Public archive / portfolio mode:** Should sessions be exportable as a portfolio?
   Currently all data is local/private. A `public: bool` flag on sessions would
   enable this without a full redesign.

3. **Plugin architecture:** How extensible should the quiz/project generator be?
   Current thinking: a `plugins/` directory with a `Plugin` base class and a
   registry pattern. Users drop Python files in, app auto-discovers them.

4. **Social layer:** Async peer mentorship (user A helps user B on a past session
   log) vs. live co-building (WebSocket session sharing). Both require auth +
   real-time — defer to post-MVP.
