"""
USER STORY / TASK MAPPING:
- Compare a live shot artifact against a baseline artifact

OVERVIEW:
This module compares a shot artifact to a baseline artifact at each keyframe:
set_point, release_point, and follow_through.

Comparison targets:
- Shooting-arm elbow flexion (degrees)
- Knee flexion — both legs independently (degrees)
- Shooting-hand wrist position relative to shoulder (normalized coords)
- Foot orientation — both feet independently (degrees)

The shooting side is determined from the baseline artifact and used
consistently across all comparisons.

Key design decisions:
- Wrist position defaults to "relative" mode (relative to same-side
  shoulder). This eliminates false deviations caused by the player
  standing in a different spot in the frame between shots.
- All angle comparisons produce absolute deltas in degrees so that
  feedback can use fixed biomechanical thresholds rather than fragile
  percentage-based ones.
"""

from __future__ import annotations

from typing import Any, Dict, Optional
import math


KEYFRAME_NAMES = ("set_point", "release_point", "follow_through")


def compare_artifacts(
    baseline_artifact: Dict[str, Any],
    shot_artifact: Dict[str, Any],
    *,
    wrist_position_mode: str = "relative",
) -> Dict[str, Any]:
    """
    Compare a live shot artifact against a baseline artifact.

    wrist_position_mode:
        "relative" -> compare wrist relative to same-side shoulder (default)
        "xy"       -> compare wrist x and y in absolute image coords

    Returns a structured comparison dictionary.
    """
    baseline_keyframes = _get_keyframes_container(baseline_artifact)
    shot_keyframes = _get_keyframes_container(shot_artifact)

    shooting_side = _determine_shooting_side_from_artifact(baseline_artifact)
    non_shooting_side = "left" if shooting_side == "right" else "right"

    elbow_angle_name = f"{shooting_side}_elbow_flexion"
    shooting_knee_name = f"{shooting_side}_knee_flexion"
    non_shooting_knee_name = f"{non_shooting_side}_knee_flexion"
    shooting_foot_name = f"{shooting_side}_foot_orientation"
    non_shooting_foot_name = f"{non_shooting_side}_foot_orientation"

    result: Dict[str, Any] = {
        "metadata": {
            "comparison_version": "v2",
            "shooting_side": shooting_side,
            "wrist_position_mode": wrist_position_mode,
            "keyframes_compared": list(KEYFRAME_NAMES),
        },
        "comparison": {
            "set_point": _empty_keyframe_comparison(),
            "release_point": _empty_keyframe_comparison(),
            "follow_through": _empty_keyframe_comparison(),
        },
        "summary": {
            "shooting_arm_elbow": _empty_metric_summary(),
            "shooting_knee": _empty_metric_summary(),
            "non_shooting_knee": _empty_metric_summary(),
            "shooting_wrist_position": _empty_metric_summary(),
            "shooting_foot": _empty_metric_summary(),
            "non_shooting_foot": _empty_metric_summary(),
        },
    }

    elbow_abs_deltas = []
    shooting_knee_abs_deltas = []
    non_shooting_knee_abs_deltas = []
    wrist_abs_deltas = []
    shooting_foot_abs_deltas = []
    non_shooting_foot_abs_deltas = []

    for keyframe_name in KEYFRAME_NAMES:
        baseline_kf = baseline_keyframes.get(keyframe_name, {})
        shot_kf = shot_keyframes.get(keyframe_name, {})

        baseline_angles = (
            baseline_kf.get("angles_deg", {}) if isinstance(baseline_kf, dict) else {}
        )
        shot_angles = shot_kf.get("angles_deg", {}) if isinstance(shot_kf, dict) else {}

        baseline_landmarks = (
            baseline_kf.get("landmarks", {}) if isinstance(baseline_kf, dict) else {}
        )
        shot_landmarks = (
            shot_kf.get("landmarks", {}) if isinstance(shot_kf, dict) else {}
        )

        baseline_ts = (
            baseline_kf.get("timestamp_ms") if isinstance(baseline_kf, dict) else None
        )
        shot_ts = shot_kf.get("timestamp_ms") if isinstance(shot_kf, dict) else None

        # ── Elbow ───────────────────────────────────────────────────
        elbow_cmp = _compare_angle(
            baseline_angles.get(elbow_angle_name),
            shot_angles.get(elbow_angle_name),
        )

        # ── Knees (both independently) ──────────────────────────────
        shooting_knee_cmp = _compare_angle(
            baseline_angles.get(shooting_knee_name),
            shot_angles.get(shooting_knee_name),
        )
        non_shooting_knee_cmp = _compare_angle(
            baseline_angles.get(non_shooting_knee_name),
            shot_angles.get(non_shooting_knee_name),
        )

        # ── Wrist position (relative to shoulder by default) ────────
        wrist_cmp = _compare_shooting_wrist_position(
            baseline_landmarks=baseline_landmarks,
            shot_landmarks=shot_landmarks,
            shooting_side=shooting_side,
            mode=wrist_position_mode,
        )

        # ── Foot orientation (both independently) ───────────────────
        shooting_foot_cmp = _compare_angle(
            baseline_angles.get(shooting_foot_name),
            shot_angles.get(shooting_foot_name),
        )
        non_shooting_foot_cmp = _compare_angle(
            baseline_angles.get(non_shooting_foot_name),
            shot_angles.get(non_shooting_foot_name),
        )

        # ── Store per-keyframe results ──────────────────────────────
        result["comparison"][keyframe_name] = {
            "baseline_timestamp_ms": baseline_ts,
            "shot_timestamp_ms": shot_ts,
            "shooting_arm_elbow": elbow_cmp,
            "shooting_knee": shooting_knee_cmp,
            "non_shooting_knee": non_shooting_knee_cmp,
            "shooting_wrist_position": wrist_cmp,
            "shooting_foot": shooting_foot_cmp,
            "non_shooting_foot": non_shooting_foot_cmp,
        }

        # ── Accumulate for summary ──────────────────────────────────
        if _is_number(elbow_cmp.get("abs_delta")):
            elbow_abs_deltas.append(float(elbow_cmp["abs_delta"]))

        if _is_number(shooting_knee_cmp.get("abs_delta")):
            shooting_knee_abs_deltas.append(float(shooting_knee_cmp["abs_delta"]))

        if _is_number(non_shooting_knee_cmp.get("abs_delta")):
            non_shooting_knee_abs_deltas.append(
                float(non_shooting_knee_cmp["abs_delta"])
            )

        if _is_number(wrist_cmp.get("distance")):
            wrist_abs_deltas.append(float(wrist_cmp["distance"]))

        if _is_number(shooting_foot_cmp.get("abs_delta")):
            shooting_foot_abs_deltas.append(float(shooting_foot_cmp["abs_delta"]))

        if _is_number(non_shooting_foot_cmp.get("abs_delta")):
            non_shooting_foot_abs_deltas.append(
                float(non_shooting_foot_cmp["abs_delta"])
            )

    result["summary"]["shooting_arm_elbow"] = _build_metric_summary(elbow_abs_deltas)
    result["summary"]["shooting_knee"] = _build_metric_summary(shooting_knee_abs_deltas)
    result["summary"]["non_shooting_knee"] = _build_metric_summary(
        non_shooting_knee_abs_deltas
    )
    result["summary"]["shooting_wrist_position"] = _build_metric_summary(
        wrist_abs_deltas
    )
    result["summary"]["shooting_foot"] = _build_metric_summary(shooting_foot_abs_deltas)
    result["summary"]["non_shooting_foot"] = _build_metric_summary(
        non_shooting_foot_abs_deltas
    )

    return result


# ----------------------------------------------------------------------
# Comparison helpers
# ----------------------------------------------------------------------


def _compare_angle(
    baseline_value: Any,
    shot_value: Any,
) -> Dict[str, Optional[float]]:
    """
    Compare two angle values. Returns baseline, shot, delta (shot - baseline),
    and abs_delta. All in degrees.
    """
    baseline_num = _to_float_or_none(baseline_value)
    shot_num = _to_float_or_none(shot_value)

    if baseline_num is None or shot_num is None:
        return {
            "baseline": baseline_num,
            "shot": shot_num,
            "delta": None,
            "abs_delta": None,
        }

    delta = shot_num - baseline_num
    return {
        "baseline": baseline_num,
        "shot": shot_num,
        "delta": delta,
        "abs_delta": abs(delta),
    }


def _compare_shooting_wrist_position(
    baseline_landmarks: Dict[str, Any],
    shot_landmarks: Dict[str, Any],
    shooting_side: str,
    mode: str,
) -> Dict[str, Any]:
    wrist_name = f"{shooting_side}_wrist"
    shoulder_name = f"{shooting_side}_shoulder"

    baseline_wrist = baseline_landmarks.get(wrist_name, {})
    shot_wrist = shot_landmarks.get(wrist_name, {})

    if mode == "relative":
        baseline_shoulder = baseline_landmarks.get(shoulder_name, {})
        shot_shoulder = shot_landmarks.get(shoulder_name, {})

        bx = _to_float_or_none(baseline_wrist.get("x"))
        by = _to_float_or_none(baseline_wrist.get("y"))
        bsx = _to_float_or_none(baseline_shoulder.get("x"))
        bsy = _to_float_or_none(baseline_shoulder.get("y"))

        sx = _to_float_or_none(shot_wrist.get("x"))
        sy = _to_float_or_none(shot_wrist.get("y"))
        ssx = _to_float_or_none(shot_shoulder.get("x"))
        ssy = _to_float_or_none(shot_shoulder.get("y"))

        if None in (bx, by, bsx, bsy, sx, sy, ssx, ssy):
            return {
                "mode": "relative",
                "baseline": {"dx": None, "dy": None},
                "shot": {"dx": None, "dy": None},
                "delta": {"dx": None, "dy": None},
                "distance": None,
            }

        baseline_dx = bx - bsx
        baseline_dy = by - bsy
        shot_dx = sx - ssx
        shot_dy = sy - ssy

        delta_dx = shot_dx - baseline_dx
        delta_dy = shot_dy - baseline_dy

        return {
            "mode": "relative",
            "baseline": {"dx": baseline_dx, "dy": baseline_dy},
            "shot": {"dx": shot_dx, "dy": shot_dy},
            "delta": {"dx": delta_dx, "dy": delta_dy},
            "distance": math.sqrt(delta_dx**2 + delta_dy**2),
        }

    # Absolute xy mode
    bx = _to_float_or_none(baseline_wrist.get("x"))
    by = _to_float_or_none(baseline_wrist.get("y"))
    sx = _to_float_or_none(shot_wrist.get("x"))
    sy = _to_float_or_none(shot_wrist.get("y"))

    if None in (bx, by, sx, sy):
        return {
            "mode": "xy",
            "baseline": {"x": bx, "y": by},
            "shot": {"x": sx, "y": sy},
            "delta": {"x": None, "y": None},
            "distance": None,
        }

    dx = sx - bx
    dy = sy - by

    return {
        "mode": "xy",
        "baseline": {"x": bx, "y": by},
        "shot": {"x": sx, "y": sy},
        "delta": {"x": dx, "y": dy},
        "distance": math.sqrt(dx**2 + dy**2),
    }


# ----------------------------------------------------------------------
# Artifact helpers
# ----------------------------------------------------------------------


def _get_keyframes_container(artifact: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(artifact, dict):
        return {}

    if isinstance(artifact.get("baseline"), dict):
        return artifact["baseline"].get("keyframes", {}) or {}

    if isinstance(artifact.get("shot"), dict):
        return artifact["shot"].get("keyframes", {}) or {}

    return {}


def _determine_shooting_side_from_artifact(artifact: Dict[str, Any]) -> str:
    keyframes = _get_keyframes_container(artifact)

    left_score = 0.0
    right_score = 0.0

    for keyframe_name in KEYFRAME_NAMES:
        kf = keyframes.get(keyframe_name, {})
        if not isinstance(kf, dict):
            continue

        angles = (
            kf.get("angles_deg", {}) if isinstance(kf.get("angles_deg"), dict) else {}
        )
        landmarks = (
            kf.get("landmarks", {}) if isinstance(kf.get("landmarks"), dict) else {}
        )

        if _is_number(angles.get("left_elbow_flexion")):
            left_score += 2.0
        if _is_number(angles.get("right_elbow_flexion")):
            right_score += 2.0

        left_wrist_vis = _landmark_visibility(landmarks.get("left_wrist"))
        right_wrist_vis = _landmark_visibility(landmarks.get("right_wrist"))
        left_elbow_vis = _landmark_visibility(landmarks.get("left_elbow"))
        right_elbow_vis = _landmark_visibility(landmarks.get("right_elbow"))

        left_score += left_wrist_vis + left_elbow_vis
        right_score += right_wrist_vis + right_elbow_vis

    return "left" if left_score > right_score else "right"


def _landmark_visibility(lm: Any) -> float:
    if not isinstance(lm, dict):
        return 0.0
    vis = _to_float_or_none(lm.get("visibility"))
    return vis if vis is not None else 0.0


# ----------------------------------------------------------------------
# Summary helpers
# ----------------------------------------------------------------------


def _empty_keyframe_comparison() -> Dict[str, Any]:
    return {
        "baseline_timestamp_ms": None,
        "shot_timestamp_ms": None,
        "shooting_arm_elbow": _empty_angle_comparison(),
        "shooting_knee": _empty_angle_comparison(),
        "non_shooting_knee": _empty_angle_comparison(),
        "shooting_wrist_position": {
            "mode": "relative",
            "baseline": {"dx": None, "dy": None},
            "shot": {"dx": None, "dy": None},
            "delta": {"dx": None, "dy": None},
            "distance": None,
        },
        "shooting_foot": _empty_angle_comparison(),
        "non_shooting_foot": _empty_angle_comparison(),
    }


def _empty_angle_comparison() -> Dict[str, Optional[float]]:
    return {
        "baseline": None,
        "shot": None,
        "delta": None,
        "abs_delta": None,
    }


def _empty_metric_summary() -> Dict[str, Any]:
    return {
        "mean_abs_delta": None,
        "max_abs_delta": None,
        "num_keyframes_used": 0,
    }


def _build_metric_summary(abs_deltas) -> Dict[str, Any]:
    if not abs_deltas:
        return _empty_metric_summary()

    return {
        "mean_abs_delta": sum(abs_deltas) / len(abs_deltas),
        "max_abs_delta": max(abs_deltas),
        "num_keyframes_used": len(abs_deltas),
    }


# ----------------------------------------------------------------------
# Type helpers
# ----------------------------------------------------------------------


def _to_float_or_none(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        value = float(value)
        if math.isnan(value):
            return None
        return value
    except Exception:
        return None


def _is_number(value: Any) -> bool:
    return _to_float_or_none(value) is not None
