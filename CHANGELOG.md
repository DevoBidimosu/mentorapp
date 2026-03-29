# CHANGELOG
All notable changes to MentorApp are documented here.
Format: [VERSION] — DATE — Summary
Most recent version first.

---

## [1.3.0] — 2026-03-24 — S14 Deepest Audit: Route Alignment + Version Consistency

### 🔴 Critical Bugs Fixed

#### `backend/api/routes/quiz.py` — Field Name Mismatch (CRITICAL)
- **Bug:** Route extracted `payload.get("text")` and `payload.get("skill")` using raw `dict`
- **Root cause:** No Pydantic model — fields were never validated; wrong key names accepted silently
- **Effect:** `api.ts` sends `source_text` and `skill_name`; route extracted empty strings → quiz generated from nothing
- **Fix:** Replaced `payload: dict` with typed `GenerateQuizRequest(BaseModel)` with correct field names

#### Version Triple Mismatch (MEDIUM)
- **Bug 1:** `backend/main.py` FastAPI init: `version="1.0.0"` (stale by 2 releases)
- **Bug 2:** `backend/main.py` health endpoint: `"version": "1.1.0"` (stale by 1 release)
- **Bug 3:** `tests/backend/test_mentorapp.py:605`: test asserted stale version `"1.1.0"`
- **Fix:** All updated to `"1.2.0"`. `frontend/package.json` also updated. `App.tsx` sidebar updated.

### ✨ Missing Endpoints Added (13 routes)

`api.ts` called these endpoints; all returned 404. Now implemented:

| Route | Method | Change |
|---|---|---|
| `/api/quiz/answer` | POST | Added — records quiz attempt (stub for v1.4 DB wiring) |
| `/api/quiz/due/{user_id}` | GET | Added — spaced repetition queue (stub for v1.4) |
| `/api/users/{user_id}` | GET | Added — DB-connected full user profile |
| `/api/users/{user_id}/stats` | GET | Added — XP + skill graph summary |
| `/api/users/` | POST | Fixed — Pydantic model + DB insert |
| `/api/skills/{user_id}` | GET | Added — full skill graph with nodes |
| `/api/skills/onboarding` | POST | Added — calls `seed_onboarding_skills()` |
| `/api/skills/gaps` | POST | Added — calls `annotate_gaps()` |
| `/api/character/{user_id}` | GET | Added — stage, name, color, animations |
| `/api/character/{user_id}/react` | POST | Fixed — DB-connected, updates user mood |
| `/api/gamification/badges` | GET | Added — full badge catalog from DB |
| `/api/gamification/{user_id}/badges` | GET | Added — user earned badges |
| `/api/gamification/{user_id}/leaderboard-stats` | GET | Added — XP + streak data |

### 🧪 New Tests — `TestS14AuditFixes` (10 new tests)

Tests prevent every S14 bug from regressing:
- Version consistency (app init + health endpoint)
- Quiz field-name alignment (source_text / skill_name)
- 422 validation on empty source_text
- Existence checks for all previously-missing endpoints (quiz/answer, quiz/due, user stats, gamification/badges, skills/onboarding, skills/gaps)

### 📋 Test Count
| Version | Backend Tests | Frontend Tests | Total |
|---------|--------------|----------------|-------|
| v1.0    | 0            | 0              | 0     |
| v1.1    | 28           | 12             | 40    |
| v1.2    | 33           | 12             | 45    |
| **v1.3** | **43**      | **12**         | **55** |

---

## [1.2.0] — 2026-03-24 — S13 Deepest Audit: Route→Service Signature Bug Elimination

### 🔴 Critical Bug Fixes

The v1.1 AUDIT_AND_FIXES document documented a refactor of service functions from
ORM-object parameters to primitive parameters. The route files were **not updated**
to match those new signatures. Every live API call to `/api/mentor/chat`,
`/api/sessions/end`, and `/api/projects/generate` would have raised `TypeError`
at runtime. This release fixes all three.

#### `backend/api/routes/mentor.py`
- **Bug:** `await chat(user=user, project=project, ...)` — passed SQLAlchemy ORM objects
- **Fix:** Now passes `username=user.username, level=user.level, session_count=user.session_count,
  project_title=project.title if project else None, project_constraints=project.constraints if project else None,
  project_skills=project.skills if project else []`

#### `backend/api/routes/sessions.py`
- **Bug:** `await generate_session_summary(user=user, project=..., ...)` — ORM objects
- **Bug 2:** Missing `await db.commit()` after writing `mentor_end_notes` — data loss
- **Fix:** All parameters unpacked to primitives; `db.commit()` added

#### `backend/api/routes/projects.py`
- **Bug:** `await generate_projects(user, skills)` — two positional ORM objects
- **Fix:** User fields unpacked individually; SkillNode ORM objects converted to `list[dict]`

#### `backend/services/project_generator.py`
- **Bug:** Empty AI JSON array `[]` propagated to frontend as empty list
- **Fix:** Empty-list check → falls back to `_mock_projects()`

#### `backend/main.py`
- **Bug:** `/health` endpoint missing `ai` key that tests expected; version wrong
- **Fix:** Health check now returns `ai_router.status()`

### 🧪 New Tests — `TestRouteServiceIntegration` (5 new tests)
- `test_mentor_chat_route_passes_primitives`
- `test_generate_session_summary_route_passes_primitives`
- `test_generate_projects_route_passes_primitives`
- `test_generate_projects_empty_ai_response_uses_mock`
- `test_health_check_includes_ai_status`

---

## [1.1.0] — 2026-03-24 — AI Provider Overhaul (Groq + OpenRouter)

### 🔄 Breaking Changes
- Removed `anthropic` Python package dependency entirely
- `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL` env vars deleted — use `GROQ_API_KEY` instead
- Service constructors no longer take Anthropic client objects

### ✨ New Features
- **`backend/services/ai_router.py`** — Unified AI provider router with automatic fallback chain
  - Primary: Groq (free, fast, `llama-3.3-70b-versatile`)
  - Fallback: OpenRouter (free models, `meta-llama/llama-3.3-70b-instruct:free`)
  - Optional: Local AI (Ollama, LM Studio)
  - Mock: graceful degradation when all providers unavailable
- **`json_mode=True`** parameter for structured JSON responses
- **`/health` endpoint** now returns AI provider status
- Full test suite added (28 backend + 12 frontend tests)

### 🔧 Fixes
- Fixed `config (12).py` → `config.py` (filename corruption from browser download numbering)
- Fixed `db (1).py` → `database/db.py`
- Fixed `package (1).json` → `package.json`
- Fixed `index (41).html` → `index.html`
- Fixed `main (4).py` → `main.py`
- Rebuilt full directory structure from flat file dump
- Added all missing `__init__.py` files
- Created missing route files: `skills.py`, `quiz.py`, `users.py`, `character.py`, `gamification.py`

### 📦 Dependencies
- **Removed:** `anthropic`
- **Added:** `httpx>=0.26.0`

---

## [1.0.0] — 2026-03-23 — Initial Architecture

### Architecture
- Combined Maker Maker Mentor + Gamified Productivity App into unified MentorApp
- FastAPI backend with async SQLAlchemy (SQLite default, PostgreSQL-ready)
- React + Vite frontend with Zustand global state
- Three-mode mentor engine: Explainer | Challenger | Co-builder

### Backend Services
- `mentor_engine.py` — adaptive mentor with skill-graph-aware context
- `project_generator.py` — 3-tier difficulty project brief generation
- `quiz_generator.py` — AI-generated quizzes with SM-2 spaced repetition
- `behavior_tracker.py` — distraction pattern analysis with EMA smoothing
- `gamification_service.py` — XP, badges, streaks, level progression
- `skill_service.py` — skill graph management and gap annotation

### Frontend Components
- `Avatar.tsx` — floating character with mouse-tracking eyes, escalating distraction reactions
- `Dashboard.tsx` — session overview, XP display, recent activity
- `MentorChat.tsx` — real-time mentor conversation with mode switcher
- `useFocusMonitor.ts` — mouse boundary detection, tab visibility, keyboard idle tracking
- `useStore.ts` — Zustand global state (user, session, avatar, focus)
- `api.ts` — typed Axios service layer for all backend endpoints

### Gamification
- XP system: 200 (project) / 100 (stretch) / 50 (streak) / 75 (help) / 30 (reflection)
- 5 avatar escalation stages: glance → stare → stare_intense → blade_sharpen → doom_approach
- Screen darkening + shake effect at severity 5

---

## [Unreleased] — Planned

### Near-term (v1.4)
- [ ] Wire `QuizAttempt` DB model to `/quiz/answer` and `/quiz/due` endpoints
- [ ] Wire authentication middleware — replace demo stubs in users.py with real auth
- [ ] Skill graph visualization (D3 force graph or Recharts radar)
- [ ] Projects page — full project brief browser with filters
- [ ] Quiz page — complete quiz-taking UI with spaced repetition queue
- [ ] Archive page — session history timeline, heatmap calendar
- [ ] User onboarding flow — 5-question skill graph seeding UI

### Medium-term
- [ ] All 3 mentor modes fully connected in UI (currently co-builder default)
- [ ] PDF/note ingestion for quiz generation
- [ ] Plugin system scaffold
- [ ] PostgreSQL migration via Alembic

### Long-term
- [ ] Social layer (async peer mentorship, XP for helping others)
- [ ] Public portfolio / archive mode
- [ ] Mobile app (React Native)
- [ ] Browser extension for focus monitoring in any tab
