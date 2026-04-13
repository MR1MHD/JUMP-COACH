"""
APEX-ALIGNED KEYFRAME DETECTION

Detects three keyframes within a single isolated shot:
  - set_point      : the loaded/preparation position before the shot
  - release_point  : the wrist apex (ball release)
  - follow_through : the peak follow-through pose after release

Design aligned with segmentation_v3 (apex-anchored):
  1. Find the RELEASE POINT as the wrist apex — the frame where the wrist
     is at its highest (lowest y in image coords) while the elbow is
     extended, the knee is extended, and the wrist is above the shoulder.
  2. Find the SET POINT by looking backward from the release for the most
     "loaded" position — deepest knee bend in the preparation region.
  3. Find the FOLLOW THROUGH by looking forward from the release for the
     latest settled peak among wrist height, elbow extension, and knee
     extension.

Assumes single-shot input: the frames have already been isolated by
segmentation. No shot-finding logic lives here.

Returns indices into the input pose_frames list:
  {"set_point": i, "release_point": j, "follow_through": k}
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
    # Kept for backward compatibility — ignored. Segmentation now handles
    # shot isolation before keyframe detection is called.
    isolate_first_shot: bool = False,
    min_visibility: float = 0.50,
    ema_alpha: float = 0.35,
    side_history_window: int = 12,
    # Release (apex) detection
    apex_elbow_angle_min: float = 80.0,
    apex_knee_angle_min: float = 90.0,
    apex_wrist_above_shoulder_margin: float = -0.02,
    # Set point detection
    set_point_search_fraction: float = 0.6,
    # Follow-through detection
    follow_through_search_start_fraction: float = 0.1,
) -> Dict[str, int]:
    """
    Detect set_point, release_point, and follow_through keyframe indices
    within a single shot's pose frames.

    Parameters
    ----------
    pose_frames : list of pose frame dicts
        Each frame: {"timestamp_ms": int, "landmarks": {...}}
    isolate_first_shot : bool
        Deprecated / ignored. Kept for backward compatibility.
    min_visibility : float
        Minimum landmark visibility to consider a frame valid.
    ema_alpha : float
        EMA smoothing factor for signal arrays.
    side_history_window : int
        Number of frames used for shooting-side selection.
    apex_elbow_angle_min : float
        Minimum elbow angle (degrees) for a valid release candidate.
    apex_knee_angle_min : float
        Minimum knee angle (degrees) for a valid release candidate.
    apex_wrist_above_shoulder_margin : float
        Wrist must be this far above shoulder (image-y) for release.
        Negative values allow the wrist to be slightly below shoulder.
    set_point_search_fraction : float
        Search the first N% of frames before release for the set point.
    follow_through_search_start_fraction : float
        Start looking for follow-through peaks this fraction after release.

    Returns
    -------
    dict with keys "set_point", "release_point", "follow_through",
    each an integer index into pose_frames.
    """
    if not isinstance(pose_frames, list) or len(pose_frames) < 5:
        n = len(pose_frames) if isinstance(pose_frames, list) else 0
        return _trivial_keyframes(n)

    n = len(pose_frames)

    # ── Side selection ──────────────────────────────────────────────
    side = _choose_primary_side_visibility(
        pose_frames,
        side_history_window=side_history_window,
    )

    # ── Build signal arrays ─────────────────────────────────────────
    signals = _build_signal_pack(
        pose_frames,
        side=side,
        ema_alpha=ema_alpha,
        min_visibility=min_visibility,
    )

    wrist_y = signals["wrist_y"]
    shoulder_y = signals["shoulder_y"]
    elbow_angle = signals["elbow_angle"]
    knee_angle = signals["knee_angle"]
    visible = signals["valid_side_visible"]
    wrist_minus_shoulder = signals["wrist_minus_shoulder"]

    # ── Step 1: Find the release point (wrist apex) ─────────────────
    release_idx = _find_release_apex(
        wrist_y=wrist_y,
        shoulder_y=shoulder_y,
        elbow_angle=elbow_angle,
        knee_angle=knee_angle,
        wrist_minus_shoulder=wrist_minus_shoulder,
        visible=visible,
        apex_elbow_angle_min=apex_elbow_angle_min,
        apex_knee_angle_min=apex_knee_angle_min,
        apex_wrist_above_shoulder_margin=apex_wrist_above_shoulder_margin,
    )

    if release_idx is None:
        logger.info(
            "detect_keyframes: no valid apex found — using fallback | side=%s | n=%s",
            side,
            n,
        )
        return _fallback_keyframes(pose_frames, side)

    # ── Step 2: Find the set point (loaded position before release) ─
    set_idx = _find_set_point(
        knee_angle=knee_angle,
        wrist_y=wrist_y,
        visible=visible,
        release_idx=release_idx,
        search_fraction=set_point_search_fraction,
    )

    # ── Step 3: Find the follow-through (post-release peak) ─────────
    follow_idx = _find_follow_through(
        wrist_y=wrist_y,
        elbow_angle=elbow_angle,
        knee_angle=knee_angle,
        visible=visible,
        release_idx=release_idx,
        n=n,
        search_start_fraction=follow_through_search_start_fraction,
    )

    # ── Ensure valid ordering ───────────────────────────────────────
    set_idx, release_idx, follow_idx = _repair_ordering(
        n,
        set_idx,
        release_idx,
        follow_idx,
    )

    logger.info(
        "detect_keyframes: apex-aligned | side=%s | set=%s | release=%s | "
        "follow=%s | n=%s",
        side,
        set_idx,
        release_idx,
        follow_idx,
        n,
    )

    return {
        "set_point": int(set_idx),
        "release_point": int(release_idx),
        "follow_through": int(follow_idx),
    }


# ----------------------------------------------------------------------
# Release point detection
# ----------------------------------------------------------------------


def _find_release_apex(
    wrist_y: np.ndarray,
    shoulder_y: np.ndarray,
    elbow_angle: np.ndarray,
    knee_angle: np.ndarray,
    wrist_minus_shoulder: np.ndarray,
    visible: np.ndarray,
    *,
    apex_elbow_angle_min: float,
    apex_knee_angle_min: float,
    apex_wrist_above_shoulder_margin: float,
) -> Optional[int]:
    """
    Find the best release candidate: the frame where the wrist is at its
    highest while the elbow is extended, knee is extended, and the wrist
    is above the shoulder.

    Uses a scoring approach rather than hard gating so we find the best
    candidate even if no single frame perfectly meets all criteria.
    """
    n = len(wrist_y)
    if n == 0:
        return None

    # Score each frame as a release candidate.
    # Higher score = better release candidate.
    scores = np.full(n, -np.inf, dtype=float)

    for i in range(n):
        if not visible[i]:
            continue
        if (
            not _finite(wrist_y[i])
            or not _finite(elbow_angle[i])
            or not _finite(knee_angle[i])
        ):
            continue
        if not _finite(shoulder_y[i]):
            continue

        # Hard gates: these must be met to be a candidate at all
        wrist_above = wrist_minus_shoulder[i] > apex_wrist_above_shoulder_margin
        elbow_ok = elbow_angle[i] >= apex_elbow_angle_min
        knee_ok = knee_angle[i] >= apex_knee_angle_min

        if not (wrist_above and elbow_ok and knee_ok):
            continue

        # Score: primary factor is wrist height (lower y = higher wrist = better).
        # Negate wrist_y so higher wrist → higher score.
        # Add smaller bonuses for more extended elbow/knee.
        wrist_height_score = -wrist_y[i] * 100.0
        elbow_bonus = elbow_angle[i] * 0.1
        knee_bonus = knee_angle[i] * 0.05

        scores[i] = wrist_height_score + elbow_bonus + knee_bonus

    if np.all(scores == -np.inf):
        return None

    return int(np.argmax(scores))


# ----------------------------------------------------------------------
# Set point detection
# ----------------------------------------------------------------------


def _find_set_point(
    knee_angle: np.ndarray,
    wrist_y: np.ndarray,
    visible: np.ndarray,
    release_idx: int,
    search_fraction: float,
) -> int:
    """
    Find the set point: the "loaded" position before the shot.

    Strategy: look in the region before release for the frame with the
    deepest knee bend (smallest knee angle). This captures the moment
    the player is fully loaded before pushing off.

    If no clear knee minimum is found, fall back to the frame where
    the wrist was at its lowest (starting position) in the pre-release
    region.
    """
    if release_idx <= 1:
        return 0

    # Search up to search_fraction of the way from the start to release
    search_end = release_idx
    search_start = max(0, int(release_idx * (1.0 - search_fraction)))

    # Primary: deepest knee bend (smallest knee angle)
    knee_window = np.array(knee_angle[search_start:search_end], dtype=float)
    vis_window = visible[search_start:search_end]

    # Mask out non-visible frames
    masked_knee = np.where(vis_window, knee_window, np.nan)

    if not np.all(np.isnan(masked_knee)):
        local_idx = int(np.nanargmin(masked_knee))
        set_idx = search_start + local_idx

        logger.debug(
            "set_point: knee-bend method | search=[%s:%s] | "
            "set_idx=%s | knee_angle=%.1f",
            search_start,
            search_end,
            set_idx,
            knee_angle[set_idx] if _finite(knee_angle[set_idx]) else -1,
        )
        return set_idx

    # Fallback: lowest wrist position (highest y = least raised arm)
    wrist_window = np.array(wrist_y[search_start:search_end], dtype=float)
    masked_wrist = np.where(vis_window, wrist_window, np.nan)

    if not np.all(np.isnan(masked_wrist)):
        local_idx = int(np.nanargmax(masked_wrist))  # highest y = lowest wrist
        set_idx = search_start + local_idx
        logger.debug(
            "set_point: wrist-low fallback | set_idx=%s",
            set_idx,
        )
        return set_idx

    return max(0, release_idx - 1)


# ----------------------------------------------------------------------
# Follow-through detection
# ----------------------------------------------------------------------


def _find_follow_through(
    wrist_y: np.ndarray,
    elbow_angle: np.ndarray,
    knee_angle: np.ndarray,
    visible: np.ndarray,
    release_idx: int,
    n: int,
    search_start_fraction: float,
) -> int:
    """
    Find the follow-through: the latest peak among wrist height,
    elbow extension, and knee extension after release.

    This mirrors the peak-settle logic from segmentation_v3:
    the shot end is the latest timestamp among the three peaks.
    """
    if release_idx >= n - 2:
        return n - 1

    # Start searching a short distance after release to skip the
    # immediate release frame
    offset = max(1, int((n - release_idx) * search_start_fraction))
    search_start = min(release_idx + offset, n - 1)
    search_end = n

    if search_start >= search_end:
        return n - 1

    # Wrist peak: lowest y (highest wrist) in the post-release window
    wrist_peak_idx = _arg_best_peak(
        wrist_y,
        start=search_start,
        end=search_end,
        mode="min",
    )

    # Elbow peak: largest angle (most extended)
    elbow_peak_idx = _arg_best_peak(
        elbow_angle,
        start=search_start,
        end=search_end,
        mode="max",
    )

    # Knee peak: largest angle (most extended)
    knee_peak_idx = _arg_best_peak(
        knee_angle,
        start=search_start,
        end=search_end,
        mode="max",
    )

    # Follow-through = latest of the three peaks
    follow_idx = max(wrist_peak_idx, elbow_peak_idx, knee_peak_idx)

    logger.debug(
        "follow_through: wrist_peak=%s elbow_peak=%s knee_peak=%s → follow=%s",
        wrist_peak_idx,
        elbow_peak_idx,
        knee_peak_idx,
        follow_idx,
    )

    return follow_idx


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
    Choose the more reliable side from visibility history.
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

    # Tie-break: higher wrist (smaller y)
    ly = _compute_wrist_y_series(frames, "left")
    ry = _compute_wrist_y_series(frames, "right")
    ly_med = np.nanmedian(ly) if not np.all(np.isnan(ly)) else np.inf
    ry_med = np.nanmedian(ry) if not np.all(np.isnan(ry)) else np.inf
    return "left" if ly_med < ry_med else "right"


# ----------------------------------------------------------------------
# Series computation helpers
# ----------------------------------------------------------------------


def _compute_elbow_flexion_series(
    frames: List[Dict[str, Any]], side: str
) -> np.ndarray:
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
    dv = v[1:] - v[:-1]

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


def _repair_ordering(
    n: int, start_idx: int, release_idx: int, end_idx: int
) -> Tuple[int, int, int]:
    start_idx = _clamp(start_idx, 0, max(0, n - 3))
    release_idx = _clamp(release_idx, start_idx + 1, max(start_idx + 1, n - 2))
    end_idx = _clamp(end_idx, release_idx + 1, max(release_idx + 1, n - 1))
    return int(start_idx), int(release_idx), int(end_idx)


# ----------------------------------------------------------------------
# Trivial / fallback keyframes
# ----------------------------------------------------------------------


def _trivial_keyframes(n: int) -> Dict[str, int]:
    return {
        "set_point": 0,
        "release_point": max(0, n // 2),
        "follow_through": max(0, n - 1),
    }


def _fallback_keyframes(frames: List[Dict[str, Any]], side: str) -> Dict[str, int]:
    """
    Fallback when no valid apex candidate is found.
    Uses elbow velocity peak as a rough release estimate.
    """
    n = len(frames)
    if n < 5:
        return _trivial_keyframes(n)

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

    post = np.array(elbow_angles[release_idx + 1 :], dtype=float)
    if len(post) == 0 or np.all(np.isnan(post)):
        follow_idx = min(n - 1, release_idx + 1)
    else:
        follow_idx = release_idx + 1 + int(np.nanargmax(post))
    follow_idx = _clamp(follow_idx, release_idx + 1, n - 1)

    logger.info(
        "detect_keyframes: fallback | side=%s | set=%s | release=%s | follow=%s | n=%s",
        side,
        set_idx,
        release_idx,
        follow_idx,
        n,
    )

    return {
        "set_point": int(set_idx),
        "release_point": int(release_idx),
        "follow_through": int(follow_idx),
    }
