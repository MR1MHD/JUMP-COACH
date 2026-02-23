from fastapi import APIRouter, UploadFile, File, BackgroundTasks


router = APIRouter()

#all address should included "/api/v1" prefix
#like health, it's address is http://127.0.0.1:7999/api/v1/health
@router.get("/health")
def healthcheck():
    """
    Simple healthcheck endpoint.
    """
    return {"status": "True"}
