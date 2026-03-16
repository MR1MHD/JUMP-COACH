"""
OVERVIEW:
This file serves as the command-line entry point for User Story 1
. It is responsible
for invoking the baseline creation method defined in baseline.py, which connects and
coordinates all underlying modules involved in building the baseline shooting form model.

SCOPE:
This file contains no machine learning or computer vision logic; it exists
 only to run the baseline pipeline and handle basic input/output concerns.
Outputs the baseline model artifact.
"""

import argparse
import json
import sys
from pathlib import Path
import logging
from jumpcoach_app.ml.pipeline.baseline import build_baseline


# Add parent directory to path so Python can find src module
<<<<<<< HEAD:ml/scripts/build_baseline.py
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

<<<<<<< HEAD:ml/scripts/build_baseline.py
from jumpcoach_ml.pipeline.baseline import build_baseline
=======
from jumpcoach_app.ml.pipeline.baseline import build_baseline
>>>>>>> JumpCoach-ML/HEAD:scripts/build_baseline.py
=======
PROJECT_ROOT = Path(__file__).parent.parent
SRC_PATH = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_PATH))


<<<<<<< HEAD:ml/scripts/build_baseline.py
>>>>>>> JumpCoach-ML/main:scripts/build_baseline.py
=======
def run_baseline_mode(args, logger):
    # Check if the video file exists
    video_file = Path(args.video_path)
    if not video_file.exists():
        logger.error(f"Video file not found, paht:{args.video_path}")
        logger.debug(f"Path:{args.video_path}")
        return

    print(f"Processing video: {args.video_path}")

    # Create default configuration { you can expand / customize this as needed }
    config = {
        "fps": 30,
        "resize": True,
        "confidence_threshold": 0.5,
        "pre_roll_frames": 45,
    }

    # Runing the baseline pipeline here with try-catch
    try:
        baseline_model = build_baseline(str(video_file), config)

        # Save the result to a JSON file
        output_file = Path(args.output)
        with open(output_file, "w") as f:
            json.dump(baseline_model, f, indent=2)

        logger.info(f"Success, Baseline model saved to: {args.output}")

    except Exception as e:
        logger.error("Error on processing video")
        logger.debug(f"{e}")
>>>>>>> JumpCoach-ML/HEAD:scripts/build_baseline.py


def main():
<<<<<<< HEAD:ml/scripts/build_baseline.py
<<<<<<< HEAD:ml/scripts/build_baseline.py
=======

>>>>>>> JumpCoach-ML/main:scripts/build_baseline.py
=======
>>>>>>> JumpCoach-ML/main:scripts/build_baseline.py
    # Set-up logger
    # Write all runs to a single log file next to this script
    log_filename = str(Path(__file__).with_name("run.log"))
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_filename, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    logger = logging.getLogger(__name__)
    logger.info("App started.")

    # Parse command-line arguments with 2 required parameters:
    # 1. video_path: path to the input video file
    # 2. output: path to the output JSON file (optional, default: baseline_model.json)

    parser = argparse.ArgumentParser(
        description="Build a baseline shooting form model from a video"
    )
    parser.add_argument("video_path", help="Path to the video file")
<<<<<<< HEAD:ml/scripts/build_baseline.py
    parser.add_argument("--output", default="baseline_model.json", help="Output JSON file path")
<<<<<<< HEAD:ml/scripts/build_baseline.py
    
    try:
        args = parser.parse_args()
    except:
        logger.error("Argument parsing error")
        return
    
    # Check if the video file exists
    video_file = Path(args.video_path)
    if not video_file.exists():
        logger.error(f"Video file not found, paht:{args.video_path}")
        logger.debug(f"Path:{args.video_path}")
        return
    
    logger.info(f"Processing video: {args.video_path}")
    
    # Create default configuration { you can expand / customize this as needed }
    config = {
        "fps": 30,
        "resize": True,
        "confidence_threshold": 0.5
    }
    
    # Runing the baseline pipeline here with try-catch 
    try:
        baseline_model = build_baseline(str(video_file), config)
        
        # Save the result to a JSON file
        output_file = Path(args.output)
        with open(output_file, "w") as f:
            json.dump(baseline_model, f, indent=2)
        
        logger.info(f"Success, Baseline model saved to: {args.output}")
        
    except Exception as e:
<<<<<<< HEAD:ml/scripts/build_baseline.py
        logger.error(f"Error on processing video")
=======
        logger.error("Error on processing video")
>>>>>>> JumpCoach-ML/main:scripts/build_baseline.py
        logger.debug(f"{e}")
=======
=======
    parser.add_argument(
        "--output", default="baseline_model.json", help="Output JSON file path"
    )
>>>>>>> JumpCoach-ML/main:scripts/build_baseline.py

    args = parser.parse_args()
    run_baseline_mode(args, logger)
>>>>>>> JumpCoach-ML/HEAD:scripts/build_baseline.py


if __name__ == "__main__":
    # 9. Invoke the main entry point when the script is run from the command line.
    main()
