
import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from jumpcoach_app.ml.pipeline.baseline import build_baseline
import json
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

#all address should included "/api/v1" prefix
#like health, it's address is http://127.0.0.1:7999/api/v1/health
@router.get("/health")
def healthcheck():
    """
    Simple healthcheck endpoint.
    """
    return {"status": "True"}

@router.get("/savingTest")
def healthcheck():
    """
    Simple healthcheck endpoint.
    """
    try:
        output_file = Path("D:/Codes/Github_Clones/JumpCoach-ML/outputs/txt.txt")
        with open(output_file, "w") as f:
            f.write("aaaa")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"status": "True"}  

@router.post("/build_baseline")
async def process_video(file: UploadFile = File(...)):
    """
    Receive video from the frontend and pass it to build_baseline.
    """
    if not file.filename.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
        raise HTTPException(status_code=400, detail="Invalid video file format")

    try:
        # Define the target directory relative to the project root
        project_root = Path(__file__).resolve().parent.parent.parent.parent
        target_dir = project_root / "testVideo" / "temp"
        target_dir.mkdir(parents=True, exist_ok=True)
        
        # Define the full path for the uploaded video
        temp_video_path = target_dir / file.filename

        # Save the uploaded file to the target directory
        with open(temp_video_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        config = {
            "fps": 30,
            "resize": True,
            "confidence_threshold": 0.5
        }
        
        baseline_model = build_baseline(str(temp_video_path), config)
        
        logger.info(f"Success, Baseline model saved to: outputs")
        
        #os.remove(temp_video_path)
        
        return {"message": "Video processed successfully", "baseline_model": baseline_model}
        
    except Exception as e:
        
        #if 'temp_video_path' in locals() and os.path.exists(temp_video_path):
        #    os.remove(temp_video_path)
        logger.debug(f"{e}")
        
        raise HTTPException(status_code=500, detail=str(e))
