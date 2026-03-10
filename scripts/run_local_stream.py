"""
OVERVIEW:
Command-line runner for the local streaming pipeline.

This script simulates the production stream pipeline using a local video file:
local video file
→ LocalVideoStreamEmulator
→ PracticeSessionAnalyzer
→ build_shot_artifact
→ compare_artifacts
→ generate_feedback

USAGE:
python run_local_stream.py "path/to/video.mp4" --baseline "path/to/baseline.json"

Optional:
--output-dir outputs/live_runs
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List
import datetime

# Add parent directory to path so Python can find src module
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_PATH = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_PATH))

from jumpcoach_app.ml.streaming.local_emulator import LocalVideoStreamEmulator
from jumpcoach_app.ml.streaming.session import PracticeSessionAnalyzer
from jumpcoach_app.ml.pipeline.shot_artifact import build_shot_artifact
from jumpcoach_app.ml.comparison.compare import compare_artifacts
from jumpcoach_app.ml.reporting.feedback import generate_feedback


logger = logging.getLogger(__name__)
feedback_logger = logging.getLogger("feedback_logger")


def load_json_file(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json_file(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def setup_feedback_logger() -> None:
    feedback_logger.setLevel(logging.INFO)
    feedback_logger.handlers.clear()
    feedback_logger.propagate = False

    feedback_log_file = Path("outputs/feedback_log.txt")
    feedback_log_file.parent.mkdir(parents=True, exist_ok=True)

    feedback_handler = logging.FileHandler(feedback_log_file, mode="w", encoding="utf-8")
    feedback_formatter = logging.Formatter("%(asctime)s - %(message)s")
    feedback_handler.setFormatter(feedback_formatter)

    feedback_logger.addHandler(feedback_handler)


def run_local_stream_mode(
    video_path: Path,
    baseline_path: Path,
    output_dir: Path,
    config: Dict[str, Any],
) -> List[Dict[str, Any]]:
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    if not baseline_path.exists():
        raise FileNotFoundError(f"Baseline JSON file not found: {baseline_path}")

    baseline_artifact = load_json_file(baseline_path)

    emulator = LocalVideoStreamEmulator(
        video_path=str(video_path),
        config=config,
    )

    session = PracticeSessionAnalyzer(config=config)

    shot_results: List[Dict[str, Any]] = []

    logger.info("Starting local stream run for video: %s", video_path)
    print(f"Processing local stream video: {video_path}")

    for frame in emulator:
        completed_shot = session.add_frame(frame)

        if completed_shot is None:
            continue

        shot_id = completed_shot["shot_id"]
        shot_frames = completed_shot["frames"]

        logger.info(
            "Completed shot received from session analyzer. shot_id=%s frames=%s",
            shot_id,
            len(shot_frames),
        )

        shot_artifact = build_shot_artifact(
            shot_frames=shot_frames,
            config=config,
        )

        comparison = compare_artifacts(
            baseline_artifact=baseline_artifact,
            shot_artifact=shot_artifact,
        )

        feedback = generate_feedback(comparison)

        result = {
            "shot_id": shot_id,
            "start_timestamp_ms": completed_shot.get("start_timestamp_ms"),
            "end_timestamp_ms": completed_shot.get("end_timestamp_ms"),
            "forced_completion": completed_shot.get("forced_completion"),
            "segmenter_debug": completed_shot.get("segmenter_debug", {}),
            "shot_artifact": shot_artifact,
            "comparison": comparison,
            "feedback": feedback,
        }

        shot_results.append(result)

        shot_output_path = output_dir / f"shot_{shot_id}.json"
        save_json_file(shot_output_path, result)

        print(f"\nShot {shot_id} completed")
        print(f"Saved: {shot_output_path}")

        feedback_logger.info(f"Shot {shot_id}")

        if feedback:
            print("Feedback:")
            feedback_logger.info("Feedback:")
            for item in feedback:
                print(f"  - {item}")
                feedback_logger.info(f"  - {item}")
        else:
            print("Feedback: none")
            feedback_logger.info("Feedback: none")

        feedback_logger.info("--------------------------------------")

    session_summary = session.finalize_session()
    logger.info("Session summary: %s", session_summary)

    summary_output = {
        "video_path": str(video_path),
        "baseline_path": str(baseline_path),
        "total_shots_detected": len(shot_results),
        "session_summary": session_summary,
        "shot_output_files": [
            str(output_dir / f"shot_{r['shot_id']}.json")
            for r in shot_results
        ],
    }

    summary_output_path = output_dir / "session_summary.json"
    save_json_file(summary_output_path, summary_output)

    print(f"\nSession complete. Total shots detected: {len(shot_results)}")
    print(f"Session summary saved to: {summary_output_path}")
    print("Feedback log saved to: outputs/feedback_log.txt")

    return shot_results


def main() -> None:
    log_filename = str(Path(__file__).with_name("run_local_stream.log"))
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_filename, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )

    setup_feedback_logger()

    parser = argparse.ArgumentParser(
        description="Run the local streaming pipeline on a video file."
    )
    parser.add_argument(
        "video_path",
        help="Path to the local video file to replay through the streaming pipeline",
    )
    parser.add_argument(
        "--baseline",
        required=True,
        help="Path to the baseline JSON artifact",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/live_runs",
        help="Directory where per-shot outputs will be saved",
    )

    args = parser.parse_args()

    video_path = Path(args.video_path)
    baseline_path = Path(args.baseline)
    output_dir = Path(args.output_dir) / datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    config = {
        "fps": 30,
        "resize": True,
        "confidence_threshold": 0.5,
        "pre_roll_frames": 15,
        "min_forced_shot_frames": 10,
    }

    try:
        run_local_stream_mode(
            video_path=video_path,
            baseline_path=baseline_path,
            output_dir=output_dir,
            config=config,
        )
    except Exception as e:
        logger.exception("Local stream pipeline failed.")
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()