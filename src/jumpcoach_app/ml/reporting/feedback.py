"""
USER STORY / TASK MAPPING
- Generate coaching feedback from comparison results

OVERVIEW
This module converts comparison results into actionable human-readable
coaching feedback messages.

Design decisions:
- Uses ABSOLUTE DEGREE THRESHOLDS for angles instead of percentage-based.
  A 10° elbow deviation is meaningful whether the baseline was 40° or 160°.
  The old 15% threshold was too sensitive for small angles and too lenient
  for large ones.
- Uses a DISTANCE THRESHOLD for wrist position in normalized image
  coordinates (relative to shoulder).
- Compares shooting-side and non-shooting-side knees INDEPENDENTLY so a
  one-sided issue isn't masked by averaging.
- Includes FOOT ORIENTATION feedback (already computed but previously
  never surfaced).
- Messages are phrased as COACHING CUES — telling the player what to
  adjust, not just what's wrong.
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

KEYFRAMES = ("set_point", "release_point", "follow_through")

# Human-readable names for log/feedback clarity
KEYFRAME_LABELS = {
    "set_point": "set point",
    "release_point": "release",
    "follow_through": "follow-through",
}

# ── Thresholds (absolute values) ────────────────────────────────────
# These are fixed biomechanical thresholds in degrees / normalized units.
# A coach would notice these deviations in real life.

ELBOW_THRESHOLD_DEG = 10.0  # shooting-arm elbow flexion
KNEE_THRESHOLD_DEG = 12.0  # knee flexion (per leg)
WRIST_DISTANCE_THRESHOLD = (
    0.04  # wrist-to-shoulder relative offset (normalized image coords)
)
FOOT_THRESHOLD_DEG = 10.0  # foot orientation


def generate_feedback(comparison_result: Dict[str, Any]) -> List[str]:
    """
    Generate coaching feedback from a comparison result.

    Returns a list of human-readable feedback strings.
    Empty list means the shot matched the baseline well.
    """
    feedback_messages: List[str] = []

    comparison = comparison_result.get("comparison", {})
    metadata = comparison_result.get("metadata", {})
    shooting_side = metadata.get("shooting_side", "right")

    for keyframe_name in KEYFRAMES:
        keyframe_data = comparison.get(keyframe_name, {})
        phase = KEYFRAME_LABELS.get(keyframe_name, keyframe_name)

        # ── Shooting-arm elbow ──────────────────────────────────────
        _check_elbow(keyframe_data, phase, shooting_side, feedback_messages)

        # ── Knees (both legs independently) ─────────────────────────
        _check_knees(keyframe_data, phase, shooting_side, feedback_messages)

        # ── Wrist position ──────────────────────────────────────────
        _check_wrist(keyframe_data, phase, shooting_side, feedback_messages)

        # ── Foot orientation ────────────────────────────────────────
        _check_feet(keyframe_data, phase, shooting_side, feedback_messages)

    return feedback_messages


# ── Elbow ───────────────────────────────────────────────────────────


def _check_elbow(
    keyframe_data: Dict[str, Any],
    phase: str,
    shooting_side: str,
    messages: List[str],
) -> None:
    elbow = keyframe_data.get("shooting_arm_elbow", {})
    delta = elbow.get("delta")
    abs_delta = elbow.get("abs_delta")

    if not _is_number(abs_delta) or abs_delta < ELBOW_THRESHOLD_DEG:
        return

    if delta > 0:
        messages.append(
            f"At {phase}, your shooting elbow is too flared out "
            f"({abs_delta:.0f}° wider than your baseline). "
            f"Try to keep your elbow tucked closer to your body."
        )
    else:
        messages.append(
            f"At {phase}, your shooting elbow is too tight "
            f"({abs_delta:.0f}° more closed than your baseline). "
            f"Give your elbow more room to extend."
        )


# ── Knees ───────────────────────────────────────────────────────────


def _check_knees(
    keyframe_data: Dict[str, Any],
    phase: str,
    shooting_side: str,
    messages: List[str],
) -> None:
    non_shooting_side = "left" if shooting_side == "right" else "right"

    for key, label in [
        ("shooting_knee", f"{shooting_side} knee"),
        ("non_shooting_knee", f"{non_shooting_side} knee"),
    ]:
        knee = keyframe_data.get(key, {})
        delta = knee.get("delta")
        abs_delta = knee.get("abs_delta")

        if not _is_number(abs_delta) or abs_delta < KNEE_THRESHOLD_DEG:
            continue

        if delta < 0:
            messages.append(
                f"At {phase}, your {label} is too bent "
                f"({abs_delta:.0f}° more flexed than your baseline). "
                f"Try to drive up more through your legs."
            )
        else:
            messages.append(
                f"At {phase}, your {label} is too straight "
                f"({abs_delta:.0f}° more extended than your baseline). "
                f"Use more knee bend to generate power."
            )


# ── Wrist position ──────────────────────────────────────────────────


def _check_wrist(
    keyframe_data: Dict[str, Any],
    phase: str,
    shooting_side: str,
    messages: List[str],
) -> None:
    wrist = keyframe_data.get("shooting_wrist_position", {})
    mode = wrist.get("mode", "relative")
    delta = wrist.get("delta", {})
    distance = wrist.get("distance")

    if not _is_number(distance) or distance < WRIST_DISTANCE_THRESHOLD:
        return

    # Determine the dominant direction of deviation
    if mode == "relative":
        dx = delta.get("dx")
        dy = delta.get("dy")
    else:
        dx = delta.get("x")
        dy = delta.get("y")

    if not _is_number(dx) or not _is_number(dy):
        return

    # Only report the larger axis to keep feedback focused
    if abs(dx) >= abs(dy):
        if dx > 0:
            messages.append(
                f"At {phase}, your shooting hand is shifted too far "
                f"to the right relative to your shoulder. "
                f"Center the ball more over your shooting shoulder."
            )
        else:
            messages.append(
                f"At {phase}, your shooting hand is shifted too far "
                f"to the left relative to your shoulder. "
                f"Center the ball more over your shooting shoulder."
            )
    else:
        if dy > 0:
            # In image coords, positive dy = lower position
            messages.append(
                f"At {phase}, your shooting hand is too low "
                f"relative to your shoulder compared to your baseline. "
                f"Bring the ball up higher in your shot pocket."
            )
        else:
            messages.append(
                f"At {phase}, your shooting hand is too high "
                f"relative to your shoulder compared to your baseline. "
                f"Start the ball a bit lower in your shot pocket."
            )


# ── Foot orientation ────────────────────────────────────────────────


def _check_feet(
    keyframe_data: Dict[str, Any],
    phase: str,
    shooting_side: str,
    messages: List[str],
) -> None:
    non_shooting_side = "left" if shooting_side == "right" else "right"

    for key, label in [
        ("shooting_foot", f"{shooting_side} foot"),
        ("non_shooting_foot", f"{non_shooting_side} foot"),
    ]:
        foot = keyframe_data.get(key, {})
        delta = foot.get("delta")
        abs_delta = foot.get("abs_delta")

        if not _is_number(abs_delta) or abs_delta < FOOT_THRESHOLD_DEG:
            continue

        if delta > 0:
            messages.append(
                f"At {phase}, your {label} is pointed too far outward "
                f"({abs_delta:.0f}° from your baseline). "
                f"Try to square up your stance."
            )
        else:
            messages.append(
                f"At {phase}, your {label} is pointed too far inward "
                f"({abs_delta:.0f}° from your baseline). "
                f"Open your stance slightly."
            )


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
