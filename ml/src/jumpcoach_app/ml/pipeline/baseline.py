"""
USER STORY / TASK MAPPING (User Story 1):
- Assemble baseline model artifact and compute baseline quality score

OVERVIEW:
This module defines the baseline creation pipeline. It coordinates the
processing stages that transform an uploaded optimal shooting form video
into a baseline shooting form model.

PIPELINE:
video file
→ frame extraction
→ shot segmentation (isolate first shot)
→ pose inference (on shot frames only)
→ keyframe detection (single-shot, apex-aligned)
→ pose cleaning
→ artifact assembly
→ angle computation
→ JSON output

The key architectural decision: segmentation runs FIRST to isolate a
single shot, then the rest of the pipeline processes only those frames.
This is the same path that live shots take through shot_artifact.py,
ensuring baseline and live artifacts are built with identical logic.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import time
import logging
import json
import datetime

logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Schema helpers (unchanged)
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
    """
    Copy only the landmarks required by the baseline schema.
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


def _find_nearest_timestamp_index(
    frames: List[Dict[str, Any]], target_timestamp_ms: int
) -> int:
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


# ----------------------------------------------------------------------
# Main pipeline
# ----------------------------------------------------------------------


def build_baseline(video_path, config=None):
    if config is None:
        project_root = Path(__file__).resolve().parent.parent.parent.parent
        config_path = project_root / "jumpcoach_app" / "pipeline_config.json"
        if not config_path.exists():
            logger.warning("pipeline_config.json not found, using empty config.")
            config = {}
        else:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)

    # Set-up logger
    log_filename = f"run_{datetime.datetime.now().strftime('%Y%m%d_%H_%M_%S')}.log"
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(log_filename), logging.StreamHandler()],
    )

    video_name = video_path.split("\\")
    video_name = video_name[len(video_name) - 1]
    start_ts = time.time()
    video_file = Path(video_path)

    if not video_file.exists():
        logger.error(f"Video file not found: {video_file}")
        raise FileNotFoundError(f"Video file not found: {video_file}")

    confidence_threshold = float(config.get("confidence_threshold", 0.5))

    # ------------------------------------------------------------------
    # Stage 1: Video → Frames
    # ------------------------------------------------------------------
    from jumpcoach_app.ml.video.frames import get_frames

    frame_dict = get_frames(str(video_file), config)

    frames: List[Dict[str, Any]] = [
        {
            "timestamp_ms": int(tms),
            "image_bgr": frame_dict[tms],
        }
        for tms in frame_dict
    ]

    logger.info("Extracted %s frames from video.", len(frames))

    # ------------------------------------------------------------------
    # Stage 2: Shot Segmentation → Isolate first shot
    # ------------------------------------------------------------------
    from jumpcoach_app.ml.streaming.session import PracticeSessionAnalyzer

    session = PracticeSessionAnalyzer(config)

    first_shot = None
    for frame in frames:
        completed_shot = session.add_frame(frame)
        if completed_shot is not None:
            first_shot = completed_shot
            break

    # If no shot was detected during streaming, finalize to catch
    # any partial shot that was still in progress when frames ended.
    if first_shot is None:
        session.finalize_session()
        if session.completed_shots:
            first_shot = session.completed_shots[0]

    if first_shot is None:
        logger.warning(
            "No shot detected in video by segmentation. "
            "Falling back to using all frames."
        )
        shot_frames = frames
    else:
        shot_frames = first_shot["frames"]
        logger.info(
            "Segmentation isolated first shot: shot_id=%s frames=%s start=%s end=%s",
            first_shot.get("shot_id"),
            len(shot_frames),
            first_shot.get("start_timestamp_ms"),
            first_shot.get("end_timestamp_ms"),
        )

    # ------------------------------------------------------------------
    # Stage 3: Pose Inference (on shot frames only)
    # ------------------------------------------------------------------
    from jumpcoach_app.ml.pose.mediapipe_pose import infer_pose_sequence

    pose_frames = infer_pose_sequence(
        frames=shot_frames,
        confidence_threshold=confidence_threshold,
    )

    # ------------------------------------------------------------------
    # Stage 4: Keyframe Detection (single-shot, apex-aligned)
    # ------------------------------------------------------------------
    from jumpcoach_app.ml.features.keyframe_detection import detect_keyframes

    idx_map = detect_keyframes(pose_frames)

    # ------------------------------------------------------------------
    # Stage 5: Pose Cleaning
    # ------------------------------------------------------------------
    from jumpcoach_app.ml.preprocessing.pose_cleaning import clean_pose_sequence

    cleaned_pose_frames = clean_pose_sequence(pose_frames=pose_frames)

    # ------------------------------------------------------------------
    # Stage 6: Artifact Assembly
    # ------------------------------------------------------------------
    artifact: Dict[str, Any] = {
        "metadata": {
            "pipeline_version": "v2",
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
        raw_kf_timestamps = {
            kf_name: pose_frames[idx].get("timestamp_ms", None)
            for kf_name, idx in idx_map.items()
            if isinstance(idx, int)
            and 0 <= idx < len(pose_frames)
            and isinstance(pose_frames[idx], dict)
        }

        for kf_name, raw_ts in raw_kf_timestamps.items():
            if raw_ts is None:
                continue
            if (
                not isinstance(cleaned_pose_frames, list)
                or len(cleaned_pose_frames) == 0
            ):
                continue

            cleaned_idx = _find_nearest_timestamp_index(cleaned_pose_frames, raw_ts)
            pf = cleaned_pose_frames[cleaned_idx]

            if not isinstance(pf, dict):
                continue

            artifact["baseline"]["keyframes"][kf_name]["timestamp_ms"] = pf.get(
                "timestamp_ms", None
            )
            artifact["baseline"]["keyframes"][kf_name]["landmarks"] = (
                _copy_selected_landmarks(pf.get("landmarks", None))
            )
    except Exception:
        logger.exception(
            "Error during keyframe → artifact mapping. Artifact may be incomplete."
        )

    # ------------------------------------------------------------------
    # Stage 7: Angle Computation
    # ------------------------------------------------------------------
    from jumpcoach_app.ml.features.angles import compute_angle_features

    artifact = compute_angle_features(artifact)

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------
    artifact = _sanitize_for_json(artifact)

    output_dir = Path("./outputs/baselines")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{video_name}.json"

    with open(output_file, "w") as f:
        json.dump(artifact, f, indent=2)

    logger.info("Baseline artifact saved to: %s", output_file)
    return artifact
