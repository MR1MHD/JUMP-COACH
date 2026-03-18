"""
API routes for sending feedback to the frontend.
"""

from pathlib import Path
from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/feedback")
def get_feedback_log():
    """
    Read and return the contents of the feedback log file.
    """
    # Navigate from src/jumpcoach_app/api/feedback.py to the project root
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


# this is the get_feedback_log based on logid
"""
def get_feedback_log(logid: str = Query(..., description="The ID of the feedback log to retrieve")):
"""
# Read and return the contents of the feedback log file based on logid.
"""
    # Navigate from src/jumpcoach_app/api/feedback.py to the project root
    project_root = Path(__file__).resolve().parents[3]
    
    # Simply sanitize the ID to prevent path traversal attacks (e.g. logid="../../etc")
    safe_logid = "".join(c for c in logid if c.isalnum() or c in ("-", "_"))
    log_filename = f"feedback_log_{safe_logid}.txt"
    
    log_path = project_root / "outputs" / log_filename
    
    if not log_path.exists():
        return {"log_content": f"No feedback log found for id: {safe_logid}"}
        
    try:
        with open(log_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"log_content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read log file: {str(e)}")
"""
