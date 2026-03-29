#!/usr/bin/env bash
# mentorapp - Project Expansion Script
# Creates venv, installs Python deps, installs frontend npm deps

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BOLD='\033[1m'
NC='\033[0m'

echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${YELLOW}🚀 Expanding MentorApp Project${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo ""

# ── Guard: already expanded? ──────────────────────────────────────────────────
ALREADY_EXPANDED=false
VENV_DIR=""

if [ -d ".venv" ]; then
    ALREADY_EXPANDED=true
    VENV_DIR=".venv"
elif [ -d "venv" ]; then
    ALREADY_EXPANDED=true
    VENV_DIR="venv"
fi

if [ "$ALREADY_EXPANDED" = true ] && [ -d "frontend/node_modules" ]; then
    echo -e "${YELLOW}⚠️  Project is already EXPANDED${NC}"
    echo ""
    echo "Virtual environment: ${VENV_DIR}/"
    echo "Frontend node_modules: frontend/node_modules/"
    echo ""
    echo "Next steps:"
    echo "  1. Run:  ./start_mentorapp.sh"
    echo "  Or manually:"
    echo "     source ${VENV_DIR}/bin/activate"
    echo "     uvicorn backend.main:app --reload --port 8000"
    echo "     cd frontend && npm run dev"
    echo ""
    echo "To retract: ./retract.sh"
    exit 0
fi

# ── Sanity checks ─────────────────────────────────────────────────────────────
if [ ! -f "requirements.txt" ]; then
    echo -e "${RED}✗ requirements.txt not found. Are you in the mentorapp_v3/ root?${NC}"
    exit 1
fi
if [ ! -d "backend" ]; then
    echo -e "${RED}✗ backend/ directory not found. Are you in the mentorapp_v3/ root?${NC}"
    exit 1
fi
if [ ! -d "frontend" ]; then
    echo -e "${RED}✗ frontend/ directory not found. Are you in the mentorapp_v3/ root?${NC}"
    exit 1
fi

# ── Python venv ───────────────────────────────────────────────────────────────
echo -e "${YELLOW}━━━ Python Virtual Environment ━━━${NC}"

if [ -z "$VENV_DIR" ]; then
    echo "📦 Creating virtual environment (.venv)..."
    python3 -m venv .venv
    VENV_DIR=".venv"
fi

echo "📦 Activating..."
source "$VENV_DIR/bin/activate"

echo "📦 Upgrading pip..."
pip install --upgrade pip -q

echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

echo -e "${GREEN}✓ Python dependencies installed${NC}"
echo ""

# ── Verify key Python packages ────────────────────────────────────────────────
echo -e "${YELLOW}━━━ Verifying Python Packages ━━━${NC}"

PKGS=(
    "fastapi|fastapi|API framework"
    "uvicorn|uvicorn|ASGI server"
    "sqlalchemy|sqlalchemy|ORM"
    "httpx|httpx|Async HTTP client"
    "pydantic|pydantic|Data validation"
)

for entry in "${PKGS[@]}"; do
    IMP="${entry%%|*}"; REST="${entry#*|}"; PKG="${REST%%|*}"; DESC="${REST#*|}"
    if python -c "import ${IMP}" 2>/dev/null; then
        echo -e "  ${GREEN}✓${NC} ${PKG} — ${DESC}"
    else
        echo -e "  ${RED}✗${NC} ${PKG} — MISSING"
    fi
done
echo ""

# ── Frontend npm ──────────────────────────────────────────────────────────────
echo -e "${YELLOW}━━━ Frontend (npm) ━━━${NC}"

if ! command -v node &>/dev/null; then
    echo -e "${RED}✗ node not found. Install Node.js first: https://nodejs.org${NC}"
    exit 1
fi
if ! command -v npm &>/dev/null; then
    echo -e "${RED}✗ npm not found.${NC}"
    exit 1
fi

echo "📦 Installing frontend dependencies (npm install)..."
cd frontend
npm install
cd ..

echo -e "${GREEN}✓ Frontend dependencies installed${NC}"
echo ""

# ── Verify vite is available ──────────────────────────────────────────────────
if [ -f "frontend/node_modules/.bin/vite" ]; then
    echo -e "  ${GREEN}✓${NC} vite — found in node_modules/.bin"
else
    echo -e "  ${RED}✗${NC} vite — not found, something went wrong with npm install"
fi
echo ""

# ── .env check ────────────────────────────────────────────────────────────────
echo -e "${YELLOW}━━━ Environment Config ━━━${NC}"
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "  ${CYAN}ℹ${NC}  Created .env from .env.example — add your GROQ_API_KEY"
    else
        echo -e "  ${YELLOW}–${NC}  No .env found — create one with GROQ_API_KEY=gsk_..."
    fi
else
    if grep -q "GROQ_API_KEY=gsk_" .env 2>/dev/null; then
        echo -e "  ${GREEN}✓${NC} .env found with GROQ_API_KEY set"
    else
        echo -e "  ${YELLOW}⚠${NC}  .env found but GROQ_API_KEY may not be set"
    fi
fi
echo ""

echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✅ MentorApp EXPANDED Successfully${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo ""
echo "Next steps:"
echo "  1. Launch everything:  ./start_mentorapp.sh"
echo "  Or manually:"
echo "     source ${VENV_DIR}/bin/activate"
echo "     uvicorn backend.main:app --reload --port 8000"
echo "     cd frontend && npm run dev"
echo "  2. Open browser:       http://localhost:5173"
echo ""
echo "To retract: ./retract.sh"
echo ""
