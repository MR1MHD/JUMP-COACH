"""
API routes for baseline creation and management.
"""

import json
import logging
import shutil

# import time
from pathlib import Path
from datetime import datetime
# from typing import Any, Dict, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile, Form

from jumpcoach_app.ml.pipeline.baseline import build_baseline
from jumpcoach_app.ml.pipeline.baseline_manager import (
    active_baseline,
    _is_valid_baseline_artifact,
    resolve_active_baseline_artifact,
)
from jumpcoach_app.log_management.core import (
    save_baseline_to_db,
    update_baseline_name_in_db,
    get_baselines_by_uid,
)
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()


# ── Endpoints ───────────────────────────────────────────────────────


@router.get("/health")
def healthcheck():
    """Simple healthcheck endpoint."""
    return {"status": "True"}


@router.post("/baselines/create")
async def create_baseline(file: UploadFile = File(...), uid: str = Form(...)):
    """
    Receive a video from the frontend, run the baseline creation pipeline,
    and store the result as the active baseline for live comparison.
    """
    if not file.filename.lower().endswith((".mp4", ".avi", ".mov", ".mkv")):
        raise HTTPException(status_code=400, detail="Invalid video file format")

    video_path = None

    try:
        project_root = Path(__file__).resolve().parent.parent.parent.parent
        target_dir = project_root / "outputs" / "baselines"
        target_dir.mkdir(parents=True, exist_ok=True)

        video_path = target_dir / (
            uid + "_" + datetime.now().strftime("%Y%m%d_%H%M%S") + "_baseline.mp4"
        )

        with open(video_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        baseline_model = build_baseline(str(video_path))

        # Store as the active baseline for streaming sessions
        active_baseline["artifact"] = baseline_model
        active_baseline["source"] = file.filename

        # Save to sqlite log_index
        json_path = target_dir / f"{video_path.stem}.json"
        save_baseline_to_db(uid, str(json_path), video_path.stem)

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
        if video_path is not None and video_path.exists():
            try:
                video_path.unlink()
            except Exception:
                pass


@router.post("/baselines/load")
async def set_active_baseline(file: UploadFile = File(...)):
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


@router.get("/baselines/active")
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


class RenameBaselineRequest(BaseModel):
    uid: str
    old_name: str
    new_name: str


@router.put("/baselines/rename")
def rename_baseline(req: RenameBaselineRequest):
    """
    Update the friendly_name of a baseline in the database.
    """
    rows = update_baseline_name_in_db(req.uid, req.old_name, req.new_name)
    if rows == 0:
        raise HTTPException(
            status_code=404, detail="Baseline not found or no changes made"
        )

    return {
        "message": "Baseline renamed successfully",
        "uid": req.uid,
        "new_name": req.new_name,
        "old_name": req.old_name,
    }


@router.get("/baselines/list/{uid}")
def list_baselines(uid: str):
    """
    Get a list of available baselines for a specific uid.
    """
    baselines = get_baselines_by_uid(uid)
    return {"uid": uid, "baselines": baselines}
