"""
USER STORY / TASK MAPPING
- Generate coaching feedback from comparison results

OVERVIEW
This module converts comparison results into actionable human-readable
coaching feedback messages.

Design decisions:
- Uses ABSOLUTE DEGREE THRESHOLDS for angles instead of percentage-based.
- Uses a DISTANCE THRESHOLD for wrist position in normalized image coords.
- Compares shooting-side and non-shooting-side knees INDEPENDENTLY.
- Includes FOOT ORIENTATION feedback.
- Messages are phrased as COACHING CUES.

Two output modes:
- generate_feedback(): returns List[str] — backward compatible, all messages
- generate_feedback_structured(): returns List[dict] with phase, category,
  deviation magnitude, and message — used for prioritization
- prioritize_feedback(): picks the single most important item per phase
  (max 3 items total) for real-time TTS delivery
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

KEYFRAMES = ("set_point", "release_point", "follow_through")

KEYFRAME_LABELS = {
    "set_point": "set point",
    "release_point": "release",
    "follow_through": "follow-through",
}

# ── Thresholds (absolute values) ────────────────────────────────────

ELBOW_THRESHOLD_DEG = 10.0
KNEE_THRESHOLD_DEG = 12.0
WRIST_DISTANCE_THRESHOLD = 0.04
FOOT_THRESHOLD_DEG = 10.0

# ── Category weights for priority ranking ───────────────────────────
# When two items in the same phase have similar deviations, the weight
# breaks the tie. Elbow mechanics matter most for shot accuracy,
# knee drive for power, wrist for release angle, foot least critical.

CATEGORY_WEIGHTS = {
    "elbow": 4.0,
    "shooting_knee": 3.0,
    "non_shooting_knee": 2.5,
    "wrist": 2.0,
    "shooting_foot": 1.0,
    "non_shooting_foot": 1.0,
}


# ── Structured feedback item ────────────────────────────────────────

def _make_item(
    phase: str,
    category: str,
    deviation: float,
    threshold: float,
    message: str,
) -> Dict[str, Any]:
    """
    Build a structured feedback item.

    The priority_score normalizes deviation by threshold and multiplies
    by category weight, so a 30deg elbow deviation (3x threshold, weight 4)
    ranks higher than a 15deg knee deviation (1.25x threshold, weight 3).
    """
    weight = CATEGORY_WEIGHTS.get(category, 1.0)
    normalized = deviation / threshold if threshold > 0 else 0.0
    return {
        "phase": phase,
        "category": category,
        "deviation": round(deviation, 1),
        "threshold": threshold,
        "priority_score": round(normalized * weight, 2),
        "message": message,
    }


# ── Public API ──────────────────────────────────────────────────────

def generate_feedback(comparison_result: Dict[str, Any]) -> List[str]:
    """
    Generate coaching feedback from a comparison result.

    Returns a list of human-readable feedback strings.
    Empty list means the shot matched the baseline well.
    """
    items = generate_feedback_structured(comparison_result)
    return [item["message"] for item in items]


def generate_feedback_structured(comparison_result: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Generate structured coaching feedback from a comparison result.

    Each item contains:
    - phase: "set point", "release", or "follow-through"
    - category: "elbow", "shooting_knee", etc.
    - deviation: absolute deviation value
    - threshold: the threshold that was exceeded
    - priority_score: weighted score for ranking
    - message: human-readable coaching cue
    """
    items: List[Dict[str, Any]] = []

    comparison = comparison_result.get("comparison", {})
    metadata = comparison_result.get("metadata", {})
    shooting_side = metadata.get("shooting_side", "right")

    for keyframe_name in KEYFRAMES:
        keyframe_data = comparison.get(keyframe_name, {})
        phase = KEYFRAME_LABELS.get(keyframe_name, keyframe_name)

        _check_elbow(keyframe_data, phase, shooting_side, items)
        _check_knees(keyframe_data, phase, shooting_side, items)
        _check_wrist(keyframe_data, phase, shooting_side, items)
        _check_feet(keyframe_data, phase, shooting_side, items)

    return items


def prioritize_feedback(
    structured_items: List[Dict[str, Any]],
    max_per_phase: int = 1,
) -> List[Dict[str, Any]]:
    """
    Pick the most important feedback items for real-time TTS.

    Selects the highest-priority item per phase (by priority_score),
    returning at most max_per_phase items per phase (default 1).
    Result is ordered: set point -> release -> follow-through.

    Returns at most 3 items total (one per phase).
    """
    phase_order = ["set point", "release", "follow-through"]

    # Group by phase
    by_phase: Dict[str, List[Dict[str, Any]]] = {}
    for item in structured_items:
        phase = item.get("phase", "")
        by_phase.setdefault(phase, []).append(item)

    result: List[Dict[str, Any]] = []

    for phase in phase_order:
        phase_items = by_phase.get(phase, [])
        if not phase_items:
            continue

        sorted_items = sorted(
            phase_items,
            key=lambda x: x.get("priority_score", 0),
            reverse=True,
        )
        result.extend(sorted_items[:max_per_phase])

    return result


# ── Elbow ───────────────────────────────────────────────────────────

def _check_elbow(
    keyframe_data: Dict[str, Any],
    phase: str,
    shooting_side: str,
    items: List[Dict[str, Any]],
) -> None:
    elbow = keyframe_data.get("shooting_arm_elbow", {})
    delta = elbow.get("delta")
    abs_delta = elbow.get("abs_delta")

    if not _is_number(abs_delta) or abs_delta < ELBOW_THRESHOLD_DEG:
        return

    if delta > 0:
        msg = (
            f"At {phase}, tuck your elbow in. {abs_delta:.0f}° too wide."
        )
    else:
        msg = (
            f"At {phase}, extend your elbow more. {abs_delta:.0f}° too tight."
        )

    items.append(_make_item(phase, "elbow", abs_delta, ELBOW_THRESHOLD_DEG, msg))


# ── Knees ───────────────────────────────────────────────────────────

def _check_knees(
    keyframe_data: Dict[str, Any],
    phase: str,
    shooting_side: str,
    items: List[Dict[str, Any]],
) -> None:
    non_shooting_side = "left" if shooting_side == "right" else "right"

    for key, label, category in [
        ("shooting_knee", f"{shooting_side} knee", "shooting_knee"),
        ("non_shooting_knee", f"{non_shooting_side} knee", "non_shooting_knee"),
    ]:
        knee = keyframe_data.get(key, {})
        delta = knee.get("delta")
        abs_delta = knee.get("abs_delta")

        if not _is_number(abs_delta) or abs_delta < KNEE_THRESHOLD_DEG:
            continue

        if delta < 0:
            msg = (
                f"At {phase}, drive up more. {label} {abs_delta:.0f}° too bent."
            )
        else:
            msg = (
                f"At {phase}, bend your {label} more. {abs_delta:.0f}° too straight."
            )

        items.append(_make_item(phase, category, abs_delta, KNEE_THRESHOLD_DEG, msg))


# ── Wrist position ──────────────────────────────────────────────────

def _check_wrist(
    keyframe_data: Dict[str, Any],
    phase: str,
    shooting_side: str,
    items: List[Dict[str, Any]],
) -> None:
    wrist = keyframe_data.get("shooting_wrist_position", {})
    mode = wrist.get("mode", "relative")
    delta = wrist.get("delta", {})
    distance = wrist.get("distance")

    if not _is_number(distance) or distance < WRIST_DISTANCE_THRESHOLD:
        return

    if mode == "relative":
        dx = delta.get("dx")
        dy = delta.get("dy")
    else:
        dx = delta.get("x")
        dy = delta.get("y")

    if not _is_number(dx) or not _is_number(dy):
        return

    if abs(dx) >= abs(dy):
        if dx > 0:
            msg = (
                f"At {phase}, center the ball. Hand too far right."
            )
        else:
            msg = (
                f"At {phase}, center the ball. Hand too far left."
            )
    else:
        if dy > 0:
            msg = (
                f"At {phase}, bring the ball up higher."
            )
        else:
            msg = (
                f"At {phase}, start the ball lower."
            )

    items.append(_make_item(phase, "wrist", float(distance), WRIST_DISTANCE_THRESHOLD, msg))


# ── Foot orientation ────────────────────────────────────────────────

def _check_feet(
    keyframe_data: Dict[str, Any],
    phase: str,
    shooting_side: str,
    items: List[Dict[str, Any]],
) -> None:
    non_shooting_side = "left" if shooting_side == "right" else "right"

    for key, label, category in [
        ("shooting_foot", f"{shooting_side} foot", "shooting_foot"),
        ("non_shooting_foot", f"{non_shooting_side} foot", "non_shooting_foot"),
    ]:
        foot = keyframe_data.get(key, {})
        delta = foot.get("delta")
        abs_delta = foot.get("abs_delta")

        if not _is_number(abs_delta) or abs_delta < FOOT_THRESHOLD_DEG:
            continue

        if delta > 0:
            msg = (
                f"At {phase}, square up your {label}. {abs_delta:.0f}° too far out."
            )
        else:
            msg = (
                f"At {phase}, open your {label} slightly. {abs_delta:.0f}° too far in."
            )

        items.append(_make_item(phase, category, abs_delta, FOOT_THRESHOLD_DEG, msg))


# ── Helpers ─────────────────────────────────────────────────────────

def _is_number(value) -> bool:
    try:
        if value is None:
            return False
        v = float(value)
        import math
        return not math.isnan(v)
    except Exception:
        return False