"""
Baseline state management for live comparisons and caching.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from jumpcoach_app.log_management.core import get_baseline_path_from_db

logger = logging.getLogger(__name__)

# ── Shared baseline store ───────────────────────────────────────────
# The most recently created or loaded baseline artifact is stored here
# so that stream.py can access it for live comparison.
# In a multi-user production system this would be per-session storage,
# but for single-user testing/development this is sufficient.
active_baseline = {
    "artifact": None,
    "source": None,
}

active_baselines_store: dict[str, dict] = {}

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent.parent
OUTPUTS_DIR = PROJECT_ROOT / "outputs" / "baselines"


def _is_valid_baseline_artifact(artifact: Any) -> bool:
    if not isinstance(artifact, dict):
        return False

    baseline = artifact.get("baseline")
    if not isinstance(baseline, dict):
        return False

    keyframes = baseline.get("keyframes")
    if not isinstance(keyframes, dict):
        return False

    required = {"set_point", "release_point", "follow_through"}
    return required.issubset(keyframes.keys())


def try_load_latest_output_baseline() -> bool:
    """
    Auto-load the most recent valid baseline JSON from outputs/ if one is not
    already active in memory.
    """
    if active_baseline["artifact"] is not None:
        return True

    if not OUTPUTS_DIR.exists():
        logger.info("outputs/ directory not found; no baseline auto-load performed.")
        return False

    candidates = sorted(
        OUTPUTS_DIR.rglob("*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    for candidate in candidates:
        try:
            with open(candidate, "r", encoding="utf-8") as f:
                artifact = json.load(f)

            if not _is_valid_baseline_artifact(artifact):
                continue

            active_baseline["artifact"] = artifact
            active_baseline["source"] = str(candidate)
            logger.info("Auto-loaded baseline from outputs: %s", candidate)
            return True

        except Exception as e:
            logger.debug("Skipping baseline auto-load candidate %s: %s", candidate, e)

    logger.info("No valid baseline JSON found in outputs/.")
    return False


def try_load_latest_output_baseline_with_uid(uid: str) -> bool:
    """
    Auto-load the most recent valid baseline JSON from outputs/ if one is not
    already active in memory.
    """
    if active_baseline["artifact"] is not None:
        return True

    if not OUTPUTS_DIR.exists():
        logger.info("outputs/ directory not found; no baseline auto-load performed.")
        return False

    candidates = sorted(
        OUTPUTS_DIR.rglob(f"{uid}_*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    for candidate in candidates:
        try:
            with open(candidate, "r", encoding="utf-8") as f:
                artifact = json.load(f)

            if not _is_valid_baseline_artifact(artifact):
                continue

            active_baseline["artifact"] = artifact
            active_baseline["source"] = str(candidate)
            logger.info("Auto-loaded baseline from outputs: %s", candidate)
            return True

        except Exception as e:
            logger.debug("Skipping baseline auto-load candidate %s: %s", candidate, e)

    logger.info("No valid baseline JSON found in outputs/.")
    return False


def resolve_active_baseline_artifact(
    uid: Optional[str] = None, baseline_name: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Return the active baseline artifact from memory, or load it from DB if uid and baseline_name are provided,
    or auto-load from outputs/ if available.
    """

    if uid and uid in active_baselines_store:
        artifact = active_baselines_store[uid].get("artifact")
        if artifact and _is_valid_baseline_artifact(artifact):
            return artifact
        
    if uid:
        path = get_baseline_path_from_db(uid)
        logger.info(
            "Loading baseline for user %s from path %s",
            uid,
            path,
        )
        if path:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    artifact = json.load(f)
                if not _is_valid_baseline_artifact(artifact):
                    return None

                active_baseline["artifact"] = artifact
                active_baseline["source"] = str(path)
                logger.info("Loaded baseline from db: %s", path)
                return artifact
            except Exception as e:
                logger.error("Failed to load baseline from db path %s: %s", path, e)

    artifact = active_baseline.get("artifact")
    if artifact is not None:
        return artifact

    if try_load_latest_output_baseline():
        return active_baseline.get("artifact")

    return None
