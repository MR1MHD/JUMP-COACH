from __future__ import annotations

from typing import Any, Dict, Optional
import logging

import numpy as np

logger = logging.getLogger(__name__)


class MotionShotSegmenter:
    """
    Lightweight motion-based shot segmenter.

    State machine:
    - WAITING_FOR_SHOT: no active shot yet
    - TRACKING_SHOT: shot motion has started and frames should be buffered

    The segmenter uses frame-to-frame motion magnitude to:
    - decide when motion has ramped up enough to start a shot
    - decide when motion has settled enough to end a shot

    This is a practical first-pass segmenter for architecture validation.
    """

    WAITING_FOR_SHOT = "WAITING_FOR_SHOT"
    TRACKING_SHOT = "TRACKING_SHOT"

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}

        # Motion thresholds
        self.start_motion_threshold = float(self.config.get("start_motion_threshold", 8.0))
        self.active_motion_threshold = float(self.config.get("active_motion_threshold", 6.0))
        self.stillness_threshold = float(self.config.get("stillness_threshold", 2.5))

        # Temporal rules
        self.start_consecutive_frames = int(self.config.get("start_consecutive_frames", 3))
        self.still_consecutive_frames = int(self.config.get("still_consecutive_frames", 8))
        self.min_shot_duration_ms = int(self.config.get("min_shot_duration_ms", 600))
        self.max_shot_duration_ms = int(self.config.get("max_shot_duration_ms", 4000))
        self.post_motion_hold_ms = int(self.config.get("post_motion_hold_ms", 350))

        # Motion computation settings
        self.downsample_stride = int(self.config.get("downsample_stride", 8))

        self.reset()

    @property
    def is_shot_active(self) -> bool:
        return self.state == self.TRACKING_SHOT

    def update(self, frame: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update the segmenter with one new frame.

        :param frame: frame record with timestamp_ms and image_bgr
        :return: decision dict
        """
        timestamp_ms = int(frame["timestamp_ms"])
        image_bgr = frame["image_bgr"]

        motion_score = self._compute_motion_score(image_bgr)

        shot_started = False
        shot_completed = False
        completion_reason: Optional[str] = None

        if self.state == self.WAITING_FOR_SHOT:
            if motion_score >= self.start_motion_threshold:
                self._high_motion_run += 1
            else:
                self._high_motion_run = 0

            if self._high_motion_run >= self.start_consecutive_frames:
                self.state = self.TRACKING_SHOT
                self.shot_start_timestamp_ms = timestamp_ms
                self.last_active_motion_timestamp_ms = timestamp_ms
                self._low_motion_run = 0
                shot_started = True

                logger.info(
                    "Shot start detected at %s ms (motion_score=%.3f).",
                    timestamp_ms,
                    motion_score,
                )

        elif self.state == self.TRACKING_SHOT:
            if motion_score >= self.active_motion_threshold:
                self.last_active_motion_timestamp_ms = timestamp_ms
                self._low_motion_run = 0
            elif motion_score <= self.stillness_threshold:
                self._low_motion_run += 1
            else:
                self._low_motion_run = 0

            elapsed_ms = 0
            if self.shot_start_timestamp_ms is not None:
                elapsed_ms = timestamp_ms - self.shot_start_timestamp_ms

            post_motion_elapsed_ms = 0
            if self.last_active_motion_timestamp_ms is not None:
                post_motion_elapsed_ms = timestamp_ms - self.last_active_motion_timestamp_ms

            if (
                elapsed_ms >= self.min_shot_duration_ms
                and self._low_motion_run >= self.still_consecutive_frames
                and post_motion_elapsed_ms >= self.post_motion_hold_ms
            ):
                shot_completed = True
                completion_reason = "motion_settled"

            elif elapsed_ms >= self.max_shot_duration_ms:
                shot_completed = True
                completion_reason = "max_duration_reached"

            if shot_completed:
                logger.info(
                    "Shot completion detected at %s ms (reason=%s, motion_score=%.3f).",
                    timestamp_ms,
                    completion_reason,
                    motion_score,
                )

        decision = {
            "shot_started": shot_started,
            "shot_completed": shot_completed,
            "reason": completion_reason,
            "state": self.state,
            "motion_score": float(round(motion_score, 4)),
            "shot_start_timestamp_ms": self.shot_start_timestamp_ms,
            "last_active_motion_timestamp_ms": self.last_active_motion_timestamp_ms,
        }

        return decision

    def reset_for_next_shot(self) -> None:
        """
        Reset shot-specific tracking while preserving the previous frame so that
        motion continuity between consecutive shots still works.
        """
        self.state = self.WAITING_FOR_SHOT
        self.shot_start_timestamp_ms = None
        self.last_active_motion_timestamp_ms = None
        self._high_motion_run = 0
        self._low_motion_run = 0

    def reset(self) -> None:
        """Reset the full segmenter state."""
        self.state = self.WAITING_FOR_SHOT
        self.prev_processed_frame: Optional[np.ndarray] = None
        self.shot_start_timestamp_ms: Optional[int] = None
        self.last_active_motion_timestamp_ms: Optional[int] = None
        self._high_motion_run = 0
        self._low_motion_run = 0

    def _compute_motion_score(self, image_bgr: np.ndarray) -> float:
        """
        Compute a simple frame-to-frame motion score using mean absolute pixel
        difference on a downsampled grayscale representation.
        """
        current = self._preprocess_frame(image_bgr)

        if self.prev_processed_frame is None:
            self.prev_processed_frame = current
            return 0.0

        diff = np.abs(current.astype(np.float32) - self.prev_processed_frame.astype(np.float32))
        motion_score = float(np.mean(diff))

        self.prev_processed_frame = current
        return motion_score

    def _preprocess_frame(self, image_bgr: np.ndarray) -> np.ndarray:
        """
        Downsample and convert to grayscale-like 2D array for fast motion scoring.
        """
        if image_bgr is None:
            raise ValueError("image_bgr cannot be None")

        if not isinstance(image_bgr, np.ndarray):
            raise TypeError("image_bgr must be a numpy.ndarray")

        if image_bgr.ndim == 2:
            gray = image_bgr
        elif image_bgr.ndim == 3:
            gray = np.mean(image_bgr, axis=2)
        else:
            raise ValueError("image_bgr must have 2 or 3 dimensions")

        stride = max(1, self.downsample_stride)
        gray_small = gray[::stride, ::stride]

        return gray_small.astype(np.float32)