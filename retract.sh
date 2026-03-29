#!/usr/bin/env bash
# mentorapp - Project Retraction Script
# Removes venv, node_modules and build artifacts — leaves source intact

GREEN='\033[0;32m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BOLD='\033[1m'
NC='\033[0m'

echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${YELLOW}📉 Retracting MentorApp Project${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo ""

# ── Detect what's present ─────────────────────────────────────────────────────
HAS_DEPENDENCIES=false
VENV_DIRS=()

for d in ".venv" "venv"; do
    [ -d "$d" ] && VENV_DIRS+=("$d") && HAS_DEPENDENCIES=true
done

HAS_NODE_MODULES=false
[ -d "frontend/node_modules" ] && HAS_NODE_MODULES=true && HAS_DEPENDENCIES=true

HAS_PYCACHE=false
find . -type d -name "__pycache__" -not -path "*/.venv/*" -not -path "*/venv/*" \
    2>/dev/null | grep -q . && HAS_PYCACHE=true && HAS_DEPENDENCIES=true

HAS_PYTEST_CACHE=false
[ -d ".pytest_cache" ] && HAS_PYTEST_CACHE=true && HAS_DEPENDENCIES=true

HAS_DIST=false
[ -d "frontend/dist" ] && HAS_DIST=true && HAS_DEPENDENCIES=true

# ── Guard: already retracted? ─────────────────────────────────────────────────
if [ "$HAS_DEPENDENCIES" = false ]; then
    echo -e "${YELLOW}⚠️  Project is already RETRACTED${NC}"
    echo ""
    echo "To expand: ./expand.sh"
    exit 0
fi

# ── Show current stats ────────────────────────────────────────────────────────
echo -e "${YELLOW}📊 Current state (EXPANDED):${NC}"
INITIAL_FILES=$(find . -type f -not -path "*/.git/*" 2>/dev/null | wc -l)
echo -e "  Files: ${GREEN}${INITIAL_FILES}${NC}"
echo ""

# ── Show what will be removed ─────────────────────────────────────────────────
echo -e "${YELLOW}📦 About to remove:${NC}"

for vd in "${VENV_DIRS[@]}"; do
    SZ=$(du -sh "$vd" 2>/dev/null | awk '{print $1}')
    echo -e "  • ${vd}/           ${CYAN}${SZ}${NC}"
done

if [ "$HAS_NODE_MODULES" = true ]; then
    SZ=$(du -sh "frontend/node_modules" 2>/dev/null | awk '{print $1}')
    echo -e "  • frontend/node_modules/  ${CYAN}${SZ}${NC}"
fi
[ "$HAS_DIST" = true ]         && echo -e "  • frontend/dist/          build output"
[ "$HAS_PYCACHE" = true ]      && echo -e "  • __pycache__/            compiled .pyc files"
[ "$HAS_PYTEST_CACHE" = true ] && echo -e "  • .pytest_cache/          test cache"
echo ""

# ── Remove venv(s) ────────────────────────────────────────────────────────────
echo -e "${YELLOW}━━━ Python Virtual Environment ━━━${NC}"
for vd in "${VENV_DIRS[@]}"; do
    SZ=$(du -sh "$vd" 2>/dev/null | awk '{print $1}')
    echo "🗑️  Removing ${vd}/ ..."
    rm -rf "$vd"
    echo -e "${GREEN}✓ Removed ${vd}/ ${NC}(was ${SZ})"
done
echo ""

# ── Remove frontend artifacts ─────────────────────────────────────────────────
echo -e "${YELLOW}━━━ Frontend Artifacts ━━━${NC}"

if [ "$HAS_NODE_MODULES" = true ]; then
    SZ=$(du -sh "frontend/node_modules" 2>/dev/null | awk '{print $1}')
    echo "🗑️  Removing frontend/node_modules/ ..."
    rm -rf frontend/node_modules
    echo -e "${GREEN}✓ Removed frontend/node_modules/ ${NC}(was ${SZ})"
fi

if [ "$HAS_DIST" = true ]; then
    echo "🗑️  Removing frontend/dist/ ..."
    rm -rf frontend/dist
    echo -e "${GREEN}✓ Removed frontend/dist/${NC}"
fi
echo ""

# ── Remove Python build artifacts ─────────────────────────────────────────────
echo -e "${YELLOW}━━━ Python Build Artifacts ━━━${NC}"
CLEANED=0

if [ "$HAS_PYCACHE" = true ]; then
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete 2>/dev/null || true
    echo -e "${GREEN}✓ Removed __pycache__ and .pyc files${NC}"
    CLEANED=$((CLEANED+1))
fi

if [ "$HAS_PYTEST_CACHE" = true ]; then
    rm -rf .pytest_cache
    echo -e "${GREEN}✓ Removed .pytest_cache/${NC}"
    CLEANED=$((CLEANED+1))
fi

[ "$CLEANED" -eq 0 ] && echo -e "${YELLOW}–  No Python artifacts found${NC}"
echo ""

# ── Final stats ────────────────────────────────────────────────────────────────
FINAL_FILES=$(find . -type f -not -path "*/.git/*" 2>/dev/null | wc -l)

echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}✅ MentorApp RETRACTED Successfully${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${CYAN}📊 Final state (RETRACTED — source only):${NC}"
echo -e "  Files: ${GREEN}${FINAL_FILES}${NC}  (was ${INITIAL_FILES})"
echo -e "  Removed: ${GREEN}$((INITIAL_FILES - FINAL_FILES))${NC} files"
echo ""
echo "Core preserved:"
echo "  backend/          ← FastAPI app, services, models, routes"
echo "  frontend/src/     ← React/TypeScript source"
echo "  requirements.txt"
echo "  .env              ← your API keys (never deleted)"
echo ""
echo "To expand again: ./expand.sh"
echo ""
