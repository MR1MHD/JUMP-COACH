from fastapi import APIRouter, UploadFile, File, BackgroundTasks


router = APIRouter()

@router.get("/health")
def healthcheck():
    """
    Simple healthcheck endpoint.
    """
    return {"status": "True"}
