import sqlite3

# import json
# import time
# import shutil
from pathlib import Path

# from fastapi import FastAPI, UploadFile, File, HTTPException
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)

def setup_feedback_logger_for_uid(uid: str) -> logging.Logger:
    logger_name = f"feedback_logger_{uid}"
    feedback_logger = logging.getLogger(logger_name)
    
    feedback_logger.handlers.clear()
    
    feedback_logger.setLevel(logging.INFO)
    feedback_logger.propagate = False

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    feedback_log_file = Path(f"outputs/feedbacks/feedback_{uid}_{timestamp}.txt")
    feedback_log_file.parent.mkdir(parents=True, exist_ok=True)

    feedback_handler = logging.FileHandler(
        feedback_log_file,
        mode="w",
        encoding="utf-8",
    )
    feedback_formatter = logging.Formatter("%(asctime)s - %(message)s")
    feedback_handler.setFormatter(feedback_formatter)

    feedback_logger.addHandler(feedback_handler)
    return feedback_logger

# init Database
PROJECT_ROOT = Path(__file__).resolve().parents[3]
BASE_LOG_DIR = PROJECT_ROOT / "outputs" / "ml_logs"
BASE_VIDEO_DIR = PROJECT_ROOT / "outputs" / "uploaded_videos"
BASE_LOG_DIR.mkdir(exist_ok=True)
BASE_VIDEO_DIR.mkdir(exist_ok=True)
DB_PATH = PROJECT_ROOT / "outputs" / "log_index.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS log_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT,
            timestamp REAL,
            file_path TEXT,
            friendly_name TEXT
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_uid ON log_index(uid)")
    conn.commit()
    conn.close()


def get_db_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def save_baseline_to_db(uid: str, json_path: str, friendly_name: str):
    """
    Save the generated baseline json file record to the database.
    """
    try:
        conn = get_db_conn()
        conn.execute(
            "INSERT INTO log_index (uid, timestamp, file_path, friendly_name) VALUES (?, ?, ?, ?)",
            (uid, datetime.now().strftime("%Y%m%d_%H%M%S"), json_path, friendly_name),
        )
        conn.commit()
        conn.close()
    except Exception as db_e:
        logger.error("Failed to save baseline info to db: %s", db_e)


def update_baseline_name_in_db(uid: str, old_name: str, new_name: str) -> int:
    """
    Update the friendly_name of a baseline in the database.
    Returns the number of rows modified.
    """
    try:
        conn = get_db_conn()
        cursor = conn.execute(
            "UPDATE log_index SET friendly_name = ? WHERE uid = ? AND friendly_name = ?",
            (new_name, uid, old_name),
        )
        conn.commit()
        rows_affected = cursor.rowcount
        conn.close()
        return rows_affected
    except Exception as db_e:
        logger.error("Failed to update baseline name in db: %s", db_e)
        return 0


def get_baselines_by_uid(uid: str) -> list:
    """
    Retrieve all available baselines for a given uid.
    """
    try:
        conn = get_db_conn()
        cursor = conn.execute(
            "SELECT uid, timestamp, friendly_name FROM log_index WHERE uid = ? ORDER BY timestamp DESC",
            (uid,),
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    except Exception as db_e:
        logger.error("Failed to query baselines for uid %s: %s", uid, db_e)
        return []


def get_baseline_path_from_db(uid: str) -> Optional[str]:
    """
    Retrieve the file_path of a specific baseline for a given uid and friendly_name.
    """
    try:
        conn = get_db_conn()
        cursor = conn.execute(
            "SELECT file_path FROM log_index WHERE uid = ? ORDER BY timestamp DESC LIMIT 1",
            (uid,),
        )
        row = cursor.fetchone()
        conn.close()
        if row:
            return row["file_path"]
        return None
    except Exception as db_e:
        logger.error("Failed to query baseline path from db: %s", db_e)
        return None
