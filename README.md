# MentorApp · v1.3

**Maker Maker Mentor + Gamified Productivity — unified.**

A floating avatar watches you work. If you get distracted, it escalates from a glance to sharpening a blade. Between sessions, an AI mentor (powered by free Groq AI) generates projects calibrated to your skill gaps, quizzes you on what you studied, and archives your growth.

No paid API keys required. Groq is free.

---

## What it does

| Feature | Description |
|---|---|
| **Floating Avatar** | Lives on screen. Tracks your mouse. Gets threatening when you get distracted. |
| **3-Mode Mentor** | Explainer (concepts first), Challenger (Socratic), Co-builder (pair programming) |
| **Project Generator** | Generates 3 project briefs tailored to your skill graph: consolidate / match / stretch |
| **Quiz Engine** | AI generates quizzes from your own notes/material. Spaced repetition scheduling. |
| **Behavior Tracker** | Learns when you get distracted. Adapts interventions. Uses EMA smoothing. |
| **Skill Graph** | Living map of what you know, what you're building toward, your gaps. |
| **Gamified Archive** | XP, badges, streaks, session history, artifact vault. |

---



> **v1.3 Status:** Backend API surface fully aligned with frontend `api.ts`.
> All 13 previously-missing endpoints now implemented. No more silent 404s from the frontend.
> See [CHANGELOG.md](CHANGELOG.md) for the full bug history.

## Quick Start

### 1. Backend

```bash
# Clone and enter project
git clone https://github.com/yourname/mentorapp
cd mentorapp

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — add your GROQ_API_KEY (free at https://console.groq.com)

# Run the backend
uvicorn backend.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### 3. Get a free Groq API key

1. Go to [https://console.groq.com](https://console.groq.com)
2. Sign up (no credit card required)
3. Create an API key
4. Add to `.env`: `GROQ_API_KEY=gsk_your_key_here`

That's it. Free tier: 14,400 requests/day. More than enough for development.

---

## AI Provider Configuration

MentorApp uses a **priority-based AI router**. Configure in `.env`:

```env
# Primary (free, recommended)
GROQ_API_KEY=gsk_...
GROQ_MODEL=llama-3.3-70b-versatile

# Fallback (free models available)
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=meta-llama/llama-3.3-70b-instruct:free

# Local / offline (Ollama)
LOCAL_AI_BASE_URL=http://localhost:11434/v1
LOCAL_AI_MODEL=llama3.2

# Priority order (tries left-to-right, skips unconfigured)
AI_PROVIDER_PRIORITY=["groq","openrouter","local"]
```

**If no key is set:** The app runs in mock mode. Mentor gives canned responses.
Projects and quizzes return realistic demo data. Full UI still works.

---

## Project Structure

```
mentorapp/
├── backend/
│   ├── main.py                    # FastAPI app entry point
│   ├── config.py                  # All settings (env vars + defaults)
│   ├── api/
│   │   └── routes/
│   │       ├── mentor.py          # POST /api/mentor/chat
│   │       ├── projects.py        # GET/POST /api/projects
│   │       ├── sessions.py        # Session lifecycle
│   │       ├── quiz.py            # POST /api/quiz/generate
│   │       ├── skills.py          # CRUD skill nodes
│   │       ├── users.py           # User profile
│   │       ├── character.py       # Character stage
│   │       └── gamification.py    # XP, badges, stats
│   ├── models/
│   │   ├── user.py                # User SQLAlchemy model
│   │   ├── skill_graph.py         # SkillNode model
│   │   └── session.py             # Session, Project, QuizQuestion models
│   ├── services/
│   │   ├── ai_router.py           # ← AI provider router (Groq/OpenRouter/Local)
│   │   ├── mentor_engine.py       # 3-mode mentor (Explainer/Challenger/Co-builder)
│   │   ├── project_generator.py   # Calibrated project brief generation
│   │   ├── quiz_generator.py      # Quiz gen + spaced repetition scheduler
│   │   ├── behavior_tracker.py    # Distraction pattern analysis + avatar reactions
│   │   ├── gamification_service.py# XP, levels, badges, streaks
│   │   └── skill_service.py       # Skill graph management
│   └── database/
│       └── db.py                  # Async SQLAlchemy engine + session factory
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx                # Root component + routing
│   │   ├── main.tsx               # React entry point
│   │   ├── components/
│   │   │   ├── Avatar/Avatar.tsx  # Floating character — eye tracking + animations
│   │   │   ├── Dashboard/         # Session overview + XP display
│   │   │   └── Mentor/MentorChat.tsx  # Chat UI + mode switcher
│   │   ├── hooks/
│   │   │   └── useFocusMonitor.ts # Mouse boundary + tab + keyboard idle detection
│   │   ├── store/
│   │   │   └── useStore.ts        # Zustand global state
│   │   ├── services/
│   │   │   └── api.ts             # Typed Axios service layer
│   │   └── styles/
│   │       └── globals.css        # CSS variables + design system
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
│
├── tests/
│   ├── conftest.py                # Shared fixtures
│   ├── backend/
│   │   └── test_mentorapp.py      # Full backend test suite
│   └── frontend/
│       └── mentorapp.test.ts      # Frontend hook + store tests
│
├── docs/                          # Extended documentation
├── .env.example                   # All env vars documented
├── requirements.txt               # Python dependencies
├── pytest.ini                     # Test configuration
├── CHANGELOG.md                   # Version history
└── DEVLOG.md                      # Decision log
```

---

## Architecture

```
                    ┌─────────────────┐
                    │   USER PROFILE  │
                    │  skill graph    │
                    │  focus history  │
                    └────────┬────────┘
                             │
              ┌──────────────▼──────────────┐
              │        AI ROUTER            │
              │  Groq → OpenRouter → Local  │
              └──────┬───────────┬──────────┘
                     │           │
          ┌──────────▼──┐   ┌───▼──────────┐
          │   MENTOR    │   │   PROJECT    │
          │   ENGINE    │   │  GENERATOR  │
          │ 3 modes     │   │  3 tiers    │
          └──────────┬──┘   └───┬──────────┘
                     │          │
              ┌──────▼──────────▼──────┐
              │    GAMIFIED ARCHIVE    │
              │  XP · badges · skills  │
              └────────────┬───────────┘
                           │
              ┌────────────▼───────────┐
              │   BEHAVIOR TRACKER    │
              │  distraction patterns  │
              │  avatar escalation     │
              └───────────────────────┘
```

### The Fusion Loop (what makes it different)

```
BUILD something → ARCHIVE it → SKILL GRAPH updates
      ↑                                  ↓
NEXT PROJECT ← GENERATOR reads ← GAP ANALYSIS
```

Every output feeds the next input. The archive is the engine's memory.

---

## Running Tests

```bash
# Backend tests
pytest tests/backend/ -v

# Frontend tests
cd frontend && npm test

# Full test run
pytest && cd frontend && npm test
```

---

## Mentor Modes

| Mode | Style | Best for |
|---|---|---|
| **Explainer** | Breaks down concepts before code. Analogies. Mini-examples. | Starting something new |
| **Challenger** | Socratic. Never gives answers. Pushes you to reason it out. | When you can figure it out but are being lazy |
| **Co-builder** | Pair programming. You drive, it navigates. Specific feedback. | Active building sessions |

Switch modes at any point during a session. The mentor auto-suggests switching based on signals (frustration → Explainer, flow state → quiet).

---

## Avatar Escalation System

Consecutive distractions trigger increasingly dramatic reactions:

| Distractions | Animation | Message |
|---|---|---|
| 0 | glance | `...` |
| 1 | stare | `I see you.` |
| 2 | stare_intense | `Really?` |
| 3 | blade_sharpen | `You should be working.` |
| 4+ | doom_approach | `THE ONLY THING THEY FEAR... IS FOCUS.` + screen darkens + shake |

---

## XP System

| Action | XP |
|---|---|
| Complete a project | 200 |
| Hit a stretch constraint | +100 |
| Return after 7-day gap | +50 |
| Help another user | +75 |
| Write post-session reflection | +30 |

---

## Contributing

This is open source. PRs welcome.

Areas that need work:
- Projects page (full UI)
- Quiz page (full quiz-taking flow)
- Archive page (history + heatmap)
- Skill graph visualization
- PDF/note ingestion for quiz generation
- Plugin system

---

## License

MIT — do whatever you want with it.
