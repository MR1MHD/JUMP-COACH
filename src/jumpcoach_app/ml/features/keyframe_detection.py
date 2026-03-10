"""
USER STORY / TASK MAPPING (User Story 1):
- Detect key moments (keyframes) in a free throw for baseline modeling

OVERVIEW:
This module performs keyframe detection over a pose landmark sequence.
The detection strategy is now modeled after the shot-segmentation logic used in
segmentation.py, but adapted to operate entirely on pose frames rather than raw
images.

Keyframe mapping:
  - set_point      = segmentation-style shot start
  - release_point  = segmentation-style release
  - follow_through = segmentation-style shot end

SCOPE:
- Operates on pose frames (not raw images)
- Returns indices into the original pose frame list
- Can optionally isolate the first valid shot before assigning keyframes
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import logging
import numpy as np

logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------

def detect_keyframes(
    pose_frames: List[Dict[str, Any]],
    *,
    isolate_first_shot: bool = False,
    min_visibility: float = 0.50,
    ema_alpha: float = 0.35,
    side_history_window: int = 12,
    knee_bend_vel_threshold: float = -20.0,
    elbow_load_vel_threshold: float = -15.0,
    wrist_minus_shoulder_threshold: float = 0.01,
    wrist_load_vel_min: float = 0.05,
    load_frames_required: int = 2,
    max_candidate_duration_ms: int = 900,
    min_candidate_to_release_ms: int = 120,
    release_elbow_vel_threshold: float = 55.0,
    release_elbow_angle_min: float = 110.0,
    release_frames_required: int = 2,
    min_release_to_end_ms: int = 80,
    min_tracking_duration_for_apex_ms: int = 320,
    wrist_peak_drop_tolerance: float = 0.006,
    elbow_peak_tolerance_deg: float = 2.0,
    knee_peak_tolerance_deg: float = 2.0,
    peak_settle_frames: int = 3,
) -> Dict[str, int]:
    """
    Returns indices into pose_frames:
      {"set_point": i, "release_point": j, "follow_through": k}

    If isolate_first_shot=True, the detector first isolates the first valid shot
    found in the sequence and then maps its start/release/end back to original
    indices in pose_frames.

    If isolate_first_shot=False, the detector assumes the input already represents
    one shot and directly finds set/release/follow-through on the full sequence.
    """
    if not isinstance(pose_frames, list) or len(pose_frames) < 5:
        n = len(pose_frames) if isinstance(pose_frames, list) else 0
        return {
            "set_point": 0,
            "release_point": max(0, n // 2),
            "follow_through": max(0, n - 1),
        }

    frames = pose_frames
    n = len(frames)

    side = _choose_primary_side_visibility(
        frames,
        side_history_window=side_history_window,
    )

    signal_pack = _build_signal_pack(
        frames,
        side=side,
        ema_alpha=ema_alpha,
        min_visibility=min_visibility,
    )

    # Primary path: segmentation-style event detection on pose frames
    if isolate_first_shot:
        event_window = _find_first_valid_shot_window(
            frames=frames,
            side=side,
            signals=signal_pack,
            knee_bend_vel_threshold=knee_bend_vel_threshold,
            elbow_load_vel_threshold=elbow_load_vel_threshold,
            wrist_minus_shoulder_threshold=wrist_minus_shoulder_threshold,
            wrist_load_vel_min=wrist_load_vel_min,
            load_frames_required=load_frames_required,
            max_candidate_duration_ms=max_candidate_duration_ms,
            min_candidate_to_release_ms=min_candidate_to_release_ms,
            release_elbow_vel_threshold=release_elbow_vel_threshold,
            release_elbow_angle_min=release_elbow_angle_min,
            release_frames_required=release_frames_required,
            min_release_to_end_ms=min_release_to_end_ms,
            min_tracking_duration_for_apex_ms=min_tracking_duration_for_apex_ms,
            wrist_peak_drop_tolerance=wrist_peak_drop_tolerance,
            elbow_peak_tolerance_deg=elbow_peak_tolerance_deg,
            knee_peak_tolerance_deg=knee_peak_tolerance_deg,
            peak_settle_frames=peak_settle_frames,
        )

        if event_window is not None:
            start_idx, release_idx, end_idx = event_window
            logger.info(
                "detect_keyframes: isolated first valid shot | side=%s | set=%s | release=%s | follow=%s | n=%s",
                side, start_idx, release_idx, end_idx, n
            )
            return {
                "set_point": int(start_idx),
                "release_point": int(release_idx),
                "follow_through": int(end_idx),
            }

    # Single-shot path: detect events directly on the full sequence
    single_shot_events = _detect_single_shot_keyframes_from_events(
        frames=frames,
        side=side,
        signals=signal_pack,
        knee_bend_vel_threshold=knee_bend_vel_threshold,
        elbow_load_vel_threshold=elbow_load_vel_threshold,
        wrist_minus_shoulder_threshold=wrist_minus_shoulder_threshold,
        wrist_load_vel_min=wrist_load_vel_min,
        load_frames_required=load_frames_required,
        max_candidate_duration_ms=max_candidate_duration_ms,
        min_candidate_to_release_ms=min_candidate_to_release_ms,
        release_elbow_vel_threshold=release_elbow_vel_threshold,
        release_elbow_angle_min=release_elbow_angle_min,
        release_frames_required=release_frames_required,
        min_release_to_end_ms=min_release_to_end_ms,
        min_tracking_duration_for_apex_ms=min_tracking_duration_for_apex_ms,
        wrist_peak_drop_tolerance=wrist_peak_drop_tolerance,
        elbow_peak_tolerance_deg=elbow_peak_tolerance_deg,
        knee_peak_tolerance_deg=knee_peak_tolerance_deg,
        peak_settle_frames=peak_settle_frames,
    )

    if single_shot_events is not None:
        start_idx, release_idx, end_idx = single_shot_events
        logger.info(
            "detect_keyframes: event-based single-shot detection | side=%s | set=%s | release=%s | follow=%s | n=%s",
            side, start_idx, release_idx, end_idx, n
        )
        return {
            "set_point": int(start_idx),
            "release_point": int(release_idx),
            "follow_through": int(end_idx),
        }

    # Final fallback: preserve graceful behavior if event detection cannot lock on
    fallback = _fallback_keyframes(frames=frames, side=side)
    logger.info(
        "detect_keyframes: fallback path | side=%s | set=%s | release=%s | follow=%s | n=%s",
        side,
        fallback["set_point"],
        fallback["release_point"],
        fallback["follow_through"],
        n,
    )
    return fallback


# ----------------------------------------------------------------------
# Event detection helpers
# ----------------------------------------------------------------------

def _find_first_valid_shot_window(
    frames: List[Dict[str, Any]],
    side: str,
    signals: Dict[str, np.ndarray],
    *,
    knee_bend_vel_threshold: float,
    elbow_load_vel_threshold: float,
    wrist_minus_shoulder_threshold: float,
    wrist_load_vel_min: float,
    load_frames_required: int,
    max_candidate_duration_ms: int,
    min_candidate_to_release_ms: int,
    release_elbow_vel_threshold: float,
    release_elbow_angle_min: float,
    release_frames_required: int,
    min_release_to_end_ms: int,
    min_tracking_duration_for_apex_ms: int,
    wrist_peak_drop_tolerance: float,
    elbow_peak_tolerance_deg: float,
    knee_peak_tolerance_deg: float,
    peak_settle_frames: int,
) -> Optional[Tuple[int, int, int]]:
    """
    Scan a multi-shot sequence and return the first valid shot window:
      (start_idx, release_idx, end_idx)
    """
    n = len(frames)
    if n < 5:
        return None

    state = "WAITING"
    load_counter = 0
    release_counter = 0

    candidate_start_idx: Optional[int] = None
    release_idx: Optional[int] = None

    wrist_peak_idx: Optional[int] = None
    elbow_peak_idx: Optional[int] = None
    knee_peak_idx: Optional[int] = None

    best_wrist_y = np.inf
    best_elbow_angle = -np.inf
    best_knee_angle = -np.inf

    wrist_settle = 0
    elbow_settle = 0
    knee_settle = 0

    ts = signals["ts_ms"]
    elbow_angle = signals["elbow_angle"]
    elbow_vel = signals["elbow_vel"]
    knee_angle = signals["knee_angle"]
    knee_vel = signals["knee_vel"]
    wrist_y = signals["wrist_y"]
    wrist_vel_up = signals["wrist_vel_up"]
    wrist_minus_shoulder = signals["wrist_minus_shoulder"]
    visible = signals["valid_side_visible"]

    for i in range(n):
        if not visible[i]:
            if state == "CANDIDATE":
                state = "WAITING"
                load_counter = 0
                release_counter = 0
                candidate_start_idx = None
            continue

        current_ts = ts[i]

        is_load = (
            _finite(knee_vel[i]) and knee_vel[i] <= knee_bend_vel_threshold and
            _finite(elbow_vel[i]) and elbow_vel[i] <= elbow_load_vel_threshold and
            _finite(wrist_minus_shoulder[i]) and wrist_minus_shoulder[i] >= wrist_minus_shoulder_threshold and
            _finite(wrist_vel_up[i]) and wrist_vel_up[i] >= wrist_load_vel_min
        )

        if state == "WAITING":
            if is_load:
                load_counter += 1
                if candidate_start_idx is None:
                    candidate_start_idx = i
                if load_counter >= max(1, load_frames_required):
                    state = "CANDIDATE"
            else:
                load_counter = 0
                candidate_start_idx = None
            continue

        if state == "CANDIDATE":
            if candidate_start_idx is None:
                candidate_start_idx = i

            candidate_elapsed = current_ts - ts[candidate_start_idx]
            if candidate_elapsed > max_candidate_duration_ms:
                state = "WAITING"
                load_counter = 0
                release_counter = 0
                candidate_start_idx = None
                continue

            release_ready = candidate_elapsed >= min_candidate_to_release_ms
            is_release = (
                release_ready and
                _finite(elbow_vel[i]) and elbow_vel[i] >= release_elbow_vel_threshold and
                _finite(elbow_angle[i]) and elbow_angle[i] >= release_elbow_angle_min
            )

            if is_release:
                release_counter += 1
            else:
                release_counter = 0

            if release_counter >= max(1, release_frames_required):
                release_idx = i
                state = "TRACKING"

                # initialize peak tracking from the release frame
                wrist_peak_idx = i
                elbow_peak_idx = i
                knee_peak_idx = i

                best_wrist_y = wrist_y[i] if _finite(wrist_y[i]) else np.inf
                best_elbow_angle = elbow_angle[i] if _finite(elbow_angle[i]) else -np.inf
                best_knee_angle = knee_angle[i] if _finite(knee_angle[i]) else -np.inf

                wrist_settle = 0
                elbow_settle = 0
                knee_settle = 0

            continue

        if state == "TRACKING":
            if release_idx is None or candidate_start_idx is None:
                return None

            tracking_elapsed = current_ts - ts[release_idx]

            # wrist peak: smallest y = highest wrist in image coordinates
            if _finite(wrist_y[i]):
                if wrist_y[i] < best_wrist_y - wrist_peak_drop_tolerance:
                    best_wrist_y = wrist_y[i]
                    wrist_peak_idx = i
                    wrist_settle = 0
                else:
                    wrist_settle += 1

            # elbow peak: largest angle = most extended
            if _finite(elbow_angle[i]):
                if elbow_angle[i] > best_elbow_angle + elbow_peak_tolerance_deg:
                    best_elbow_angle = elbow_angle[i]
                    elbow_peak_idx = i
                    elbow_settle = 0
                else:
                    elbow_settle += 1

            # knee peak: largest angle = most extended
            if _finite(knee_angle[i]):
                if knee_angle[i] > best_knee_angle + knee_peak_tolerance_deg:
                    best_knee_angle = knee_angle[i]
                    knee_peak_idx = i
                    knee_settle = 0
                else:
                    knee_settle += 1

            if tracking_elapsed < min_release_to_end_ms:
                continue

            if tracking_elapsed < min_tracking_duration_for_apex_ms:
                continue

            peaks_settled = (
                wrist_settle >= peak_settle_frames and
                elbow_settle >= peak_settle_frames and
                knee_settle >= peak_settle_frames
            )

            if peaks_settled:
                end_idx = max(
                    idx for idx in (
                        wrist_peak_idx,
                        elbow_peak_idx,
                        knee_peak_idx,
                    ) if idx is not None
                )
                start_idx = candidate_start_idx
                if start_idx < release_idx < end_idx:
                    return int(start_idx), int(release_idx), int(end_idx)

                return _repair_ordering(
                    n=n,
                    start_idx=start_idx,
                    release_idx=release_idx,
                    end_idx=end_idx,
                )

    return None


def _detect_single_shot_keyframes_from_events(
    frames: List[Dict[str, Any]],
    side: str,
    signals: Dict[str, np.ndarray],
    *,
    knee_bend_vel_threshold: float,
    elbow_load_vel_threshold: float,
    wrist_minus_shoulder_threshold: float,
    wrist_load_vel_min: float,
    load_frames_required: int,
    max_candidate_duration_ms: int,
    min_candidate_to_release_ms: int,
    release_elbow_vel_threshold: float,
    release_elbow_angle_min: float,
    release_frames_required: int,
    min_release_to_end_ms: int,
    min_tracking_duration_for_apex_ms: int,
    wrist_peak_drop_tolerance: float,
    elbow_peak_tolerance_deg: float,
    knee_peak_tolerance_deg: float,
    peak_settle_frames: int,
) -> Optional[Tuple[int, int, int]]:
    """
    Detect keyframes on a sequence that is expected to already represent one shot.
    First tries the full segmentation-inspired state machine. If that fails, derive
    a start from the region before the best release candidate and derive end from
    stabilized post-release peaks.
    """
    shot_window = _find_first_valid_shot_window(
        frames=frames,
        side=side,
        signals=signals,
        knee_bend_vel_threshold=knee_bend_vel_threshold,
        elbow_load_vel_threshold=elbow_load_vel_threshold,
        wrist_minus_shoulder_threshold=wrist_minus_shoulder_threshold,
        wrist_load_vel_min=wrist_load_vel_min,
        load_frames_required=load_frames_required,
        max_candidate_duration_ms=max_candidate_duration_ms,
        min_candidate_to_release_ms=min_candidate_to_release_ms,
        release_elbow_vel_threshold=release_elbow_vel_threshold,
        release_elbow_angle_min=release_elbow_angle_min,
        release_frames_required=release_frames_required,
        min_release_to_end_ms=min_release_to_end_ms,
        min_tracking_duration_for_apex_ms=min_tracking_duration_for_apex_ms,
        wrist_peak_drop_tolerance=wrist_peak_drop_tolerance,
        elbow_peak_tolerance_deg=elbow_peak_tolerance_deg,
        knee_peak_tolerance_deg=knee_peak_tolerance_deg,
        peak_settle_frames=peak_settle_frames,
    )
    if shot_window is not None:
        return shot_window

    # Fallback within a single-shot clip:
    # 1) release from strongest extension event
    # 2) start from last loading region before release
    # 3) end from latest of wrist/elbow/knee post-release peaks
    ts = signals["ts_ms"]
    elbow_angle = signals["elbow_angle"]
    elbow_vel = signals["elbow_vel"]
    knee_angle = signals["knee_angle"]
    knee_vel = signals["knee_vel"]
    wrist_y = signals["wrist_y"]
    wrist_vel_up = signals["wrist_vel_up"]
    wrist_minus_shoulder = signals["wrist_minus_shoulder"]
    visible = signals["valid_side_visible"]

    n = len(frames)
    if n < 5:
        return None

    score = np.array(elbow_vel, dtype=float)
    score[~visible] = -np.inf
    if np.all(~np.isfinite(score)):
        return None

    release_idx = int(np.nanargmax(score))
    release_idx = _clamp(release_idx, 1, n - 2)

    start_idx = 0
    consecutive_load = 0
    last_load_start = None

    for i in range(release_idx):
        is_load = (
            visible[i] and
            _finite(knee_vel[i]) and knee_vel[i] <= knee_bend_vel_threshold and
            _finite(elbow_vel[i]) and elbow_vel[i] <= elbow_load_vel_threshold and
            _finite(wrist_minus_shoulder[i]) and wrist_minus_shoulder[i] >= wrist_minus_shoulder_threshold and
            _finite(wrist_vel_up[i]) and wrist_vel_up[i] >= wrist_load_vel_min
        )

        if is_load:
            consecutive_load += 1
            if consecutive_load == 1:
                last_load_start = i
        else:
            if consecutive_load >= max(1, load_frames_required) and last_load_start is not None:
                start_idx = last_load_start
            consecutive_load = 0
            last_load_start = None

    if consecutive_load >= max(1, load_frames_required) and last_load_start is not None:
        start_idx = last_load_start

    min_end_idx = _first_index_at_or_after(ts, float(ts[release_idx]) + float(min_tracking_duration_for_apex_ms))
    if min_end_idx is None:
        min_end_idx = min(n - 1, release_idx + 1)

    wrist_peak_idx = _arg_best_wrist_peak(wrist_y, start=min_end_idx, end=n)
    elbow_peak_idx = _arg_best_peak(elbow_angle, start=min_end_idx, end=n, mode="max")
    knee_peak_idx = _arg_best_peak(knee_angle, start=min_end_idx, end=n, mode="max")

    end_idx = max(wrist_peak_idx, elbow_peak_idx, knee_peak_idx)
    return _repair_ordering(n=n, start_idx=start_idx, release_idx=release_idx, end_idx=end_idx)


# ----------------------------------------------------------------------
# Signal building
# ----------------------------------------------------------------------

def _build_signal_pack(
    frames: List[Dict[str, Any]],
    side: str,
    *,
    ema_alpha: float,
    min_visibility: float,
) -> Dict[str, np.ndarray]:
    ts_ms = _compute_timestamp_series(frames)

    elbow_angle_raw = _compute_elbow_flexion_series(frames, side)
    knee_angle_raw = _compute_knee_flexion_series(frames, side)
    wrist_y_raw = _compute_wrist_y_series(frames, side)
    shoulder_y_raw = _compute_shoulder_y_series(frames, side)
    hip_y_raw = _compute_hip_y_series(frames, side)

    elbow_angle = _ema_nan(elbow_angle_raw, alpha=ema_alpha)
    knee_angle = _ema_nan(knee_angle_raw, alpha=ema_alpha)
    wrist_y = _ema_nan(wrist_y_raw, alpha=ema_alpha)
    shoulder_y = _ema_nan(shoulder_y_raw, alpha=ema_alpha)
    hip_y = _ema_nan(hip_y_raw, alpha=ema_alpha)

    elbow_vel = _derivative(elbow_angle, ts_ms)
    knee_vel = _derivative(knee_angle, ts_ms)
    wrist_vel_up = -_derivative(wrist_y, ts_ms)
    shoulder_vel_up = -_derivative(shoulder_y, ts_ms)

    wrist_minus_shoulder = shoulder_y - wrist_y

    valid_side_visible = _compute_required_side_visibility_mask(
        frames=frames,
        side=side,
        min_visibility=min_visibility,
    )

    return {
        "ts_ms": ts_ms,
        "elbow_angle": elbow_angle,
        "knee_angle": knee_angle,
        "wrist_y": wrist_y,
        "shoulder_y": shoulder_y,
        "hip_y": hip_y,
        "elbow_vel": elbow_vel,
        "knee_vel": knee_vel,
        "wrist_vel_up": wrist_vel_up,
        "shoulder_vel_up": shoulder_vel_up,
        "wrist_minus_shoulder": wrist_minus_shoulder,
        "valid_side_visible": valid_side_visible,
    }


# ----------------------------------------------------------------------
# Side selection
# ----------------------------------------------------------------------

def _choose_primary_side_visibility(
    frames: List[Dict[str, Any]],
    *,
    side_history_window: int = 12,
) -> str:
    """
    Choose the more reliable side from recent visibility history.
    This mirrors the idea from segmentation.py but works on pose frames only.
    """
    if len(frames) == 0:
        return "right"

    left_scores: List[float] = []
    right_scores: List[float] = []

    for fr in frames:
        lms = fr.get("landmarks", {}) if isinstance(fr, dict) else {}
        if not isinstance(lms, dict):
            continue

        lw = _lm_vis(lms.get("left_wrist"))
        le = _lm_vis(lms.get("left_elbow"))
        ls = _lm_vis(lms.get("left_shoulder"))

        rw = _lm_vis(lms.get("right_wrist"))
        re = _lm_vis(lms.get("right_elbow"))
        rs = _lm_vis(lms.get("right_shoulder"))

        left_scores.append(lw + le + 0.25 * ls)
        right_scores.append(rw + re + 0.25 * rs)

    if len(left_scores) == 0 or len(right_scores) == 0:
        return "right"

    if side_history_window > 0:
        left_scores = left_scores[-side_history_window:]
        right_scores = right_scores[-side_history_window:]

    left_med = np.nanmedian(left_scores)
    right_med = np.nanmedian(right_scores)

    if _finite(left_med) and _finite(right_med):
        if left_med > right_med + 1e-6:
            return "left"
        if right_med > left_med + 1e-6:
            return "right"

    # tie-break: higher wrist (smaller y)
    ly = _compute_wrist_y_series(frames, "left")
    ry = _compute_wrist_y_series(frames, "right")
    ly_med = np.nanmedian(ly) if not np.all(np.isnan(ly)) else np.inf
    ry_med = np.nanmedian(ry) if not np.all(np.isnan(ry)) else np.inf
    return "left" if ly_med < ry_med else "right"


# ----------------------------------------------------------------------
# Series computation helpers
# ----------------------------------------------------------------------

def _compute_elbow_flexion_series(frames: List[Dict[str, Any]], side: str) -> np.ndarray:
    ang = np.full((len(frames),), np.nan, dtype=float)
    s_key = f"{side}_shoulder"
    e_key = f"{side}_elbow"
    w_key = f"{side}_wrist"

    for i, fr in enumerate(frames):
        lms = fr.get("landmarks", {}) if isinstance(fr, dict) else {}
        if not isinstance(lms, dict):
            continue
        p1 = _lm_xyz(lms.get(s_key))
        p2 = _lm_xyz(lms.get(e_key))
        p3 = _lm_xyz(lms.get(w_key))
        if p1 is None or p2 is None or p3 is None:
            continue
        ang[i] = _angle_deg(p1, p2, p3)

    return ang


def _compute_knee_flexion_series(frames: List[Dict[str, Any]], side: str) -> np.ndarray:
    ang = np.full((len(frames),), np.nan, dtype=float)
    h_key = f"{side}_hip"
    k_key = f"{side}_knee"
    a_key = f"{side}_ankle"

    for i, fr in enumerate(frames):
        lms = fr.get("landmarks", {}) if isinstance(fr, dict) else {}
        if not isinstance(lms, dict):
            continue
        p1 = _lm_xyz(lms.get(h_key))
        p2 = _lm_xyz(lms.get(k_key))
        p3 = _lm_xyz(lms.get(a_key))
        if p1 is None or p2 is None or p3 is None:
            continue
        ang[i] = _angle_deg(p1, p2, p3)

    return ang


def _compute_wrist_y_series(frames: List[Dict[str, Any]], side: str) -> np.ndarray:
    return _compute_landmark_scalar_series(frames, f"{side}_wrist", "y")


def _compute_shoulder_y_series(frames: List[Dict[str, Any]], side: str) -> np.ndarray:
    return _compute_landmark_scalar_series(frames, f"{side}_shoulder", "y")


def _compute_hip_y_series(frames: List[Dict[str, Any]], side: str) -> np.ndarray:
    return _compute_landmark_scalar_series(frames, f"{side}_hip", "y")


def _compute_landmark_scalar_series(
    frames: List[Dict[str, Any]],
    landmark_name: str,
    field_name: str,
) -> np.ndarray:
    out = np.full((len(frames),), np.nan, dtype=float)
    for i, fr in enumerate(frames):
        lms = fr.get("landmarks", {}) if isinstance(fr, dict) else {}
        if not isinstance(lms, dict):
            continue
        lm = lms.get(landmark_name)
        if isinstance(lm, dict) and lm.get(field_name) is not None:
            out[i] = float(lm[field_name])
    return out


def _compute_timestamp_series(frames: List[Dict[str, Any]]) -> np.ndarray:
    t = np.full((len(frames),), np.nan, dtype=float)
    for i, fr in enumerate(frames):
        if isinstance(fr, dict) and fr.get("timestamp_ms") is not None:
            t[i] = float(fr["timestamp_ms"])
        else:
            t[i] = float(i) * (1000.0 / 30.0)
    return t


def _compute_required_side_visibility_mask(
    frames: List[Dict[str, Any]],
    side: str,
    min_visibility: float,
) -> np.ndarray:
    """
    Require the same core joints segmentation depends on:
    shoulder, elbow, wrist, hip, knee, ankle.
    """
    out = np.zeros((len(frames),), dtype=bool)
    req = [
        f"{side}_shoulder",
        f"{side}_elbow",
        f"{side}_wrist",
        f"{side}_hip",
        f"{side}_knee",
        f"{side}_ankle",
    ]

    for i, fr in enumerate(frames):
        lms = fr.get("landmarks", {}) if isinstance(fr, dict) else {}
        if not isinstance(lms, dict):
            continue

        ok = True
        for name in req:
            lm = lms.get(name)
            if not isinstance(lm, dict):
                ok = False
                break
            vis = lm.get("visibility")
            x = lm.get("x")
            y = lm.get("y")
            z = lm.get("z")
            if vis is None or x is None or y is None or z is None:
                ok = False
                break
            try:
                if float(vis) < float(min_visibility):
                    ok = False
                    break
            except Exception:
                ok = False
                break

        out[i] = ok

    return out


# ----------------------------------------------------------------------
# Math / signal helpers
# ----------------------------------------------------------------------

def _lm_xyz(lm: Any) -> Optional[np.ndarray]:
    if not isinstance(lm, dict):
        return None
    x = lm.get("x")
    y = lm.get("y")
    z = lm.get("z")
    if x is None or y is None or z is None:
        return None
    return np.array([float(x), float(y), float(z)], dtype=float)


def _lm_vis(lm: Any) -> float:
    if not isinstance(lm, dict):
        return 0.0
    v = lm.get("visibility")
    if v is None:
        return 0.0
    try:
        return float(v)
    except Exception:
        return 0.0


def _angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    ba = a - b
    bc = c - b
    nba = np.linalg.norm(ba)
    nbc = np.linalg.norm(bc)
    if nba == 0.0 or nbc == 0.0:
        return float("nan")
    cosang = float(np.dot(ba, bc) / (nba * nbc))
    cosang = max(-1.0, min(1.0, cosang))
    return float(np.degrees(np.arccos(cosang)))


def _derivative(values: np.ndarray, t_ms: np.ndarray) -> np.ndarray:
    v = np.array(values, dtype=float)
    t = np.array(t_ms, dtype=float)
    out = np.full_like(v, np.nan)
    if len(v) < 2:
        return out

    dt = (t[1:] - t[:-1]) / 1000.0
    dv = (v[1:] - v[:-1])

    for i in range(len(dt)):
        if dt[i] <= 0 or np.isnan(dt[i]) or np.isnan(dv[i]):
            continue
        out[i + 1] = dv[i] / dt[i]

    if len(out) > 1:
        out[0] = out[1]
    return out


def _ema_nan(x: np.ndarray, alpha: float = 0.35) -> np.ndarray:
    x = np.array(x, dtype=float)
    if len(x) == 0:
        return x

    out = np.full_like(x, np.nan)
    last = np.nan
    for i, val in enumerate(x):
        if np.isnan(val):
            out[i] = last
            continue
        if np.isnan(last):
            last = val
        else:
            last = alpha * val + (1.0 - alpha) * last
        out[i] = last

    if np.all(np.isnan(out)):
        return x
    return out


def _finite(x: Any) -> bool:
    try:
        return bool(np.isfinite(float(x)))
    except Exception:
        return False


def _clamp(v: int, lo: int, hi: int) -> int:
    v = int(v)
    lo = int(lo)
    hi = int(hi)
    if hi < lo:
        return lo
    return max(lo, min(hi, v))


def _first_index_at_or_after(ts: np.ndarray, target_ms: float) -> Optional[int]:
    if ts is None or len(ts) == 0:
        return None
    good = ~np.isnan(ts)
    if not np.any(good):
        return None
    idxs = np.where(good & (ts >= target_ms))[0]
    if len(idxs) == 0:
        return None
    return int(idxs[0])


def _arg_best_peak(series: np.ndarray, start: int, end: int, mode: str = "max") -> int:
    start = _clamp(start, 0, max(0, len(series) - 1))
    end = _clamp(end, start + 1, len(series))
    window = np.array(series[start:end], dtype=float)
    if len(window) == 0 or np.all(np.isnan(window)):
        return start

    if mode == "max":
        local = int(np.nanargmax(window))
    else:
        local = int(np.nanargmin(window))
    return start + local


def _arg_best_wrist_peak(series: np.ndarray, start: int, end: int) -> int:
    # Smaller y means higher wrist in image coordinates
    return _arg_best_peak(series, start=start, end=end, mode="min")


def _repair_ordering(n: int, start_idx: int, release_idx: int, end_idx: int) -> Tuple[int, int, int]:
    start_idx = _clamp(start_idx, 0, max(0, n - 3))
    release_idx = _clamp(release_idx, start_idx + 1, max(start_idx + 1, n - 2))
    end_idx = _clamp(end_idx, release_idx + 1, max(release_idx + 1, n - 1))
    return int(start_idx), int(release_idx), int(end_idx)


# ----------------------------------------------------------------------
# Final fallback
# ----------------------------------------------------------------------

def _fallback_keyframes(frames: List[Dict[str, Any]], side: str) -> Dict[str, int]:
    """
    Final low-risk fallback preserving behavior similar to the old implementation.
    """
    n = len(frames)
    if n < 5:
        return {
            "set_point": 0,
            "release_point": max(0, n // 2),
            "follow_through": max(0, n - 1),
        }

    ts_ms = _compute_timestamp_series(frames)
    elbow_angles = _ema_nan(_compute_elbow_flexion_series(frames, side), alpha=0.35)
    elbow_vel = _derivative(elbow_angles, ts_ms)

    score = np.array(elbow_vel, dtype=float)
    if np.all(np.isnan(score)):
        release_idx = n // 2
    else:
        release_idx = int(np.nanargmax(score))
    release_idx = _clamp(release_idx, 1, n - 2)

    pre = np.array(elbow_angles[:release_idx], dtype=float)
    if len(pre) == 0 or np.all(np.isnan(pre)):
        set_idx = max(0, release_idx - 1)
    else:
        set_idx = int(np.nanargmin(pre))
    set_idx = _clamp(set_idx, 0, max(0, release_idx - 1))

    post = np.array(elbow_angles[release_idx + 1:], dtype=float)
    if len(post) == 0 or np.all(np.isnan(post)):
        follow_idx = min(n - 1, release_idx + 1)
    else:
        follow_idx = release_idx + 1 + int(np.nanargmax(post))
    follow_idx = _clamp(follow_idx, release_idx + 1, n - 1)

    return {
        "set_point": int(set_idx),
        "release_point": int(release_idx),
        "follow_through": int(follow_idx),
    }