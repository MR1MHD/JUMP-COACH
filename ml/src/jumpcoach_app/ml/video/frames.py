"""
USER STORY / TASK MAPPING (User Story 1):
- Prepare the uploaded optimal free throw shooting form video for pose inference

OVERVIEW:
This module is responsible for preparing an uploaded optimal free-throw video for pose
inference by extracting a consistent sequence of frames from the video.

SCOPE:
This module handles video decoding, frame sampling, and basic frame preprocessing before
the frames are passed to the pose inference stage of the baseline pipeline.

LIBRARIES USED:
- opencv-python (cv2): used to open video files, iterate through frames, and perform basic
  preprocessing such as resizing and frame sampling.
- numpy: used as the underlying data structure for image frames passed between pipeline stages.


    # 3. Pass the input video file path to the frame extraction module.
    #    The module should:
    #  ✅    - open the video
    #  ✅   - sample frames at a fixed FPS
    #  ✅    - optionally resize frames
    #  ✅  - attach timestamps/frame indices
    #
    #    Output: ordered list of video frames.
"""

import cv2
import subprocess
import uuid
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def get_frames(video_path, config):
    # resize and fix fps
    target_fps = str(config.get("fps"))
    logger.info("extracting frames from the video")

    out_dir = Path("outputs")
    out_dir.mkdir(parents=True, exist_ok=True)

    normalized_path = out_dir / f"output_{target_fps}fps_{uuid.uuid4().hex}.mp4"

    try:
        cmd = [
            "ffmpeg",
            "-i",
            str(video_path),
            "-r",
            target_fps,
            "-vf",
            "scale=640:-2",
            str(normalized_path),
            "-y",
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode != 0:
            # keep same logger message shape as your original code
            logger.error(f"ffmpeg error: {result.stderr}")
            raise RuntimeError(f"ffmpeg failed: {result.stderr}")

    except Exception as e:
        # keep same logger message shape as your original code
        logger.error(f"ffmpeg error{e}")
        raise

    video_path = str(normalized_path)

    # max allow 1 min videos
    MAX_FRAMES = 1800

    cap = cv2.VideoCapture(video_path)
    frame_dict = {}

    # read video and attach timestamps
    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))
        frame_dict[timestamp_ms] = frame.copy()

        if len(frame_dict) >= MAX_FRAMES:
            logger.error("max video length reached.")
            break

    cap.release()

    # optional cleanup (safe: downstream uses only frame_dict)
    try:
        Path(video_path).unlink(missing_ok=True)
    except Exception:
        pass

    logger.info("extracting completed")
    return frame_dict
