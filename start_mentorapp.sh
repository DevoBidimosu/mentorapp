#!/usr/bin/env bash
# start_mentorapp.sh — firefox (left 3/4) | backend terminal (top-right 1/4) | frontend terminal (bottom-right 1/4)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Find whichever venv exists
if [ -f "$SCRIPT_DIR/.venv/bin/activate" ]; then
    ACTIVATE="source $SCRIPT_DIR/.venv/bin/activate"
elif [ -f "$SCRIPT_DIR/venv/bin/activate" ]; then
    ACTIVATE="source $SCRIPT_DIR/venv/bin/activate"
else
    echo "✗ No venv found. Run ./expand.sh first."
    exit 1
fi

if ! command -v wmctrl &>/dev/null; then
    echo "◆ Installing wmctrl..."
    sudo apt-get install -y wmctrl -qq
fi

# Screen size
SCREEN_W=$(xdpyinfo 2>/dev/null | awk '/dimensions/{print $2}' | cut -dx -f1)
SCREEN_H=$(xdpyinfo 2>/dev/null | awk '/dimensions/{print $2}' | cut -dx -f2)
SCREEN_W=${SCREEN_W:-1920}
SCREEN_H=${SCREEN_H:-1080}

# Layout math
MAIN_W=$(( SCREEN_W * 3 / 4 ))  # left 3/4  → browser
QTR_W=$(( SCREEN_W / 4 ))        # right 1/4 → terminals
HALF_H=$(( SCREEN_H / 2 ))       # top/bottom split for terminals

echo "◆ Starting MentorApp...  (${SCREEN_W}x${SCREEN_H})"
echo "  Firefox  → left 3/4      (0,0  ${MAIN_W}x${SCREEN_H})"
echo "  Backend  → top-right 1/4 (${MAIN_W},0  ${QTR_W}x${HALF_H})"
echo "  Frontend → bot-right 1/4 (${MAIN_W},${HALF_H}  ${QTR_W}x${HALF_H})"

# ── 1. Backend ─────────────────────────────────────────────────────────────────
gnome-terminal \
    --title="mentorapp — Backend" \
    -- bash --login -c "$ACTIVATE && cd $SCRIPT_DIR && uvicorn backend.main:app --reload --port 8000; exec bash" &

sleep 1.0

# ── 2. Frontend ────────────────────────────────────────────────────────────────
gnome-terminal \
    --title="mentorapp — Frontend" \
    -- bash --login -c "cd $SCRIPT_DIR/frontend && npm run dev; exec bash" &

sleep 1.5

# ── 3. Firefox ─────────────────────────────────────────────────────────────────
if command -v firefox &>/dev/null; then
    firefox "http://localhost:5173" &
else
    xdg-open "http://localhost:5173" &
fi

sleep 2.0

# ── 4. Position windows ────────────────────────────────────────────────────────
wmctrl -r "mentorapp — Backend"  -b remove,maximized_vert,maximized_horz
wmctrl -r "mentorapp — Backend"  -e 0,$MAIN_W,0,$QTR_W,$HALF_H

wmctrl -r "mentorapp — Frontend" -b remove,maximized_vert,maximized_horz
wmctrl -r "mentorapp — Frontend" -e 0,$MAIN_W,$HALF_H,$QTR_W,$HALF_H

wmctrl -r "Mozilla Firefox"      -b remove,maximized_vert,maximized_horz
wmctrl -r "Mozilla Firefox"      -e 0,0,0,$MAIN_W,$SCREEN_H

echo "  Done. App → http://localhost:5173"
