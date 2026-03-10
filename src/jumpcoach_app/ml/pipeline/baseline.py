"""
USER STORY / TASK MAPPING (User Story 1):
- Assemble baseline model artifact and compute baseline quality score (quality scoring may be added later)

OVERVIEW:
This module defines the baseline creation pipeline for User Story 1. It coordinates
the processing stages that transform an uploaded optimal free-throw video into a
baseline shooting form model.

SCOPE:
This module serves as an orchestration layer that brings together the video frame
extraction logic (video/frames.py), pose inference logic (pose/mediapipe_pose.py),
and feature extraction logic (features/angles.py) into a single, ordered workflow. 
It assembles the final baseline model artifact and computes the baseline quality score
based on the extracted features. It does not implement the underlying machine learning 
or computer vision logic itself.
"""

# 1. Import standard utilities:
#    - typing helpers
#    - dataclasses (optional)
#    - path handling

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import time
import logging
import json
import datetime

logger = logging.getLogger(__name__)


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
    """
    Copy only the landmarks required by the baseline schema.
    src_landmarks is expected to be a dict keyed by landmark name.
    """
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
                "x": lm.get("x", None),
                "y": lm.get("y", None),
                "z": lm.get("z", None),
                "visibility": lm.get("visibility", None),
            }
    return out


def _sanitize_for_json(obj):
    try:
        import numpy as np
    except ImportError:
        return obj

    if isinstance(obj, dict):
        return {str(k): _sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_for_json(v) for v in obj]
    if isinstance(obj, tuple):
        return [_sanitize_for_json(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.float32, np.float64)):
        return float(obj)
    if isinstance(obj, (np.int32, np.int64)):
        return int(obj)
    return obj


def _find_nearest_timestamp_index(frames: List[Dict[str, Any]], target_timestamp_ms: int) -> int:
    if not isinstance(frames, list) or len(frames) == 0:
        return 0

    best_idx = 0
    best_diff = float("inf")

    for i, frame in enumerate(frames):
        if not isinstance(frame, dict):
            continue
        ts = frame.get("timestamp_ms", None)
        if ts is None:
            continue
        diff = abs(int(ts) - int(target_timestamp_ms))
        if diff < best_diff:
            best_diff = diff
            best_idx = i

    return best_idx


def build_baseline(video_path, config):

    # Set-up logger
    log_filename = f"run_{datetime.datetime.now().strftime('%Y%m%d_%H_%M_%S')}.log"
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename),
            logging.StreamHandler()
        ]
    )

    video_name = video_path.split('\\')
    video_name = video_name[len(video_name)-1]
    start_ts = time.time()
    video_file = Path(video_path)

    if not video_file.exists():
        logger.error(f"Video file not found: {video_file}")
        raise FileNotFoundError(f"Video file not found: {video_file}")

    # Config values are currently not used by frames.py because it hardcodes
    # FPS/resize via ffmpeg internally. Keeping these reads is harmless for now. :contentReference[oaicite:3]{index=3}
    confidence_threshold = float(config.get("confidence_threshold", 0.5))

    # ------------------------------------------------------------------
    # Stage 1: Video → Frames (frames.py)
    # ------------------------------------------------------------------
    try:
        from jumpcoach_app.ml.video.frames import get_frames
    except Exception as e:
        logger.debug(f"failed to import get_frames(): {e}")
        raise ImportError(
            "Could not import get_frames from jumpcoach_ml.video.frames. "
            "Make sure frames.py defines get_frames(video_path)."
        ) from e

    frame_dict = get_frames(str(video_file), config)  # returns {timestamp: frame}

    # Convert dict -> ordered list of frame records

    # The frame_dict is sorted in get_frames()
    # ordered_timestamps = sorted(frame_dict.keys())
    frames: List[Dict[str, Any]] = [
        {
            "timestamp_ms": int(tms),
            "image_bgr": frame_dict[tms],
        }
        for tms in frame_dict
    ]

    # ------------------------------------------------------------------
    # Stage 2: Frames → Pose Landmarks (mediapipe_pose.py)
    # ------------------------------------------------------------------
    # infer_pose_sequence should iterate frames in order. We now provide that order.
    try:
        from jumpcoach_app.ml.pose.mediapipe_pose import infer_pose_sequence
    except Exception as e:
        logger.debug(f"failed to import infer_pose_sequence(): {e}")
        raise ImportError(
            "Could not import infer_pose_sequence from jumpcoach_ml.pose.mediapipe_pose. "
            "Make sure mediapipe_pose.py defines infer_pose_sequence(frames, confidence_threshold)."
        ) from e

    pose_frames = infer_pose_sequence(
        frames=frames,
        confidence_threshold=confidence_threshold
    )

    # ------------------------------------------------------------------
    # Stage 3: Pose Normalization & Stabilization (pose_cleaning.py)
    # ------------------------------------------------------------------
    try:
        from jumpcoach_app.ml.preprocessing.pose_cleaning import clean_pose_sequence
    except Exception as e:
        logger.debug(f"failed to import clean_pose_sequence(): {e}")
        raise ImportError(
            "Could not import clean_pose_sequence from jumpcoach_ml.preprocessing.pose_cleaning. "
            "Make sure pose_cleaning.py defines clean_pose_sequence(pose_frames)."
        ) from e

    # ------------------------------------------------------------------
    # Stage 4: Feature Extraction (angles.py)
    # ------------------------------------------------------------------

    # Build the FINAL artifact schema (even if values are still None for now)
    artifact: Dict[str, Any] = {
        "metadata": {
            "pipeline_version": "v1",
            "video_filename": video_file.name,
            "created_unix_ts": int(time.time()),
            "runtime_sec": round(time.time() - start_ts, 4),
        },
        "baseline": {
            "schema_version": "baseline_keyframes_v1",
            "coord_system": "image_normalized",
            "keyframes": {
                "set_point": _empty_keyframe(),
                "release_point": _empty_keyframe(),
                "follow_through": _empty_keyframe(),
            },
        },
    }

    try:
        from jumpcoach_app.ml.features.keyframe_detection import detect_keyframes
    except Exception as e:
        logger.debug(f"failed to import detect_keyframes(): {e}")
        raise ImportError(
            "Could not import detect_keyframes from jumpcoach_ml.features.keyframe_detection. "
            "Make sure keyframe_detection.py defines detect_keyframes(cleaned_pose_frames)."
        ) from e

    try:
        if isinstance(pose_frames, list) and len(pose_frames) > 0:
            idx_map = detect_keyframes(pose_frames, isolate_first_shot=True)

            cleaned_pose_frames = clean_pose_sequence(pose_frames=pose_frames)

            raw_kf_timestamps = {
                kf_name: pose_frames[idx].get("timestamp_ms", None)
                for kf_name, idx in idx_map.items()
                if isinstance(idx, int) and 0 <= idx < len(pose_frames) and isinstance(pose_frames[idx], dict)
            }

            for kf_name, raw_ts in raw_kf_timestamps.items():
                if raw_ts is None or not isinstance(cleaned_pose_frames, list) or len(cleaned_pose_frames) == 0:
                    continue

                cleaned_idx = _find_nearest_timestamp_index(cleaned_pose_frames, raw_ts)
                pf = cleaned_pose_frames[cleaned_idx]

                if not isinstance(pf, dict):
                    continue

                ts = pf.get("timestamp_ms", None)
                lms = pf.get("landmarks", None)

                artifact["baseline"]["keyframes"][kf_name]["timestamp_ms"] = ts
                artifact["baseline"]["keyframes"][kf_name]["landmarks"] = _copy_selected_landmarks(lms)
    except Exception:
        # Keep artifact in valid "all None" state if keyframe detection fails
        pass

    # Now compute angles using the artifact (angles.py expects baseline_json)
    try:
        from jumpcoach_app.ml.features.angles import compute_angle_features
    except Exception as e:
        logger.debug(f"failed to import compute_angle_features(): {e}")
        raise ImportError(
            "Could not import compute_angle_features from jumpcoach_ml.features.angles. "
            "Make sure angles.py defines compute_angle_features(baseline_json)."
        ) from e

    artifact = compute_angle_features(artifact)

    # JSON sanitization
    artifact = _sanitize_for_json(artifact)

    output_file = Path(f"./outputs/{video_name}.json")
    with open(output_file, "w") as f:
        json.dump(artifact, f, indent=2)

    return artifact