from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.responses import JSONResponse
from jumpcoach_app.api import routers
import uvicorn

app = FastAPI(title="JumpCoach API", version="0.1.0")

app.include_router(routers.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {"message": "Welcome to JumpCoach ML Backend"}

if __name__ == "__main__":
    uvicorn.run("jumpcoach_app.main:app", host="127.0.0.1", port=7999, reload=True)