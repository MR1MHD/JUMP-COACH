"""
USER STORY / TASK MAPPING
- Generate coaching feedback from comparison results

OVERVIEW
This module converts numerical comparison results into simple
human-readable feedback messages.

Only deviations >= 15% from baseline trigger feedback.
"""

from typing import Dict, Any, List
import math

KEYFRAMES = ("set_point", "release_point", "follow_through")

DEVIATION_THRESHOLD = 0.15


def generate_feedback(comparison_result: Dict[str, Any]) -> List[str]:

    feedback_messages: List[str] = []

    comparison = comparison_result.get("comparison", {})

    for keyframe_name in KEYFRAMES:

        keyframe_data = comparison.get(keyframe_name, {})

        # --------------------------------------------------
        # ELBOW FLEXION
        # --------------------------------------------------

        elbow = keyframe_data.get("shooting_arm_elbow", {})
        baseline = elbow.get("baseline")
        delta = elbow.get("delta")

        if _significant_deviation(baseline, delta):

            if delta > 0:
                feedback_messages.append(
                    f"elbows are too flared on {keyframe_name}"
                )
            else:
                feedback_messages.append(
                    f"elbows are too tight on {keyframe_name}"
                )

        # --------------------------------------------------
        # KNEE FLEXION
        # --------------------------------------------------

        knees = keyframe_data.get("knees", {})
        baseline_left = knees.get("left", {}).get("baseline")
        baseline_right = knees.get("right", {}).get("baseline")

        delta_left = knees.get("left", {}).get("delta")
        delta_right = knees.get("right", {}).get("delta")

        knee_delta = None
        knee_baseline = None

        if _is_number(delta_left):
            knee_delta = delta_left
            knee_baseline = baseline_left

        elif _is_number(delta_right):
            knee_delta = delta_right
            knee_baseline = baseline_right

        if _significant_deviation(knee_baseline, knee_delta):

            if knee_delta < 0:
                feedback_messages.append(
                    f"knees are too bent on {keyframe_name}"
                )
            else:
                feedback_messages.append(
                    f"knees are too straight on {keyframe_name}"
                )

        # --------------------------------------------------
        # WRIST POSITION
        # --------------------------------------------------

        wrist = keyframe_data.get("shooting_wrist_position", {})

        delta = wrist.get("delta", {})
        dx = delta.get("x")
        dy = delta.get("y")

        baseline = wrist.get("baseline", {})
        bx = baseline.get("x")
        by = baseline.get("y")

        if _significant_deviation(bx, dx):

            if dx > 0:
                feedback_messages.append(
                    f"your dominant hand position is too far to the right on {keyframe_name}"
                )
            else:
                feedback_messages.append(
                    f"your dominant hand position is too far to the left on {keyframe_name}"
                )

        if _significant_deviation(by, dy):

            if dy > 0:
                feedback_messages.append(
                    f"your dominant hand position is too low on {keyframe_name}"
                )
            else:
                feedback_messages.append(
                    f"your dominant hand position is too high on {keyframe_name}"
                )

    return feedback_messages


# --------------------------------------------------
# Helper Functions
# --------------------------------------------------

def _significant_deviation(baseline, delta) -> bool:

    if not _is_number(baseline) or not _is_number(delta):
        return False

    if baseline == 0:
        return False

    percent_dev = abs(delta) / abs(baseline)

    return percent_dev >= DEVIATION_THRESHOLD


def _is_number(value):

    try:
        if value is None:
            return False
        float(value)
        return True
    except Exception:
        return False