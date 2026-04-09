"""
USER STORY / TASK MAPPING (User Story 1):
- Normalize and stabilize pose data for baseline modeling

OVERVIEW:
This module is responsible for normalizing and stabilizing pose landmark data extracted
from video frames in order to reduce noise and remove irrelevant variation prior to
feature extraction.

SCOPE:
This module operates on sequences of pose landmarks to apply transformations such as
coordinate normalization, scale normalization, and temporal smoothing, producing a
cleaned and consistent pose representation suitable for downstream biomechanical
feature computation.

LIBRARIES USED:
- numpy: used to perform geometric transformations, scaling, and basic smoothing
  operations on pose landmark data.
- scipy (optional): used for more robust signal smoothing, interpolation, and temporal
  resampling of pose sequences when higher-quality stabilization is required.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import copy
import logging

import numpy as np

logger = logging.getLogger(__name__)


# These are the landmarks your baseline JSON schema cares about (v1).
DEFAULT_REQUIRED_LANDMARKS = [
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
    "left_foot_index",
    "right_foot_index",
]


def clean_pose_sequence(
    pose_frames: List[Dict[str, Any]],
    visibility_threshold: float = 0.5,
    required_landmarks: Optional[List[str]] = None,
    min_required_visible: int = 10,
    enable_smoothing: bool = True,
    smoothing_window: int = 5,
) -> List[Dict[str, Any]]:
    """
    Clean a sequence of pose frames.

    Expected pose frame shape:
      {
        "timestamp_ms": int,
        "landmarks": {
          "<name>": {"x": float|None, "y": float|None, "z": float|None, "visibility": float|None},
          ...
        }
      }

    Returns a cleaned list with the SAME shape.
    """
    if not isinstance(pose_frames, list):
        raise TypeError("pose_frames must be a list")

    if len(pose_frames) == 0:
        logger.info("clean_pose_sequence: no pose frames provided")
        return []

    req = (
        required_landmarks
        if required_landmarks is not None
        else DEFAULT_REQUIRED_LANDMARKS
    )

    # Ensure deterministic ordering
    frames_sorted = sorted(
        pose_frames,
        key=lambda f: int(f.get("timestamp_ms", 0)) if isinstance(f, dict) else 0,
    )

    def _landmark_ok(lm: Any) -> bool:
        """A landmark is 'ok' if it has x/y/z and visibility >= threshold."""
        if not isinstance(lm, dict):
            return False
        x = lm.get("x", None)
        y = lm.get("y", None)
        z = lm.get("z", None)
        v = lm.get("visibility", None)
        if x is None or y is None or z is None or v is None:
            return False
        try:
            return float(v) >= float(visibility_threshold)
        except Exception:
            return False

    # ------------------------------------------------------------------
    # 1) FILTER low-confidence / missing landmark frames
    # ------------------------------------------------------------------
    kept: List[Dict[str, Any]] = []
    dropped = 0

    for pf in frames_sorted:
        if not isinstance(pf, dict):
            dropped += 1
            continue

        lms = pf.get("landmarks", None)
        if not isinstance(lms, dict):
            dropped += 1
            continue

        visible_count = 0
        for name in req:
            if _landmark_ok(lms.get(name, None)):
                visible_count += 1

        if visible_count >= int(min_required_visible):
            kept.append(pf)
        else:
            dropped += 1

    logger.debug(
        f"clean_pose_sequence: kept {len(kept)} / {len(frames_sorted)} frames "
        f"(dropped {dropped}); visibility_threshold={visibility_threshold}, "
        f"min_required_visible={min_required_visible}"
    )

    if len(kept) == 0:
        # Nothing usable; return empty list so downstream can fail gracefully / skip
        return []

    # ------------------------------------------------------------------
    # 2) SMOOTH landmark coordinates over time (moving average)
    # ------------------------------------------------------------------
    if not enable_smoothing:
        return kept

    w = int(smoothing_window)
    if w < 3 or len(kept) < 3:
        return kept

    half = w // 2

    # We create deep copies so we don't mutate upstream pose_frames
    kept_copy = [copy.deepcopy(pf) for pf in kept]

    # Build union of all landmark keys present (usually all 33 MediaPipe keys)
    all_keys = set()
    for pf in kept:
        lms = pf.get("landmarks", {})
        if isinstance(lms, dict):
            all_keys.update(lms.keys())
    all_keys = sorted(all_keys)

    def _avg_over_window(i: int, key: str) -> Dict[str, Optional[float]]:
        xs, ys, zs, vs = [], [], [], []

        start = max(0, i - half)
        end = min(len(kept), i + half + 1)

        for j in range(start, end):
            lm = kept[j].get("landmarks", {}).get(key, None)
            if not isinstance(lm, dict):
                continue

            x, y, z, v = lm.get("x"), lm.get("y"), lm.get("z"), lm.get("visibility")
            if x is None or y is None or z is None or v is None:
                continue

            try:
                xs.append(float(x))
                ys.append(float(y))
                zs.append(float(z))
                vs.append(float(v))
            except Exception:
                continue

        if len(xs) == 0:
            # Keep whatever the center frame had (even if None)
            center = kept[i].get("landmarks", {}).get(key, None)
            if isinstance(center, dict):
                return {
                    "x": center.get("x", None),
                    "y": center.get("y", None),
                    "z": center.get("z", None),
                    "visibility": center.get("visibility", None),
                }
            return {"x": None, "y": None, "z": None, "visibility": None}

        return {
            "x": float(np.mean(xs)),
            "y": float(np.mean(ys)),
            "z": float(np.mean(zs)),
            "visibility": float(np.mean(vs)),
        }

    for i in range(len(kept_copy)):
        lms_out = kept_copy[i].get("landmarks", {})
        if not isinstance(lms_out, dict):
            continue

        for key in all_keys:
            lms_out[key] = _avg_over_window(i, key)

    logger.info(f"clean_pose_sequence: smoothing applied (window={w})")
    return kept_copy
