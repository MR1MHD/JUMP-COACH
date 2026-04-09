"""
USER STORY / TASK MAPPING:
- Convert a single isolated live shot into a shot artifact

OVERVIEW:
This module builds a shot artifact from an already-isolated shot sequence.
It mirrors the baseline pipeline but skips video frame extraction since
the shot frames are already provided by the streaming session analyzer.

PIPELINE:
shot frames
→ pose inference
→ keyframe detection (no isolation)
→ pose cleaning
→ timestamp mapping
→ artifact assembly
→ angle computation
"""

from __future__ import annotations

from typing import Any, Dict, List
import time
import logging

logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Artifact helpers (same schema as baseline)
# ----------------------------------------------------------------------


def _empty_landmark():
    return {"x": None, "y": None, "z": None, "visibility": None}


def _empty_keyframe():
    return {
        "timestamp_ms": None,
        "landmarks": {
            "left_shoulder": _empty_landmark(),
            "right_shoulder": _empty_landmark(),
            "left_elbow": _empty_landmark(),
            "right_elbow": _empty_landmark(),
            "left_wrist": _empty_landmark(),
            "right_wrist": _empty_landmark(),
            "left_hip": _empty_landmark(),
            "right_hip": _empty_landmark(),
            "left_knee": _empty_landmark(),
            "right_knee": _empty_landmark(),
            "left_ankle": _empty_landmark(),
            "right_ankle": _empty_landmark(),
            "left_foot_index": _empty_landmark(),
            "right_foot_index": _empty_landmark(),
        },
        "angles_deg": {
            "left_knee_flexion": None,
            "right_knee_flexion": None,
            "left_elbow_flexion": None,
            "right_elbow_flexion": None,
            "left_foot_orientation": None,
            "right_foot_orientation": None,
        },
    }


def _copy_selected_landmarks(src_landmarks: dict) -> dict:
    out = {
        "left_shoulder": _empty_landmark(),
        "right_shoulder": _empty_landmark(),
        "left_elbow": _empty_landmark(),
        "right_elbow": _empty_landmark(),
        "left_wrist": _empty_landmark(),
        "right_wrist": _empty_landmark(),
        "left_hip": _empty_landmark(),
        "right_hip": _empty_landmark(),
        "left_knee": _empty_landmark(),
        "right_knee": _empty_landmark(),
        "left_ankle": _empty_landmark(),
        "right_ankle": _empty_landmark(),
        "left_foot_index": _empty_landmark(),
        "right_foot_index": _empty_landmark(),
    }

    if not isinstance(src_landmarks, dict):
        return out

    for k in out.keys():
        lm = src_landmarks.get(k)
        if isinstance(lm, dict):
            out[k] = {
                "x": lm.get("x"),
                "y": lm.get("y"),
                "z": lm.get("z"),
                "visibility": lm.get("visibility"),
            }

    return out


# ----------------------------------------------------------------------
# Timestamp matching
# ----------------------------------------------------------------------


def _find_nearest_timestamp_index(frames: List[Dict[str, Any]], target_ts: int) -> int:
    if not frames:
        return -1
    best_idx = 0
    best_diff = float("inf")

    for i, f in enumerate(frames):
        ts = f.get("timestamp_ms")

        if ts is None:
            continue

        diff = abs(int(ts) - int(target_ts))

        if diff < best_diff:
            best_diff = diff
            best_idx = i

    return best_idx


# ----------------------------------------------------------------------
# Main pipeline
# ----------------------------------------------------------------------


def build_shot_artifact(
    shot_frames: List[Dict[str, Any]], config: Dict[str, Any]
) -> Dict[str, Any]:
    start_ts = time.time()

    if not isinstance(shot_frames, list) or len(shot_frames) == 0:
        raise ValueError("build_shot_artifact requires non-empty shot_frames")

    confidence_threshold = float(config.get("confidence_threshold", 0.5))

    # ------------------------------------------------------------------
    # Pose inference
    # ------------------------------------------------------------------

    from jumpcoach_app.ml.pose.mediapipe_pose import infer_pose_sequence

    pose_frames = infer_pose_sequence(
        frames=shot_frames, confidence_threshold=confidence_threshold
    )

    # ------------------------------------------------------------------
    # Keyframe detection (BEFORE cleaning)
    # ------------------------------------------------------------------

    from jumpcoach_app.ml.features.keyframe_detection import detect_keyframes

    idx_map = detect_keyframes(pose_frames, isolate_first_shot=False)

    # ------------------------------------------------------------------
    # Pose cleaning
    # ------------------------------------------------------------------

    from jumpcoach_app.ml.preprocessing.pose_cleaning import clean_pose_sequence

    cleaned_pose_frames = clean_pose_sequence(pose_frames=pose_frames)

    # ------------------------------------------------------------------
    # Artifact skeleton
    # ------------------------------------------------------------------

    artifact: Dict[str, Any] = {
        "metadata": {
            "pipeline_version": "v1",
            "created_unix_ts": int(time.time()),
            "runtime_sec": round(time.time() - start_ts, 4),
        },
        "shot": {
            "schema_version": "shot_keyframes_v1",
            "coord_system": "image_normalized",
            "keyframes": {
                "set_point": _empty_keyframe(),
                "release_point": _empty_keyframe(),
                "follow_through": _empty_keyframe(),
            },
        },
    }

    # ------------------------------------------------------------------
    # Map raw indices → cleaned frames
    # ------------------------------------------------------------------

    raw_kf_timestamps = {
        kf_name: pose_frames[idx].get("timestamp_ms")
        for kf_name, idx in idx_map.items()
        if isinstance(idx, int) and idx < len(pose_frames)
    }

    for kf_name, raw_ts in raw_kf_timestamps.items():
        if raw_ts is None:
            continue

        cleaned_idx = _find_nearest_timestamp_index(cleaned_pose_frames, raw_ts)
        if cleaned_idx == -1:
            continue

        pf = cleaned_pose_frames[cleaned_idx]

        artifact["shot"]["keyframes"][kf_name]["timestamp_ms"] = pf.get("timestamp_ms")

        artifact["shot"]["keyframes"][kf_name]["landmarks"] = _copy_selected_landmarks(
            pf.get("landmarks")
        )

    # ------------------------------------------------------------------
    # Angle computation
    # ------------------------------------------------------------------

    from jumpcoach_app.ml.features.angles import compute_angle_features

    artifact = compute_angle_features(artifact)

    return artifact
