"""
Business logic for WebRTC stream processing.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, Dict, Optional

import cv2
from aiortc import RTCPeerConnection
from aiortc.mediastreams import MediaStreamError

from jumpcoach_app.ml.streaming.session import PracticeSessionAnalyzer


logger = logging.getLogger(__name__)
feedback_logger = logging.getLogger("feedback_logger")


class LiveFrameNormalizer:
    """
    Normalize an incoming live/WebRTC frame stream so the backend sees
    a fixed-FPS, fixed-width sequence that more closely matches the local
    get_frames(...) path.
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        """
        Initialize the normalizer with pipeline configuration.
        
        Args:
            config: A dictionary containing pipeline configuration values such as 
                    'fps', 'stream_resize_width', and 'stream_normalize_fps'.
        """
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
        """
        Process a single incoming frame, resize it, and align its timestamp.
        
        Args:
            image_bgr: The incoming video frame in BGR format.
            source_timestamp_ms: The optional source timestamp in milliseconds.
            
        Returns:
            A dictionary containing the normalized timestamp and image, or None
            if the frame should be dropped to maintain the target FPS.
        """
        # 1. Resize the image to the target width (this significantly reduces model inference time later)
        image_bgr = self._resize_to_target_width(image_bgr)

        # 2. Align timestamps, converting them to relative milliseconds offset from the sequence start 0ms
        relative_source_ms = self._get_relative_source_ms(source_timestamp_ms)
        if not self.normalize_fps:
            # If not enforcing target FPS alignment, simply increment the slot index based on the received sequence
            slot_idx = self._last_emitted_slot + 1
        else:
            # Calculate which slot this frame should fall into based on the target FPS expected time block (expected_dt_ms)
            slot_idx = int(relative_source_ms // self.expected_dt_ms)

        # 3. If the computed slot is less than or equal to the last emitted slot, it means it arrived too fast or is a redundant frame, so discard it
        if slot_idx <= self._last_emitted_slot:
            return None

        # 4. Update the latest successfully emitted slot, and lock its absolute timestamp to a standardized discrete time point (eliminating slight random jitters of the camera's own time)
        self._last_emitted_slot = slot_idx
        normalized_timestamp_ms = int(round(slot_idx * self.expected_dt_ms))

        return {
            "timestamp_ms": normalized_timestamp_ms,
            "image_bgr": image_bgr,
        }

    def _get_relative_source_ms(self, source_timestamp_ms: Optional[float]) -> float:
        """
        Calculate the relative temporal offset of a frame from the start of the stream.
        
        Falls back to local machine monotonic time if frames lack source timestamps.
        
        Args:
            source_timestamp_ms: The frame's original timestamp in ms if available.
            
        Returns:
            The relative duration in milliseconds since the stream started.
        """
        if source_timestamp_ms is not None:
            # Use the media time of the first received frame as the starting anchor point
            if self._source_start_ms is None:
                self._source_start_ms = float(source_timestamp_ms)
            return max(0.0, float(source_timestamp_ms) - self._source_start_ms)

        # Fallback: If the frame carries no timestamp at all (often happens with WebRTC packet loss retransmissions or specific protocol clients),
        # use the machine's local monotonic time at the exact moment the frame was received
        arrival_ms = time.monotonic() * 1000.0
        if self._arrival_start_ms is None:
            self._arrival_start_ms = arrival_ms
        return max(0.0, arrival_ms - self._arrival_start_ms)

    def _resize_to_target_width(self, image_bgr):
        """
        Resize the incoming frame to the configured target width while preserving the aspect ratio.
        
        Args:
            image_bgr: The original BGR frame.
            
        Returns:
            The resized BGR frame, or the original frame if no resizing is needed.
        """
        if image_bgr is None or self.target_width <= 0:
            return image_bgr

        height, width = image_bgr.shape[:2]
        if width == self.target_width:
            return image_bgr

        # Calculate the new height while maintaining the original aspect ratio
        scale = self.target_width / float(width)
        target_height = max(2, int(round(height * scale)))
        
        # Forcibly correct the height to be an even number. This is because underlying video stream repackagers for H264/WebRTC often throw alignment segmentation faults when processing oddly dimensioned images
        if target_height % 2 == 1:
            target_height += 1

        # Use INTER_AREA for downscaling to minimize information loss, and INTER_LINEAR for upscaling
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
    
    Tries multiple methods to parse the presentation timestamp (PTS) and time base
    from the raw media frame.
    
    Args:
        frame: The incoming aiortc media frame.
        
    Returns:
        The frame's timestamp in milliseconds, or None if extraction fails.
    """
    try:
        # Preferred method: Many video tracks default to having a .time attribute (in seconds)
        if frame.time is not None:
            return float(frame.time) * 1000.0
    except Exception:
        pass

    try:
        # Alternative method: Calculate true seconds via PTS (Presentation Time Stamp) and time_base
        if frame.pts is not None and frame.time_base is not None:
            return float(frame.pts * frame.time_base) * 1000.0
    except Exception:
        pass

    return None


def get_pipeline_config() -> Dict[str, Any]:
    """
    Load and return the shared pipeline config from pipeline_config.json.
    
    Returns:
        A dictionary representation of the configuration file. Falls back to 
        an empty dictionary if the file cannot be found.
    """
    import pathlib
    import json

    project_root = pathlib.Path(__file__).resolve().parent.parent.parent.parent
    config_path = project_root / "jumpcoach_app" / "pipeline_config.json"
    if not config_path.exists():
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_active_baseline() -> Optional[Dict[str, Any]]:
    """
    Import and return the active baseline artifact from baseline_manager.
    
    Returns:
        The latest active baseline artifact JSON data, or None if not available.
    """
    from jumpcoach_app.ml.pipeline.baseline_manager import (
        resolve_active_baseline_artifact,
    )

    return resolve_active_baseline_artifact()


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
    
    Args:
        shot_frames: The sequence of normalized frames that make up the shot.
        baseline_artifact: The loaded baseline JSON data to compare against.
        config: The globally loaded pipeline configuration.
        shot_id: A unique identifier for the detected shot.
        completed_shot: The complete shot metadata directly from the session analyzer.
        
    Returns:
        A dictionary representing the shot feedback message ready to be sent
        over the WebRTC data channel.
    """
    from jumpcoach_app.ml.pipeline.shot_artifact import build_shot_artifact
    from jumpcoach_app.ml.comparison.compare import compare_artifacts
    from jumpcoach_app.ml.reporting.feedback import generate_feedback

    # Step 1. Package this group of time-smoothed keyframes into a structured single "shot artifact"
    shot_artifact = build_shot_artifact(
        shot_frames=shot_frames,
        config=config,
    )

    # Step 2. Invoke the comparison engine to compute differences between it and the built-in standard master action (baseline) loaded at system startup or requested by client
    comparison = compare_artifacts(
        baseline_artifact=baseline_artifact,
        shot_artifact=shot_artifact,
    )

    # Step 3. Convert the computed abstract 3D data and angle differences into renderable, concrete natural language guidance
    feedback = generate_feedback(comparison)

    # Package the various generated results and their start/end times into a specific WebRTC messenger payload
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


async def process_video_track(
    track,
    pc: RTCPeerConnection,
    feedback_channel: Dict[str, Any],
    baseline_artifact: Dict[str, Any],
    config: Dict[str, Any],
) -> None:
    """
    Process incoming video frames through the full pipeline:
    frame → normalization → segmentation → shot_artifact → compare → feedback
    
    This continuously reads from the track and drives the core ML logic for a session.
    It builds a session analyzer, forwards grouped frames to the background executor
    for comparison, and sends JSON messages via the WebRTC data channel.
    
    Args:
        track: The incoming video MediaStreamTrack.
        pc: The active WebRTC peer connection.
        feedback_channel: A shared dictionary referencing the RTCDataChannel.
        baseline_artifact: The active baseline data used for comparison.
        config: Pipeline configuration loaded from disk.
    """
    # Initialize the entire detection action boundary analysis state machine and the normalizer for frame dropping/decompression
    session = PracticeSessionAnalyzer(config=config)
    normalizer = LiveFrameNormalizer(config=config)

    logger.info("Starting live video processing pipeline.")

    try:
        while True:
            # Continuously block, dead-looping to listen and receive incoming frames fed from the frontend WebRTC video track
            frame = await track.recv()

            # Convert from PyAV memory directly to an OpenCV BGR Numpy Array usable by deep learning models
            image_bgr = frame.to_ndarray(format="bgr24")
            source_timestamp_ms = _extract_frame_time_ms(frame)

            # Let the stream frame dropper attempt to clean this frame (if network fluctuations cause instantaneous dense frames) or rewrite timestamps per rules
            pipeline_frame = normalizer.normalize_frame(
                image_bgr=image_bgr,
                source_timestamp_ms=source_timestamp_ms,
            )

            # If pipeline_frame is None, it means it was determined to be an unnecessary duplicate frame; immediately continue to the next frame
            if pipeline_frame is None:
                continue

            # Toss the cleaned frame into the state machine session; if it doesn't form a complete action, it will be implicitly stored and silently return None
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

            # Note: Image analysis and baseline comparison are very CPU-intensive. If placed in the main coroutine, they would block subsequent stream reception.
            # Here it is placed in the default background thread pool (Thread Pool Executor) to keep the WebRTC live stream smooth.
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

            # After execution, check if the dedicated "data channel" established in WebRTC is still alive
            channel = feedback_channel.get("channel")
            if channel is not None and channel.readyState == "open":
                try:
                    # Serialize the feedback suggestions from the model and push them synchronously back to the frontend to be rendered via the RTC Data Channel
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
        # [CRITICAL] When the track is closed, disconnected, or abruptly ended, perform "settlement and cleanup".
        # Force cleanup of unfinished processing pool, end the session and compute total captured shots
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

        # Notify the frontend that the session has officially ended, so the frontend can display a final Session scorecard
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
