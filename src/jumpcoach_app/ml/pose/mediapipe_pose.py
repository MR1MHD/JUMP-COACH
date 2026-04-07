"""
USER STORY / TASK MAPPING (User Story 1):
- Extract and validate pose landmarks from the prepared video frames

OVERVIEW:
This module performs pose inference on prepared video frames by extracting body landmark
coordinates and confidence values for each frame.

SCOPE:
This module serves as the interface between raw image frames and structured pose data,
converting frames into pose landmark representations that can be used for downstream
feature extraction and analysis.

LIBRARIES USED:
- mediapipe: provides the pre-trained pose estimation model used to detect and track
  human body landmarks in each frame.
- numpy: used to store pose landmark coordinates and confidence values in a consistent
  numerical format for further processing.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import logging

import cv2
import mediapipe as mp
# import importlib

logger = logging.getLogger(__name__)


def infer_pose_sequence(
    frames: List[Dict[str, Any]], confidence_threshold: float = 0.5
) -> List[Dict[str, Any]]:
    """
    Run MediaPipe Pose inference over an ordered list of frames.

    Expected input frame shape (from baseline.py):
      {
        "timestamp_ms": int,
        "image_bgr": np.ndarray
      }

    Returns a list of pose frames:
      {
        "timestamp_ms": int,
        "landmarks": {
          "<landmark_name>": {"x": float|None, "y": float|None, "z": float|None, "visibility": float|None},
          ...
        }
      }
    """
    if not isinstance(frames, list):
        raise TypeError("frames must be a list of frame records")

    if len(frames) == 0:
        logger.info("infer_pose_sequence: no frames provided")
        return []

    # Ensure deterministic order (by timestamp)
    frames_sorted = sorted(
        frames,
        key=lambda f: int(f.get("timestamp_ms") or 0) if isinstance(f, dict) else 0,
    )

    logger.info(f"infer_pose_sequence: running pose on {len(frames_sorted)} frames")

    mp_pose = mp.solutions.pose

    # MediaPipe landmark enum -> our lowercase keys (e.g., LEFT_SHOULDER -> left_shoulder)
    landmark_enum = mp_pose.PoseLandmark
    landmark_keys = {lm: lm.name.lower() for lm in landmark_enum}

    def _empty_landmarks() -> Dict[str, Dict[str, Optional[float]]]:
        return {
            name: {"x": None, "y": None, "z": None, "visibility": None}
            for name in landmark_keys.values()
        }

    pose_frames: List[Dict[str, Any]] = []

    # Use tracking mode for video sequences
    with mp_pose.Pose(
        static_image_mode=False,
        model_complexity=1,
        smooth_landmarks=True,
        enable_segmentation=False,
        smooth_segmentation=False,
        min_detection_confidence=float(confidence_threshold),
        min_tracking_confidence=float(confidence_threshold),
    ) as pose:
        for i, fr in enumerate(frames_sorted):
            if not isinstance(fr, dict):
                continue

            tms = fr.get("timestamp_ms", None)
            img_bgr = fr.get("image_bgr", None)

            if tms is None or img_bgr is None:
                pose_frames.append(
                    {"timestamp_ms": tms, "landmarks": _empty_landmarks()}
                )
                continue

            # Convert BGR -> RGB for MediaPipe
            try:
                img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            except Exception:
                pose_frames.append(
                    {"timestamp_ms": int(tms), "landmarks": _empty_landmarks()}
                )
                continue

            results = pose.process(img_rgb)

            if results.pose_landmarks is None:
                # No pose detected in this frame
                pose_frames.append(
                    {"timestamp_ms": int(tms), "landmarks": _empty_landmarks()}
                )
                continue

            # Fill all 33 landmarks (normalized image space + visibility)
            lm_out = _empty_landmarks()
            for lm_enum, key in landmark_keys.items():
                try:
                    mp_lm = results.pose_landmarks.landmark[int(lm_enum)]
                    lm_out[key] = {
                        "x": float(mp_lm.x),
                        "y": float(mp_lm.y),
                        "z": float(mp_lm.z),
                        "visibility": float(mp_lm.visibility),
                    }
                except Exception:
                    # Keep None defaults for that landmark
                    pass

            pose_frames.append({"timestamp_ms": int(tms), "landmarks": lm_out})

            # Light periodic progress log
            if (i + 1) % 100 == 0:
                logger.info(
                    f"infer_pose_sequence: processed {i + 1}/{len(frames_sorted)} frames"
                )

    logger.info("infer_pose_sequence: completed pose extraction")
    return pose_frames
