"""
API routes for feedback retrieval and session summaries.
"""

from pathlib import Path
from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/feedback")
def get_feedback_log():
    """
    Read and return the contents of the feedback log file.
    """
    project_root = Path(__file__).resolve().parents[3]
    log_path = project_root / "outputs" / "feedback_log.txt"

    if not log_path.exists():
        return {"log_content": "No feedback log found."}

    try:
        with open(log_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"log_content": content}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to read log file: {str(e)}"
        )


@router.get("/feedback/summary/{uid}")
def get_session_summary(uid: str):
    """
    Generate and return a summary of the most recent streaming session.

    Returns percentage scores for:
    - overall_score: average of the three sub-scores
    - shot_accuracy: average accuracy across all metrics, all keyframes, all shots
    - elbow_alignment: average elbow accuracy across all keyframes, all shots
    - follow_through: average accuracy of all metrics at follow-through, all shots

    Should be called by the frontend after the stream has ended.
    """
    from jumpcoach_app.ml.streaming.webrtc import get_session_store
    from jumpcoach_app.ml.reporting.session_summary import compute_session_scores

    session_store = get_session_store(uid)
    
    if session_store is None or not session_store.get("session_complete", False):
        return {
            "ready": False,
            "message": "No completed session available yet.",
            "scores": None,
        }

    scores = compute_session_scores(session_store)

    return {
        "ready": True,
        "scores": scores,
    }
