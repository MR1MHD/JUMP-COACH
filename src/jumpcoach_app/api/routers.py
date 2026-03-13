"""
API routes for baseline creation and management.
"""

import json
import logging
import shutil
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile

from jumpcoach_app.ml.pipeline.baseline import build_baseline
from jumpcoach_app.ml.pipeline.baseline_manager import (
    active_baseline,
    _is_valid_baseline_artifact,
    resolve_active_baseline_artifact,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Pipeline config ─────────────────────────────────────────────────
# Shared config used by both baseline creation and streaming sessions.
PIPELINE_CONFIG = {
    "fps": 30,
    "confidence_threshold": 0.5,
    "pre_roll_frames": 45,

    # Segmentation v3 parameters (defaults are baked into the segmenter,
    # but explicit here for visibility)
    "segmentation_min_visibility": 0.30,
    "ema_alpha": 0.35,
    "side_history_window": 20,

    # Velocity normalization
    "dt_clamp_low": 0.75,
    "dt_clamp_high": 1.25,

    "ascend_wrist_vel_min": 0.15,
    "ascend_elbow_vel_min": 2.0,
    "ascend_elbow_angle_alt_min": 85.0,
    "ascend_frames_required": 2,

    "apex_settle_frames": 3,
    "apex_wrist_above_shoulder_margin": -0.02,
    "apex_elbow_angle_min": 80.0,
    "apex_knee_angle_min": 90.0,
    "apex_min_wrist_excursion": 0.03,
    "ascent_stall_timeout_ms": 400,
    "max_ascent_duration_ms": 3000,

    "start_backfill_ms": 200,
    "history_buffer_size": 45,

    "require_reset_between_shots": True,
    "reset_wrist_below_shoulder_margin": 0.01,
    "reset_elbow_angle_max": 130.0,
    "reset_frames_required": 3,

    "min_release_to_end_ms": 80,
    "min_tracking_duration_for_apex_ms": 320,
    "follow_frames_required": 2,
    "wrist_peak_drop_tolerance": 0.006,
    "elbow_peak_tolerance_deg": 2.0,
    "knee_peak_tolerance_deg": 2.0,
    "peak_settle_frames": 3,

    "cooldown_ms": 500,
    "max_tracking_duration_ms": 1800,
    "tracking_missing_pose_grace_ms": 250,
    "ascending_missing_pose_grace_ms": 150,

    # Live-stream normalization so the backend behaves like the local runner.
    "stream_resize_width": 640,
    "stream_normalize_fps": True,
}


# ── Endpoints ───────────────────────────────────────────────────────

@router.get("/health")
def healthcheck():
    """Simple healthcheck endpoint."""
    return {"status": "True"}


@router.post("/build_baseline")
async def process_video(file: UploadFile = File(...)):
    """
    Receive a video from the frontend, run the baseline creation pipeline,
    and store the result as the active baseline for live comparison.
    """
    if not file.filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv")):
        raise HTTPException(status_code=400, detail="Invalid video file format")

    temp_video_path = None

    try:
        project_root = Path(__file__).resolve().parent.parent.parent.parent
        target_dir = project_root / "testVideo" / "temp"
        target_dir.mkdir(parents=True, exist_ok=True)

        temp_video_path = target_dir / file.filename

        with open(temp_video_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        baseline_model = build_baseline(str(temp_video_path), PIPELINE_CONFIG)

        # Store as the active baseline for streaming sessions
        active_baseline["artifact"] = baseline_model
        active_baseline["source"] = file.filename

        logger.info(
            "Baseline created and set as active. source=%s",
            file.filename,
        )

        return {
            "message": "Baseline created successfully",
            "baseline_model": baseline_model,
            "active_baseline_source": file.filename,
        }

    except Exception as e:
        logger.exception("Error during baseline creation")
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if temp_video_path is not None and temp_video_path.exists():
            try:
                temp_video_path.unlink()
            except Exception:
                pass


@router.post("/load_baseline")
async def load_baseline(file: UploadFile = File(...)):
    """
    Load a previously created baseline JSON artifact and set it as
    the active baseline for live comparison.
    """
    if not file.filename.lower().endswith(".json"):
        raise HTTPException(status_code=400, detail="Expected a .json file")

    try:
        content = await file.read()
        artifact = json.loads(content)

        if not _is_valid_baseline_artifact(artifact):
            raise HTTPException(
                status_code=400,
                detail="JSON does not contain a valid baseline artifact.",
            )

        active_baseline["artifact"] = artifact
        active_baseline["source"] = file.filename

        logger.info(
            "Baseline loaded from JSON and set as active. source=%s",
            file.filename,
        )

        return {
            "message": "Baseline loaded successfully",
            "active_baseline_source": file.filename,
        }

    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Could not parse JSON file")
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error loading baseline")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/active_baseline")
def get_active_baseline():
    """
    Check whether an active baseline is loaded and return its metadata.
    Auto-load from outputs/ if available.
    """
    artifact = resolve_active_baseline_artifact()
    if artifact is None:
        return {
            "active": False,
            "source": None,
        }

    return {
        "active": True,
        "source": active_baseline["source"],
    }