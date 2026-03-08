from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


# Add parent directory to path so Python can find src module
PROJECT_ROOT = Path(__file__).parent.parent
SRC_PATH = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_PATH))

from jumpcoach_app.ml.streaming.local_emulator import LocalVideoStreamEmulator
from jumpcoach_app.ml.streaming.session import PracticeSessionAnalyzer


def configure_logging(log_level: str) -> logging.Logger:
    """
    Configure console and file logging for the segmentation test run.
    """
    log_filename = Path(__file__).with_name("test_segmentation.log")

    numeric_level = getattr(logging, log_level.upper(), logging.DEBUG)

    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_filename, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )

    logger = logging.getLogger(__name__)
    logger.info("Segmentation test started.")
    logger.info("Log file: %s", log_filename)
    return logger


def build_test_config(args: argparse.Namespace) -> dict:
    """
    Build a config dictionary shared by the emulator and session analyzer.
    """
    return {
        # Existing/general video config
        "fps": 30,
        "resize": True,
        "confidence_threshold": 0.5,

        # Session config
        "pre_roll_frames": args.pre_roll_frames,
        "min_forced_shot_frames": args.min_forced_shot_frames,

        # Segmentation config
        "start_motion_threshold": args.start_motion_threshold,
        "active_motion_threshold": args.active_motion_threshold,
        "stillness_threshold": args.stillness_threshold,
        "start_consecutive_frames": args.start_consecutive_frames,
        "still_consecutive_frames": args.still_consecutive_frames,
        "min_shot_duration_ms": args.min_shot_duration_ms,
        "max_shot_duration_ms": args.max_shot_duration_ms,
        "post_motion_hold_ms": args.post_motion_hold_ms,
        "downsample_stride": args.downsample_stride,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Test local shot segmentation using a known video."
    )

    parser.add_argument("video_path", help="Path to the local test video")
    parser.add_argument(
        "--expected-shots",
        type=int,
        default=None,
        help="Optional expected number of shots for comparison"
    )
    parser.add_argument(
        "--log-level",
        default="DEBUG",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging verbosity"
    )
    parser.add_argument(
        "--progress-interval",
        type=int,
        default=30,
        help="How often to log frame progress (in frames)"
    )

    # Session settings
    parser.add_argument("--pre-roll-frames", type=int, default=15)
    parser.add_argument("--min-forced-shot-frames", type=int, default=10)

    # Segmentation settings
    parser.add_argument("--start-motion-threshold", type=float, default=8.0)
    parser.add_argument("--active-motion-threshold", type=float, default=6.0)
    parser.add_argument("--stillness-threshold", type=float, default=2.5)
    parser.add_argument("--start-consecutive-frames", type=int, default=3)
    parser.add_argument("--still-consecutive-frames", type=int, default=8)
    parser.add_argument("--min-shot-duration-ms", type=int, default=600)
    parser.add_argument("--max-shot-duration-ms", type=int, default=4000)
    parser.add_argument("--post-motion-hold-ms", type=int, default=350)
    parser.add_argument("--downsample-stride", type=int, default=8)

    return parser.parse_args()


def log_shot_details(logger: logging.Logger, shot: dict) -> None:
    """
    Log detailed information about one completed shot.
    """
    shot_id = shot.get("shot_id")
    frames = shot.get("frames", [])
    start_ts = shot.get("start_timestamp_ms")
    end_ts = shot.get("end_timestamp_ms")
    forced = shot.get("forced_completion")
    debug = shot.get("segmenter_debug", {}) or {}

    duration_ms = None
    if start_ts is not None and end_ts is not None:
        duration_ms = end_ts - start_ts

    logger.info("------------------------------------------------------------")
    logger.info("SHOT DETECTED")
    logger.info("shot_id               : %s", shot_id)
    logger.info("start_timestamp_ms    : %s", start_ts)
    logger.info("end_timestamp_ms      : %s", end_ts)
    logger.info("duration_ms           : %s", duration_ms)
    logger.info("frame_count           : %s", len(frames))
    logger.info("forced_completion     : %s", forced)
    logger.info("segmenter_reason      : %s", debug.get("reason"))
    logger.info("segmenter_state       : %s", debug.get("state"))
    logger.info("motion_score          : %s", debug.get("motion_score"))
    logger.info("shot_start_ts_debug   : %s", debug.get("shot_start_timestamp_ms"))
    logger.info("last_active_motion_ts : %s", debug.get("last_active_motion_timestamp_ms"))

    if frames:
        first_frame_ts = frames[0].get("timestamp_ms")
        last_frame_ts = frames[-1].get("timestamp_ms")
        logger.info("first_buffered_frame_ts: %s", first_frame_ts)
        logger.info("last_buffered_frame_ts : %s", last_frame_ts)

    logger.info("------------------------------------------------------------")


def main() -> None:
    args = parse_args()
    logger = configure_logging(args.log_level)

    video_file = Path(args.video_path)
    if not video_file.exists():
        logger.error("Video file not found: %s", args.video_path)
        raise FileNotFoundError(f"Video file not found: {args.video_path}")

    config = build_test_config(args)

    logger.info("Testing video: %s", args.video_path)
    logger.info("Expected shots: %s", args.expected_shots)
    logger.info("Test config: %s", config)

    emulator = LocalVideoStreamEmulator(str(video_file), config)
    analyzer = PracticeSessionAnalyzer(config)

    total_frames_processed = 0
    completed_shot_count = 0

    logger.info("Beginning emulated frame stream...")

    for frame in emulator:
        total_frames_processed += 1

        if total_frames_processed % args.progress_interval == 0:
            logger.debug(
                "Progress checkpoint: processed_frames=%s current_timestamp_ms=%s",
                total_frames_processed,
                frame.get("timestamp_ms")
            )

        completed_shot = analyzer.add_frame(frame)

        if completed_shot is not None:
            completed_shot_count += 1
            log_shot_details(logger, completed_shot)

    logger.info("Frame stream complete. Finalizing session...")
    session_summary = analyzer.finalize_session()

    total_detected = session_summary.get("total_shots_detected", 0)

    logger.info("============================================================")
    logger.info("FINAL TEST SUMMARY")
    logger.info("video_path            : %s", args.video_path)
    logger.info("processed_frames      : %s", total_frames_processed)
    logger.info("completed_shots_seen  : %s", completed_shot_count)
    logger.info("total_shots_detected  : %s", total_detected)
    logger.info("session_complete      : %s", session_summary.get("session_complete"))
    logger.info("============================================================")

    print("\n=== SEGMENTATION TEST RESULT ===")
    print(f"Video: {args.video_path}")
    print(f"Frames processed: {total_frames_processed}")
    print(f"Shots detected: {total_detected}")

    if args.expected_shots is not None:
        print(f"Expected shots: {args.expected_shots}")
        if total_detected == args.expected_shots:
            print("Result: PASS")
            logger.info("Shot count matched expected value.")
        else:
            print("Result: FAIL")
            logger.warning(
                "Shot count mismatch. expected=%s detected=%s",
                args.expected_shots,
                total_detected
            )

    print("Detailed logs written to scripts/test_segmentation.log")


if __name__ == "__main__":
    main()