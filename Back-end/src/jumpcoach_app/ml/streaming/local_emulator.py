from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterator, Any
import logging

logger = logging.getLogger(__name__)


class LocalVideoStreamEmulator:
    """
    Replay a local video file as a sequential frame stream.

    Each yielded item has the structure:
    {
        "timestamp_ms": int,
        "image_bgr": <numpy.ndarray>
    }
    """

    def __init__(self, video_path: str, config: Dict[str, Any] | None = None) -> None:
        self.video_path = str(video_path)
        self.config = config or {}

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        yield from self.iter_frames()

    def iter_frames(self) -> Iterator[Dict[str, Any]]:
        """
        Load frames from the provided video and yield them one at a time
        in timestamp order.

        :return: iterator of frame records
        """
        video_file = Path(self.video_path)
        if not video_file.exists():
            logger.error(f"Video file not found: {self.video_path}")
            raise FileNotFoundError(f"Video file not found: {self.video_path}")

        try:
            from jumpcoach_app.ml.video.frames import get_frames
        except Exception as e:
            logger.debug(f"failed to import get_frames(): {e}")
            raise ImportError(
                "Could not import get_frames from jumpcoach_app.ml.video.frames. "
                "Make sure frames.py defines get_frames(video_path, config)."
            ) from e

        logger.info(f"Starting local video stream emulation for: {self.video_path}")

        frame_dict = get_frames(self.video_path, self.config)
        total_frames = len(frame_dict)

        logger.info(f"Loaded {total_frames} frames for local stream emulation.")

        for timestamp_ms, image_bgr in frame_dict.items():
            yield {
                "timestamp_ms": int(timestamp_ms),
                "image_bgr": image_bgr,
            }

        logger.info("Local video stream emulation completed.")

    def to_list(self) -> list[Dict[str, Any]]:
        """
        Convenience helper mainly for testing/debugging.

        :return: all emitted frame records as a list
        """
        return list(self.iter_frames())
