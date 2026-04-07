import datetime
import logging
from pathlib import Path

import uvicorn
from fastapi import FastAPI

from jumpcoach_app.api import baseline
from jumpcoach_app.api import stream
from jumpcoach_app.api import feedback
from jumpcoach_app.ml.pipeline import baseline_manager
from jumpcoach_app.log_management.core import init_db


# Set-up logger
log_filename = f"run_{datetime.datetime.now().strftime('%Y%m%d_%H_%M_%S')}.log"
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    handlers=[
        logging.FileHandler(log_filename, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)
logger.info("App started.")

logging.getLogger("uvicorn").setLevel(logging.WARNING)
logging.getLogger("aiortc").setLevel(logging.WARNING)
logging.getLogger("aioice").setLevel(logging.WARNING)

app = FastAPI(title="JumpCoach API", version="0.1.0")

app.include_router(baseline.router, prefix="/api/v1", tags=["baseline"])
app.include_router(stream.router, prefix="/api/v1", tags=["stream"])
app.include_router(feedback.router, prefix="/api/v1", tags=["feedback"])


@app.on_event("startup")
def startup_event():
    init_db()
    if baseline_manager.try_load_latest_output_baseline():
        logger.info(
            "Startup baseline ready. source=%s",
            baseline.active_baseline["source"],
        )
    else:
        logger.info("No baseline auto-loaded from outputs/ at startup.")


@app.get("/")
def read_root():
    return {"message": "Welcome to JumpCoach ML Backend"}


if __name__ == "__main__":
    uvicorn.run("jumpcoach_app.main:app", host="0.0.0.0", port=7999, reload=True)
