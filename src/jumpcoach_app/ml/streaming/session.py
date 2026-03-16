from __future__ import annotations

from collections import deque
from copy import deepcopy
from typing import Any, Deque, Dict, List, Optional
import logging

from jumpcoach_app.ml.streaming.segmentation import MotionShotSegmenter

logger = logging.getLogger(__name__)


class PracticeSessionAnalyzer:
    """
    Stateful controller for a practice session.

    Responsibilities:
    - accept frames incrementally
    - maintain a pre-roll buffer
    - start a shot window when segmentation says a shot has started
    - continue buffering while the shot is active
    - emit a completed shot window when segmentation says the shot is complete

    This class is intentionally limited to session/shot buffering logic.
    Downstream processing (artifact creation, comparison, feedback) will be
    connected later.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}

        self.pre_roll_frames = int(self.config.get("pre_roll_frames", 15))
        self.min_forced_shot_frames = int(self.config.get("min_forced_shot_frames", 10))

        self.segmenter = MotionShotSegmenter(self.config)

        self._pre_buffer: Deque[Dict[str, Any]] = deque(maxlen=self.pre_roll_frames)
        self._current_shot_frames: List[Dict[str, Any]] = []
        self._current_shot_timestamps: set[int] = set()

        self.completed_shots: List[Dict[str, Any]] = []
        self.shot_counter = 0

    def add_frame(self, frame: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Add a frame to the session.

        :param frame: frame record with:
            {
                "timestamp_ms": int,
                "image_bgr": numpy.ndarray
            }

        :return:
            None if no shot completed on this frame,
            otherwise a completed shot record:
            {
                "shot_id": int,
                "frames": [...],
                "start_timestamp_ms": int | None,
                "end_timestamp_ms": int | None,
                "forced_completion": bool,
                "segmenter_debug": {...}
            }
        """
        self._validate_frame(frame)

        # Keep a copy in the pre-roll buffer before segmentation updates.
        buffered_frame = self._copy_frame_record(frame)
        self._pre_buffer.append(buffered_frame)

        decision = self.segmenter.update(frame)

        if decision["shot_started"] and not self._current_shot_frames:
            self._start_new_shot_from_prebuffer()

        if self.segmenter.is_shot_active and self._current_shot_frames:
            self._append_frame_to_current_shot(frame)

        if decision["shot_completed"] and self._current_shot_frames:
            completed_shot = self._finalize_current_shot(
                forced_completion=False,
                segmenter_debug=decision,
            )
            return completed_shot

        return None

    def finalize_session(self) -> Dict[str, Any]:
        """
        Finalize the session when the frame source ends.

        If a shot is still in progress and enough frames have been accumulated,
        it is emitted as a forced completion.

        :return: basic session summary
        """
        if (
            self._current_shot_frames
            and len(self._current_shot_frames) >= self.min_forced_shot_frames
        ):
            forced_shot = self._finalize_current_shot(
                forced_completion=True,
                segmenter_debug={
                    "reason": "source_ended",
                    "state": self.segmenter.state,
                },
            )
            logger.info(
                "Forced completion emitted for final partial shot: shot_id=%s",
                forced_shot["shot_id"],
            )

        summary = {
            "total_shots_detected": len(self.completed_shots),
            "session_complete": True,
        }
        logger.info(
            "Practice session finalized. total_shots_detected=%s",
            summary["total_shots_detected"],
        )
        return summary

    def reset(self) -> None:
        """Reset the analyzer to a clean session state."""
        self.segmenter.reset()
        self._pre_buffer.clear()
        self._current_shot_frames.clear()
        self._current_shot_timestamps.clear()
        self.completed_shots.clear()
        self.shot_counter = 0
        logger.info("PracticeSessionAnalyzer reset.")

    def _start_new_shot_from_prebuffer(self) -> None:
        self._current_shot_frames = []
        self._current_shot_timestamps = set()

        for frame in self._pre_buffer:
            self._append_frame_to_current_shot(frame)

        logger.info(
            "Started new shot window from pre-buffer with %s frames.",
            len(self._current_shot_frames),
        )

    def _append_frame_to_current_shot(self, frame: Dict[str, Any]) -> None:
        timestamp_ms = int(frame["timestamp_ms"])
        if timestamp_ms in self._current_shot_timestamps:
            return

        copied = self._copy_frame_record(frame)
        self._current_shot_frames.append(copied)
        self._current_shot_timestamps.add(timestamp_ms)

    def _finalize_current_shot(
        self,
        forced_completion: bool,
        segmenter_debug: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self.shot_counter += 1

        frames = self._current_shot_frames
        start_ts = frames[0]["timestamp_ms"] if frames else None
        end_ts = frames[-1]["timestamp_ms"] if frames else None

        completed_shot = {
            "shot_id": self.shot_counter,
            "frames": deepcopy(frames),
            "start_timestamp_ms": start_ts,
            "end_timestamp_ms": end_ts,
            "forced_completion": forced_completion,
            "segmenter_debug": segmenter_debug or {},
        }

        self.completed_shots.append(completed_shot)

        logger.info(
            "Completed shot emitted. shot_id=%s frames=%s start=%s end=%s forced=%s",
            completed_shot["shot_id"],
            len(completed_shot["frames"]),
            completed_shot["start_timestamp_ms"],
            completed_shot["end_timestamp_ms"],
            completed_shot["forced_completion"],
        )

        self._current_shot_frames = []
        self._current_shot_timestamps.clear()
        self.segmenter.reset_for_next_shot()

        return completed_shot

    @staticmethod
    def _copy_frame_record(frame: Dict[str, Any]) -> Dict[str, Any]:
        # Preserve the frame image reference; do not deep-copy numpy arrays.
        return {
            "timestamp_ms": int(frame["timestamp_ms"]),
            "image_bgr": frame["image_bgr"],
        }

    @staticmethod
    def _validate_frame(frame: Dict[str, Any]) -> None:
        if not isinstance(frame, dict):
            raise TypeError("frame must be a dict")

        if "timestamp_ms" not in frame:
            raise KeyError("frame is missing 'timestamp_ms'")

        if "image_bgr" not in frame:
            raise KeyError("frame is missing 'image_bgr'")
