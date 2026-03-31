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
import logging
from typing import Any, Dict, Optional

from aiortc import RTCPeerConnection, RTCSessionDescription, RTCConfiguration, RTCIceServer
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from jumpcoach_app.ml.streaming.webrtc import (
    get_pipeline_config,
    get_active_baseline,
    process_video_track,
)

logger = logging.getLogger(__name__)
feedback_logger = logging.getLogger("feedback_logger")

router = APIRouter()

# Store active peer connections for cleanup
pcs: set[RTCPeerConnection] = set()


class Offer(BaseModel):
    sdp: str
    type: str
    uid: Optional[str] = None
    baseline_name: Optional[str] = None


@router.post("/streams/offer")
async def offer(params: Offer):
    """
    Handle incoming WebRTC SDP offers from the frontend.

    The backend will use the currently active baseline if one is already
    loaded in memory, or it will auto-load the latest valid baseline
    artifact from outputs/ when available.
    """
    logger.info(
        "Received WebRTC offer for uid: %s, baseline_name: %s",
        params.uid,
        params.baseline_name,
    )

    baseline_artifact = get_active_baseline(params.uid, params.baseline_name)
    if baseline_artifact is None:
        raise HTTPException(
            status_code=400,
            detail="No active baseline loaded. Upload/load one or place a valid baseline JSON in outputs/.",
        )

    logger.info("uid: %s", params.uid)
    logger.info("baseline_name: %s", params.baseline_name)
    logger.info("Baseline loaded from %s", baseline_artifact.get("source"))

    config = get_pipeline_config()

    pc = RTCPeerConnection(
        configuration=RTCConfiguration(
            iceServers=[RTCIceServer(urls="stun:stun.l.google.com:19302")]
        )
    )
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
                process_video_track(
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


async def _cleanup_connection(pc: RTCPeerConnection) -> None:
    """Close and remove a peer connection."""
    try:
        await pc.close()
    except Exception:
        pass
    pcs.discard(pc)
