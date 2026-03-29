"""
Behavior Tracker Service
=========================
Adaptive behavioral psychology engine.
Learns how and when the user gets distracted.
Adjusts interventions dynamically based on inferred distraction profile.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from collections import Counter

logger = logging.getLogger(__name__)


@dataclass
class DistractionEvent:
    at_minute: float
    event_type: str          # "mouse_exit" | "tab_switch" | "inactivity" | "keyboard_idle"
    duration_sec: float
    recovered_sec: float     # how long until refocus
    triggered_quiz: bool = False
    triggered_avatar: bool = False


@dataclass
class BehaviorProfile:
    """Inferred distraction profile for a user — updated after each session."""
    user_id: str
    avg_focus_interval_min: float = 15.0
    peak_distraction_minute: float = 20.0   # typical session minute when user drifts
    most_common_trigger: str = "mouse_exit"
    avg_recovery_sec: float = 30.0
    distraction_trend: str = "stable"  # improving | stable | worsening
    recommended_session_len_min: int = 45
    recommended_break_at_min: int = 25
    quiz_effectiveness: float = 0.6     # does quiz help refocus? (0-1)
    avatar_effectiveness: float = 0.7   # does avatar help refocus? (0-1)
    total_sessions_analyzed: int = 0
    events: list = field(default_factory=list)


def analyze_session(
    events: list[DistractionEvent],
    session_duration_min: float,
) -> dict:
    """
    Analyze distraction events from a single session.
    Returns insights and intervention recommendations.
    """
    if not events:
        return {
            "focus_score": 1.0,
            "distraction_count": 0,
            "avg_focus_interval_min": session_duration_min,
            "peak_distraction_minute": None,
            "dominant_trigger": None,
            "recommendations": ["Excellent focus — no interventions needed."],
        }

    distraction_minutes = [e.at_minute for e in events]
    intervals = _calculate_intervals(distraction_minutes, session_duration_min)
    avg_interval = sum(intervals) / len(intervals) if intervals else session_duration_min

    # Focus score: time focused / total time
    total_lost_sec = sum(e.duration_sec for e in events)
    focus_score = max(0.0, 1.0 - (total_lost_sec / (session_duration_min * 60)))

    trigger_counts = Counter(e.event_type for e in events)
    dominant_trigger = trigger_counts.most_common(1)[0][0] if trigger_counts else "unknown"

    # Identify peak distraction minute
    peak = distraction_minutes[len(distraction_minutes) // 2] if distraction_minutes else None

    recommendations = _generate_recommendations(
        avg_interval_min=avg_interval,
        dominant_trigger=dominant_trigger,
        focus_score=focus_score,
        events=events,
    )

    return {
        "focus_score": round(focus_score, 3),
        "distraction_count": len(events),
        "avg_focus_interval_min": round(avg_interval, 1),
        "peak_distraction_minute": round(peak, 1) if peak else None,
        "dominant_trigger": dominant_trigger,
        "trigger_distribution": dict(trigger_counts),
        "recommendations": recommendations,
    }


def update_profile(
    profile: BehaviorProfile,
    session_analysis: dict,
    session_events: list[DistractionEvent],
) -> BehaviorProfile:
    """
    Update the user's persistent behavior profile with new session data.
    Uses exponential moving average for smoothing.
    """
    alpha = 0.3  # EMA smoothing factor

    new_interval = session_analysis.get("avg_focus_interval_min", profile.avg_focus_interval_min)
    profile.avg_focus_interval_min = (
        (1 - alpha) * profile.avg_focus_interval_min + alpha * new_interval
    )

    if session_analysis.get("dominant_trigger"):
        profile.most_common_trigger = session_analysis["dominant_trigger"]

    if session_analysis.get("peak_distraction_minute"):
        profile.peak_distraction_minute = (
            (1 - alpha) * profile.peak_distraction_minute
            + alpha * session_analysis["peak_distraction_minute"]
        )

    # Trend detection
    focus = session_analysis.get("focus_score", 0.5)
    if focus > 0.75:
        profile.distraction_trend = "improving"
    elif focus < 0.4:
        profile.distraction_trend = "worsening"
    else:
        profile.distraction_trend = "stable"

    # Adjust recommended session length
    profile.recommended_session_len_min = max(
        20, min(90, int(profile.avg_focus_interval_min * 3))
    )
    profile.recommended_break_at_min = max(
        15, int(profile.avg_focus_interval_min * 1.5)
    )

    profile.total_sessions_analyzed += 1
    return profile


def get_avatar_reaction(
    consecutive_distractions: int,
    distraction_type: str,
    profile: Optional[BehaviorProfile] = None,
) -> dict:
    """
    Determine the avatar's reaction to a distraction event.
    Returns animation name, message, and severity.
    """
    # Escalating response tiers
    if consecutive_distractions == 0:
        return {
            "animation": "glance",
            "severity": 1,
            "message": "...",
            "sound": "none",
        }
    elif consecutive_distractions == 1:
        return {
            "animation": "stare",
            "severity": 2,
            "message": "I see you.",
            "sound": "subtle_ding",
        }
    elif consecutive_distractions == 2:
        return {
            "animation": "stare_intense",
            "severity": 3,
            "message": "Really?",
            "sound": "low_rumble",
        }
    elif consecutive_distractions == 3:
        return {
            "animation": "blade_sharpen",
            "severity": 4,
            "message": "You should be working.",
            "sound": "metal_scrape",
        }
    elif consecutive_distractions >= 4:
        return {
            "animation": "doom_approach",
            "severity": 5,
            "message": "THE ONLY THING THEY FEAR... IS FOCUS.",
            "sound": "doom_ost_sting",
            "screen_effect": "darken_shake",
        }
    return {"animation": "idle", "severity": 0, "message": "", "sound": "none"}


def _calculate_intervals(distraction_minutes: list[float], total_min: float) -> list[float]:
    """Calculate focus intervals between distraction events."""
    if not distraction_minutes:
        return [total_min]
    points = [0.0] + sorted(distraction_minutes) + [total_min]
    return [points[i + 1] - points[i] for i in range(len(points) - 1)]


def _generate_recommendations(
    avg_interval_min: float,
    dominant_trigger: str,
    focus_score: float,
    events: list[DistractionEvent],
) -> list[str]:
    recs = []
    if avg_interval_min < 10:
        recs.append("Break every 8 minutes intentionally — distraction pattern is very frequent.")
    elif avg_interval_min < 20:
        recs.append(f"Try a Pomodoro timer: {int(avg_interval_min * 1.5)} min focus, 5 min break.")

    if dominant_trigger == "mouse_exit":
        recs.append("Keep browser tabs to minimum — mouse exits suggest tab-switching urge.")
    elif dominant_trigger == "inactivity":
        recs.append("Set a micro-goal every 5 minutes to avoid mental drift.")
    elif dominant_trigger == "tab_switch":
        recs.append("Block distracting sites during sessions using a browser extension.")

    if focus_score < 0.5:
        recs.append("Consider a shorter session: 25 minutes focused beats 60 minutes distracted.")
    elif focus_score > 0.85:
        recs.append("Excellent session — try a stretch project next time to match your capacity.")

    if not recs:
        recs.append("Solid focus. Maintain this rhythm.")

    return recs
