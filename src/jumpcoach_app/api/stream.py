"""
WebRTC streaming endpoint for live shot analysis.

Flow:
1. Client creates a baseline via POST /build_baseline or loads one via
   POST /load_baseline
2. Client establishes a WebRTC connection via POST /offer
3. Client sends video frames through the video track
4. Server normalizes the incoming live stream to the same effective
   frame characteristics used by the local pipeline
5. Server processes each normalized frame through segmentation
6. When a shot completes, the server builds a shot artifact, compares
   it to the baseline, generates feedback, and sends it back through
   a WebRTC data channel named "feedback"

The data channel messages are JSON objects:
- Shot feedback: {"type": "shot_feedback", "shot_id": int, "feedback": [...], ...}
- Session end:   {"type": "session_summary", "total_shots_detected": int}
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, Dict, Optional

import cv2
from aiortc import RTCPeerConnection, RTCSessionDescription
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)
feedback_logger = logging.getLogger("feedback_logger")

router = APIRouter()

# Store active peer connections for cleanup
pcs: set[RTCPeerConnection] = set()


class Offer(BaseModel):
    sdp: str
    type: str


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


def _get_pipeline_config() -> Dict[str, Any]:
    """Load and return the shared pipeline config from pipeline_config.json."""
    import pathlib
    import json

    project_root = pathlib.Path(__file__).resolve().parent.parent.parent.parent
    config_path = project_root / "jumpcoach_app" / "pipeline_config.json"
    if not config_path.exists():
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _get_active_baseline() -> Optional[Dict[str, Any]]:
    """Import and return the active baseline artifact from baseline_manager."""
    from jumpcoach_app.ml.pipeline.baseline_manager import (
        resolve_active_baseline_artifact,
    )

    return resolve_active_baseline_artifact()


@router.post("/offer")
async def offer(params: Offer):
    """
    Handle incoming WebRTC SDP offers from the frontend.

    The backend will use the currently active baseline if one is already
    loaded in memory, or it will auto-load the latest valid baseline
    artifact from outputs/ when available.
    """
    logger.info("Received WebRTC offer.")

    baseline_artifact = _get_active_baseline()
    if baseline_artifact is None:
        raise HTTPException(
            status_code=400,
            detail="No active baseline loaded. Upload/load one or place a valid baseline JSON in outputs/.",
        )

    config = _get_pipeline_config()

    pc = RTCPeerConnection()
    pcs.add(pc)

    feedback_channel: Dict[str, Any] = {"channel": None}

    @pc.on("iceconnectionstatechange")
    async def on_iceconnectionstatechange():
        state = pc.iceConnectionState
        logger.info("ICE connection state: %s", state)

        if state in ("failed", "closed"):
            await _cleanup_connection(pc)

    @pc.on("datachannel")
    def on_datachannel(channel):
        logger.info("Data channel received: %s", channel.label)
        feedback_channel["channel"] = channel

        @channel.on("message")
        def on_message(message):
            logger.debug("Data channel message received: %s", message)

    @pc.on("track")
    def on_track(track):
        logger.info("Track %s received", track.kind)

        if track.kind == "video":

            @track.on("ended")
            async def on_ended():
                logger.info("Video track ended")

            asyncio.ensure_future(
                _process_video_track(
                    track=track,
                    pc=pc,
                    feedback_channel=feedback_channel,
                    baseline_artifact=baseline_artifact,
                    config=config,
                )
            )

    try:
        offer_sdp = RTCSessionDescription(sdp=params.sdp, type=params.type)
        await pc.setRemoteDescription(offer_sdp)

        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)

        return {
            "sdp": pc.localDescription.sdp,
            "type": pc.localDescription.type,
        }

    except Exception as e:
        logger.error("Error handling offer: %s", e)
        await _cleanup_connection(pc)
        raise HTTPException(status_code=500, detail=str(e))


async def _process_video_track(
    track,
    pc: RTCPeerConnection,
    feedback_channel: Dict[str, Any],
    baseline_artifact: Dict[str, Any],
    config: Dict[str, Any],
) -> None:
    """
    Process incoming video frames through the full pipeline:
    frame → normalization → segmentation → shot_artifact → compare → feedback
    """
    from aiortc.mediastreams import MediaStreamError
    from jumpcoach_app.ml.streaming.session import PracticeSessionAnalyzer

    session = PracticeSessionAnalyzer(config=config)
    normalizer = LiveFrameNormalizer(config=config)

    logger.info("Starting live video processing pipeline.")

    try:
        while True:
            frame = await track.recv()

            image_bgr = frame.to_ndarray(format="bgr24")
            source_timestamp_ms = _extract_frame_time_ms(frame)

            pipeline_frame = normalizer.normalize_frame(
                image_bgr=image_bgr,
                source_timestamp_ms=source_timestamp_ms,
            )

            if pipeline_frame is None:
                continue

            completed_shot = session.add_frame(pipeline_frame)

            if completed_shot is None:
                continue

            shot_id = completed_shot["shot_id"]
            shot_frames = completed_shot["frames"]

            logger.info(
                "Shot completed from stream. shot_id=%s frames=%s",
                shot_id,
                len(shot_frames),
            )

            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                _process_completed_shot,
                shot_frames,
                baseline_artifact,
                config,
                shot_id,
                completed_shot,
            )

            channel = feedback_channel.get("channel")
            if channel is not None and channel.readyState == "open":
                try:
                    message = json.dumps(result, default=str)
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

    except MediaStreamError:
        logger.info("Video track ended (stream closed).")
    except Exception as e:
        logger.exception("Error during video track processing: %s", e)

    finally:
        session_summary = session.finalize_session()
        total_detected = session_summary.get("total_shots_detected", 0)

        logger.info(
            "Stream session finalized. total_shots_detected=%s",
            total_detected,
        )

        feedback_logger.info(
            "Session complete. Total shots detected: %s", total_detected
        )
        feedback_logger.info("======================================")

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


def _process_completed_shot(
    shot_frames,
    baseline_artifact: Dict[str, Any],
    config: Dict[str, Any],
    shot_id: int,
    completed_shot: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Build shot artifact, compare to baseline, generate feedback.
    This runs in a thread executor to avoid blocking the event loop.
    """
    from jumpcoach_app.ml.pipeline.shot_artifact import build_shot_artifact
    from jumpcoach_app.ml.comparison.compare import compare_artifacts
    from jumpcoach_app.ml.reporting.feedback import generate_feedback

    shot_artifact = build_shot_artifact(
        shot_frames=shot_frames,
        config=config,
    )

    comparison = compare_artifacts(
        baseline_artifact=baseline_artifact,
        shot_artifact=shot_artifact,
    )

    feedback = generate_feedback(comparison)

    result = {
        "type": "shot_feedback",
        "shot_id": shot_id,
        "start_timestamp_ms": completed_shot.get("start_timestamp_ms"),
        "end_timestamp_ms": completed_shot.get("end_timestamp_ms"),
        "feedback": feedback,
        "comparison_summary": comparison.get("summary", {}),
    }

    logger.info(
        "Shot %s processed. feedback_count=%s",
        shot_id,
        len(feedback),
    )

    feedback_logger.info("Shot %s", shot_id)

    if feedback:
        feedback_logger.info("Feedback:")
        for item in feedback:
            feedback_logger.info("  - %s", item)
    else:
        feedback_logger.info("Feedback: none")

    feedback_logger.info("--------------------------------------")

    return result


async def _cleanup_connection(pc: RTCPeerConnection) -> None:
    """Close and remove a peer connection."""
    try:
        await pc.close()
    except Exception:
        pass
    pcs.discard(pc)
