"""
Session summary computation for streaming sessions.

Computes four percentage scores from the per-keyframe comparison data
accumulated across all shots in a session:

- Shot Accuracy: average accuracy across all angle metrics, all keyframes, all shots
- Elbow Alignment: average accuracy of shooting elbow across all keyframes, all shots
- Follow Through: average accuracy of all metrics at the follow-through keyframe, all shots
- Overall Score: average of the above three
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

# ── Deviation scales ────────────────────────────────────────────────
# These define what deviation = 0% accuracy. Anything beyond this is
# clamped to 0%. A 0° deviation = 100% accuracy.

ANGLE_MAX_DEV = 45.0  # degrees — for elbow, knee
FOOT_MAX_DEV = 30.0  # degrees — for foot orientation
WRIST_MAX_DEV = 0.15  # normalized coords — for wrist distance

KEYFRAMES = ("set_point", "release_point", "follow_through")

# Metrics that use abs_delta (angle-based)
ANGLE_METRICS = {
    "shooting_arm_elbow": ANGLE_MAX_DEV,
    "shooting_knee": ANGLE_MAX_DEV,
    "non_shooting_knee": ANGLE_MAX_DEV,
    "shooting_foot": FOOT_MAX_DEV,
    "non_shooting_foot": FOOT_MAX_DEV,
}

# Wrist uses "distance" instead of "abs_delta"
WRIST_METRIC = "shooting_wrist_position"
WRIST_SCALE = WRIST_MAX_DEV


def _deviation_to_accuracy(deviation: float, max_dev: float) -> float:
    """Convert an absolute deviation to a 0-100% accuracy score."""
    if max_dev <= 0:
        return 100.0
    return max(0.0, 100.0 * (1.0 - deviation / max_dev))


def _extract_accuracy(
    keyframe_data: Dict[str, Any],
    metric_name: str,
) -> Optional[float]:
    """
    Extract a single accuracy value from a keyframe comparison entry.
    Returns None if the data is missing.
    """
    metric = keyframe_data.get(metric_name, {})
    if not isinstance(metric, dict):
        return None

    if metric_name == WRIST_METRIC:
        dev = metric.get("distance")
        scale = WRIST_SCALE
    else:
        dev = metric.get("abs_delta")
        scale = ANGLE_METRICS.get(metric_name, ANGLE_MAX_DEV)

    if dev is None:
        return None

    try:
        return _deviation_to_accuracy(float(dev), scale)
    except (TypeError, ValueError):
        return None


def compute_session_scores(session_store: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compute percentage scores from accumulated session comparison data.

    Args:
        session_store: The session data containing "shots" list, where each
                       shot has a "comparison" dict from compare_artifacts.

    Returns:
        {
            "overall_score": float (0-100),
            "shot_accuracy": float (0-100),
            "elbow_alignment": float (0-100),
            "follow_through": float (0-100),
            "total_shots": int,
        }
    """
    shots = session_store.get("shots", [])
    total_shots = session_store.get("total_shots_detected", 0)

    if not shots:
        return {
            "overall_score": None,
            "shot_accuracy": None,
            "elbow_alignment": None,
            "follow_through": None,
            "total_shots": total_shots,
        }

    # Accumulators
    all_accuracies: List[float] = []  # every metric, every keyframe, every shot
    elbow_accuracies: List[float] = []  # elbow only, all keyframes, all shots
    follow_through_accuracies: List[
        float
    ] = []  # all metrics, follow_through only, all shots

    all_metric_names = list(ANGLE_METRICS.keys()) + [WRIST_METRIC]

    for shot in shots:
        comparison = shot.get("comparison", {})
        if not comparison:
            continue

        for keyframe_name in KEYFRAMES:
            kf_data = comparison.get(keyframe_name, {})
            if not isinstance(kf_data, dict):
                continue

            for metric_name in all_metric_names:
                acc = _extract_accuracy(kf_data, metric_name)
                if acc is None:
                    continue

                # Add to global pool
                all_accuracies.append(acc)

                # Add to elbow pool
                if metric_name == "shooting_arm_elbow":
                    elbow_accuracies.append(acc)

                # Add to follow-through pool
                if keyframe_name == "follow_through":
                    follow_through_accuracies.append(acc)

    # Compute averages
    shot_accuracy = _safe_mean(all_accuracies)
    elbow_alignment = _safe_mean(elbow_accuracies)
    follow_through = _safe_mean(follow_through_accuracies)

    # Overall is the average of the three sub-scores
    sub_scores = [
        s for s in [shot_accuracy, elbow_alignment, follow_through] if s is not None
    ]
    overall_score = _safe_mean(sub_scores)

    return {
        "overall_score": round(overall_score, 1) if overall_score is not None else None,
        "shot_accuracy": round(shot_accuracy, 1) if shot_accuracy is not None else None,
        "elbow_alignment": round(elbow_alignment, 1)
        if elbow_alignment is not None
        else None,
        "follow_through": round(follow_through, 1)
        if follow_through is not None
        else None,
        "total_shots": total_shots,
    }


def _safe_mean(values: List[float]) -> Optional[float]:
    """Compute mean, returning None for empty lists."""
    if not values:
        return None
    return sum(values) / len(values)
