from fastapi import FastAPI
#from fastapi.responses import JSONResponse
from jumpcoach_app.api import routers
from jumpcoach_app.api import stream
import uvicorn
import logging
import datetime

# Set-up logger
log_filename = f"run_{datetime.datetime.now().strftime('%Y%m%d_%H_%M_%S')}.log"
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename), 
        logging.StreamHandler()         
    ]
)
logger = logging.getLogger(__name__)
logger.info("App started.")

app = FastAPI(title="JumpCoach API", version="0.1.0")

app.include_router(routers.router, prefix="/api/v1")
app.include_router(stream.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {"message": "Welcome to JumpCoach ML Backend"}

if __name__ == "__main__":
    uvicorn.run("jumpcoach_app.main:app", host="0.0.0.0", port=7999, reload=True)