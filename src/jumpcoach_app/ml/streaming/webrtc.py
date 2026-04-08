"""
Business logic for WebRTC stream processing.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Optional

import cv2
from aiortc import RTCPeerConnection
from aiortc.mediastreams import MediaStreamError

from jumpcoach_app.ml.streaming.session import PracticeSessionAnalyzer


logger = logging.getLogger(__name__)


# ── Session feedback store ──────────────────────────────────────────
# Persists after the stream ends so the summary endpoint can access it.
# Overwritten at the start of each new streaming session.

latest_session_store: Dict[str, Any] = {
    "total_shots_detected": 0,
    "shots": [],
    "session_complete": False,
}
active_sessions_store: Dict[str, Dict[str, Any]] = {}


def get_latest_session_store() -> Dict[str, Any]:
    """Return the latest session's accumulated feedback data."""
    return latest_session_store


def get_session_store(uid: str) -> Optional[Dict[str, Any]]:
    """Return a specific user's accumulated feedback data."""
    return active_sessions_store.get(uid)


class LiveFrameNormalizer:
    """
    Normalize an incoming live/WebRTC frame stream so the backend sees
    a fixed-FPS, fixed-width sequence that more closely matches the local
    get_frames(...) path.
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        self.target_fps = max(1, int(config.get("fps", 30)))
        self.expected_dt_ms = 1000.0 / float(self.target_fps)
        self.target_width = int(config.get("stream_resize_width", 640))
        self.normalize_fps = bool(config.get("stream_normalize_fps", True))

        self._source_start_ms: Optional[float] = None
        self._arrival_start_ms: Optional[float] = None
        self._last_emitted_slot: int = -1

    def normalize_frame(
        self,
        image_bgr,
        source_timestamp_ms: Optional[float],
    ) -> Optional[Dict[str, Any]]:
        image_bgr = self._resize_to_target_width(image_bgr)

        relative_source_ms = self._get_relative_source_ms(source_timestamp_ms)
        if not self.normalize_fps:
            slot_idx = self._last_emitted_slot + 1
        else:
            slot_idx = int(relative_source_ms // self.expected_dt_ms)

        if slot_idx <= self._last_emitted_slot:
            return None

        self._last_emitted_slot = slot_idx
        normalized_timestamp_ms = int(round(slot_idx * self.expected_dt_ms))

        return {
            "timestamp_ms": normalized_timestamp_ms,
            "image_bgr": image_bgr,
        }

    def _get_relative_source_ms(self, source_timestamp_ms: Optional[float]) -> float:
        if source_timestamp_ms is not None:
            if self._source_start_ms is None:
                self._source_start_ms = float(source_timestamp_ms)
            return max(0.0, float(source_timestamp_ms) - self._source_start_ms)

        arrival_ms = time.monotonic() * 1000.0
        if self._arrival_start_ms is None:
            self._arrival_start_ms = arrival_ms
        return max(0.0, arrival_ms - self._arrival_start_ms)

    def _resize_to_target_width(self, image_bgr):
        if image_bgr is None or self.target_width <= 0:
            return image_bgr

        height, width = image_bgr.shape[:2]
        if width == self.target_width:
            return image_bgr

        scale = self.target_width / float(width)
        target_height = max(2, int(round(height * scale)))
        if target_height % 2 == 1:
            target_height += 1

        interpolation = (
            cv2.INTER_AREA if self.target_width < width else cv2.INTER_LINEAR
        )
        return cv2.resize(
            image_bgr,
            (self.target_width, target_height),
            interpolation=interpolation,
        )


def _extract_frame_time_ms(frame) -> Optional[float]:
    """
    Best-effort source timestamp extraction from aiortc / PyAV frames.
    """
    try:
        if frame.time is not None:
            return float(frame.time) * 1000.0
    except Exception:
        pass

    try:
        if frame.pts is not None and frame.time_base is not None:
            return float(frame.pts * frame.time_base) * 1000.0
    except Exception:
        pass

    return None


def get_pipeline_config() -> Dict[str, Any]:
    """
    Load and return the shared pipeline config from pipeline_config.json.
    """
    import pathlib

    project_root = pathlib.Path(__file__).resolve().parent.parent.parent.parent
    config_path = project_root / "jumpcoach_app" / "pipeline_config.json"
    if not config_path.exists():
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_active_baseline(
    uid: Optional[str] = None, baseline_name: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Import and return the active baseline artifact from baseline_manager.
    """
    from jumpcoach_app.ml.pipeline.baseline_manager import (
        resolve_active_baseline_artifact,
    )

    return resolve_active_baseline_artifact(uid, baseline_name)


def _process_completed_shot(
    shot_frames,
    baseline_artifact: Dict[str, Any],
    config: Dict[str, Any],
    shot_id: int,
    completed_shot: Dict[str, Any],
    uid_logger: logging.Logger,
) -> Dict[str, Any]:
    """
    Build shot artifact, compare to baseline, generate feedback.
    This runs in a thread executor to avoid blocking the event loop.

    Returns a dict with:
    - "feedback": prioritized TTS messages (max 1 per phase)
    - "all_feedback": complete structured feedback list
    - "comparison": per-keyframe comparison data (for session scoring)
    """
    from jumpcoach_app.ml.pipeline.shot_artifact import build_shot_artifact
    from jumpcoach_app.ml.comparison.compare import compare_artifacts
    from jumpcoach_app.ml.reporting.feedback import (
        generate_feedback_structured,
        prioritize_feedback,
    )

    shot_artifact = build_shot_artifact(
        shot_frames=shot_frames,
        config=config,
    )

    comparison = compare_artifacts(
        baseline_artifact=baseline_artifact,
        shot_artifact=shot_artifact,
    )

    all_structured = generate_feedback_structured(comparison)
    prioritized = prioritize_feedback(all_structured, max_per_phase=1)

    tts_messages = [item["message"] for item in prioritized]
    all_messages = [item["message"] for item in all_structured]

    result = {
        "type": "shot_feedback",
        "shot_id": shot_id,
        "start_timestamp_ms": completed_shot.get("start_timestamp_ms"),
        "end_timestamp_ms": completed_shot.get("end_timestamp_ms"),
        "feedback": tts_messages,
        "all_feedback": all_structured,
        "comparison": comparison.get("comparison", {}),
        "comparison_summary": comparison.get("summary", {}),
    }

    logger.info(
        "Shot %s processed. total_feedback=%s tts_feedback=%s",
        shot_id,
        len(all_structured),
        len(prioritized),
    )

    uid_logger.info("Shot %s", shot_id)

    if all_messages:
        uid_logger.info("All feedback (%s items):", len(all_messages))
        for item in all_messages:
            uid_logger.info("  - %s", item)
        uid_logger.info("TTS feedback (%s items):", len(tts_messages))
        for item in tts_messages:
            uid_logger.info("  * %s", item)
    else:
        uid_logger.info("Feedback: none")

    uid_logger.info("--------------------------------------")

    return result


async def process_video_track(
    track,
    pc: RTCPeerConnection,
    feedback_channel: Dict[str, Any],
    baseline_artifact: Dict[str, Any],
    config: Dict[str, Any],
    uid: str,
) -> None:
    """
    Process incoming video frames through the full pipeline.
    Accumulates all feedback and comparison data in the module-level session store.
    """
    active_sessions_store[uid] = {
        "total_shots_detected": 0,
        "shots": [],
        "session_complete": False,
    }

    # Reset store for new session
    latest_session_store = {
        "total_shots_detected": 0,
        "shots": [],
        "session_complete": False,
    }

    session = PracticeSessionAnalyzer(config=config)
    normalizer = LiveFrameNormalizer(config=config)
    session_executor = ThreadPoolExecutor(
        max_workers=2, thread_name_prefix=f"session-{uid}"
    )

    from jumpcoach_app.log_management.core import setup_feedback_logger_for_uid
    uid_logger = setup_feedback_logger_for_uid(uid)

    def _process_frame_sync(f, src_ts):
        img_bgr = f.to_ndarray(format="bgr24")
        p_frame = normalizer.normalize_frame(
            image_bgr=img_bgr,
            source_timestamp_ms=src_ts,
        )
        if p_frame is None:
            return None
        return session.add_frame(p_frame)

    async def _handle_shot_async(shot_id, shot_frames, completed_shot):
        """Process a completed shot in the background without blocking frame reception."""
        try:
            result = await loop.run_in_executor(
                session_executor,
                _process_completed_shot,
                shot_frames,
                baseline_artifact,
                config,
                shot_id,
                completed_shot,
                uid_logger,
            )

            # Accumulate in session store
            active_sessions_store[uid]["shots"].append(
                {
                    "shot_id": result["shot_id"],
                    "all_feedback": result.get("all_feedback", []),
                    "tts_feedback": result.get("feedback", []),
                    "comparison": result.get("comparison", {}),
                }
            )

            # Send feedback via data channel
            channel_message = {
                "type": result["type"],
                "shot_id": result["shot_id"],
                "start_timestamp_ms": result.get("start_timestamp_ms"),
                "end_timestamp_ms": result.get("end_timestamp_ms"),
                "feedback": result["feedback"],
            }

            channel = feedback_channel.get("channel")
            if channel is not None and channel.readyState == "open":
                try:
                    message = json.dumps(channel_message, default=str)
                    channel.send(message)
                    logger.info("Feedback sent for shot %s via data channel.", shot_id)
                except Exception as e:
                    logger.error("Failed to send feedback via data channel: %s", e)
            else:
                logger.warning(
                    "Data channel not available for shot %s feedback. Channel state: %s",
                    shot_id,
                    channel.readyState if channel else "no channel",
                )
        except Exception as e:
            logger.exception("Error processing shot %s: %s", shot_id, e)

    logger.info("Starting live video processing pipeline. uid=%s", uid)

    pending_shot_tasks = []
    loop = asyncio.get_event_loop()

    try:
        while True:
            frame = await track.recv()
            source_timestamp_ms = _extract_frame_time_ms(frame)

            completed_shot = await loop.run_in_executor(
                session_executor,
                _process_frame_sync,
                frame,
                source_timestamp_ms,
            )

            if completed_shot is None:
                continue

            shot_id = completed_shot["shot_id"]
            shot_frames = completed_shot["frames"]

            logger.info(
                "Shot completed from stream. shot_id=%s frames=%s",
                shot_id,
                len(shot_frames),
            )

            # Fire off shot processing without blocking frame reception
            task = asyncio.ensure_future(
                _handle_shot_async(shot_id, shot_frames, completed_shot)
            )
            pending_shot_tasks.append(task)

    except MediaStreamError:
        logger.info("Video track ended (stream closed).")
    except Exception as e:
        logger.exception("Error during video track processing: %s", e)

    finally:
        # Wait for any in-flight shot processing to finish
        if pending_shot_tasks:
            await asyncio.gather(*pending_shot_tasks, return_exceptions=True)

        session_summary = session.finalize_session()
        total_detected = session_summary.get("total_shots_detected", 0)

        # Finalize the session store
        latest_session_store["total_shots_detected"] = total_detected
        latest_session_store["session_complete"] = True

        if uid in active_sessions_store:
            active_sessions_store[uid]["total_shots_detected"] = total_detected
            active_sessions_store[uid]["session_complete"] = True

        logger.info(
            "Stream session finalized. total_shots_detected=%s",
            total_detected,
        )

        uid_logger.info(
            "Session complete. Total shots detected: %s", total_detected
        )
        uid_logger.info("======================================")

        channel = feedback_channel.get("channel")
        if channel is not None and channel.readyState == "open":
            try:
                summary_msg = json.dumps(
                    {
                        "type": "session_summary",
                        "total_shots_detected": total_detected,
                        "session_complete": True,
                    },
                    default=str,
                )
                channel.send(summary_msg)
            except Exception:
                pass

        session_executor.shutdown(wait=False)
