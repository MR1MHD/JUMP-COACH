"""
USER STORY / TASK MAPPING (User Story 1):
- Detect key moments (keyframes) in a free throw for baseline modeling

OVERVIEW:
This module performs keyframe detection over a cleaned pose landmark sequence. It
computes simple time-series signals (wrist height, elbow flexion, elbow extension
velocity) and selects indices for:
  - set_point: ball/hand set before release (stable + near peak wrist height)
  - release_point: moment of release (peak elbow extension velocity)
  - follow_through: shortly after release (near max elbow extension)

SCOPE:
- Operates on cleaned pose frames (not raw images)
- Returns indices into the cleaned pose frame list
- Uses lightweight heuristics (v1) designed to be iterated and improved

LIBRARIES USED:
- numpy: numeric operations for time-series analysis
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import logging
import numpy as np

logger = logging.getLogger(__name__)


# -----------------------------
# Public API
# -----------------------------

def detect_keyframes(
    cleaned_pose_frames: List[Dict[str, Any]],
    *,
    # visibility gating
    vis_min_release: float = 0.50,
    # follow-through gap
    follow_min_gap_ms: int = 250,
    follow_max_gap_ms: int = 1500,
    # set-point window relative to release
    set_min_ms: int = 100,   # at least this many ms before release
    set_max_ms: int = 600,   # at most this many ms before release
) -> Dict[str, int]:
    """
    Returns indices into cleaned_pose_frames:
      {"set_point": i, "release_point": j, "follow_through": k}
    """
    if not isinstance(cleaned_pose_frames, list) or len(cleaned_pose_frames) < 5:
        n = len(cleaned_pose_frames) if isinstance(cleaned_pose_frames, list) else 0
        return {"set_point": 0, "release_point": max(0, n // 2), "follow_through": max(0, n - 1)}

    # deterministic order
    frames = sorted(
        cleaned_pose_frames,
        key=lambda f: int(f.get("timestamp_ms", 0)) if isinstance(f, dict) else 0
    )
    n = len(frames)

    ts_ms = _compute_timestamp_series(frames)

    # 1) choose side using visibility-weighted score (middle 60% of clip)
    side = _choose_primary_side_visibility(frames)

    elbow_angles = _nan_interpolate(_compute_elbow_flexion_series(frames, side))
    wrist_y = _nan_interpolate(_compute_wrist_y_series(frames, side))

    if np.all(np.isnan(elbow_angles)) or np.all(np.isnan(wrist_y)):
        return {"set_point": 0, "release_point": n // 2, "follow_through": n - 1}

    # 2) release = max elbow extension velocity, but prefer good visibility at release
    # NOTE: elbow_angles here is the interior elbow angle (≈180 straight). Extension => increasing angle.
    elbow_vel = _derivative(elbow_angles, ts_ms)  # deg/s
    elbow_vel_s = _moving_average(elbow_vel, window=7)

    wrist_vis = _compute_visibility_series(frames, f"{side}_wrist")
    elbow_vis = _compute_visibility_series(frames, f"{side}_elbow")

    # mask: require decent visibility at release candidate
    valid = (wrist_vis >= vis_min_release) & (elbow_vis >= vis_min_release)

    # if too strict, relax to "at least one is decent"
    if np.sum(valid) < max(5, int(0.05 * n)):
        valid = (wrist_vis >= vis_min_release) | (elbow_vis >= vis_min_release)

    # if still too strict, accept anything
    if np.sum(valid) == 0:
        valid = np.ones(n, dtype=bool)

    # apply mask to velocity for argmax
    score = np.array(elbow_vel_s, dtype=float)
    score[~valid] = -np.inf

    release_idx = int(np.argmax(score))

    # guardrails: avoid extreme edges
    release_idx = _clamp(release_idx, lo=int(0.10 * n), hi=int(0.90 * n))

    # 3) follow-through = max elbow extension after release, but enforce min gap
    t_release = float(ts_ms[release_idx]) if not np.isnan(ts_ms[release_idx]) else float(release_idx) * (1000.0 / 30.0)

    follow_start_idx = _first_index_at_or_after(ts_ms, t_release + float(follow_min_gap_ms))
    follow_end_idx = _first_index_at_or_after(ts_ms, t_release + float(follow_max_gap_ms))

    if follow_start_idx is None:
        follow_start_idx = min(n - 1, release_idx + 1)

    if follow_end_idx is None:
        follow_end_idx = n  # slice end

    follow_start_idx = max(int(follow_start_idx), release_idx + 1)
    follow_end_idx = max(int(follow_end_idx), follow_start_idx + 1)

    post = elbow_angles[follow_start_idx:follow_end_idx]
    if len(post) == 0 or np.all(np.isnan(post)):
        follow_idx = min(n - 1, follow_start_idx)
    else:
        follow_idx = follow_start_idx + int(np.nanargmax(post))

    # 4) set point = "loaded/ready" moment shortly before release
    # We search in [release - set_max_ms, release - set_min_ms] and pick the MOST LOADED elbow:
    # interior angle smaller => elbow more bent.
    t_release = float(ts_ms[release_idx])

    pre_start = _first_index_at_or_after(ts_ms, t_release - float(set_max_ms))
    pre_end = _first_index_at_or_after(ts_ms, t_release - float(set_min_ms))

    if pre_start is None:
        pre_start = max(0, release_idx - int(0.30 * n))
    if pre_end is None:
        pre_end = release_idx

    # clamp to valid ordering (ensure non-empty slice)
    pre_start = max(0, min(int(pre_start), release_idx - 1))
    pre_end = max(pre_start + 1, min(int(pre_end), release_idx))

    elbow_pre = elbow_angles[pre_start:pre_end]

    if len(elbow_pre) < 1 or np.all(np.isnan(elbow_pre)):
        set_idx = max(0, release_idx - 1)
    else:
        local_idx = int(np.nanargmin(elbow_pre))
        set_idx = pre_start + local_idx

    # enforce ordering
    set_idx = _clamp(set_idx, lo=0, hi=max(0, release_idx - 1))
    follow_idx = _clamp(follow_idx, lo=release_idx + 1, hi=n - 1)

    # final sanity
    if not (set_idx < release_idx < follow_idx):
        set_idx = max(0, release_idx - max(1, int(0.10 * n)))
        follow_idx = min(n - 1, release_idx + max(1, int(0.10 * n)))

    logger.info(
        f"detect_keyframes: side={side}, set={set_idx}, release={release_idx}, follow={follow_idx} (n={n})"
    )

    return {
        "set_point": int(set_idx),
        "release_point": int(release_idx),
        "follow_through": int(follow_idx),
    }


# -----------------------------
# Side selection (visibility-based)
# -----------------------------

def _choose_primary_side_visibility(frames: List[Dict[str, Any]]) -> str:
    """
    Choose side by visibility quality over the middle 60% of frames.
    Score = median(wrist_vis + elbow_vis) + 0.25 * median(shoulder_vis)
    Break ties by wrist height (higher wrist = smaller y).
    """
    n = len(frames)
    a = int(0.20 * n)
    b = int(0.80 * n)
    if b <= a:
        a, b = 0, n

    def score_side(side: str) -> float:
        wv = _compute_visibility_series(frames[a:b], f"{side}_wrist")
        ev = _compute_visibility_series(frames[a:b], f"{side}_elbow")
        sv = _compute_visibility_series(frames[a:b], f"{side}_shoulder")

        core = np.nanmedian(wv + ev)
        shoulder = np.nanmedian(sv)
        if np.isnan(core):
            core = -1.0
        if np.isnan(shoulder):
            shoulder = 0.0
        return float(core + 0.25 * shoulder)

    right_score = score_side("right")
    left_score = score_side("left")

    if right_score > left_score + 1e-6:
        return "right"
    if left_score > right_score + 1e-6:
        return "left"

    # tie-break: prefer higher wrist (smaller y)
    ry = _compute_wrist_y_series(frames[a:b], "right")
    ly = _compute_wrist_y_series(frames[a:b], "left")
    ry_m = np.nanmedian(ry) if not np.all(np.isnan(ry)) else np.inf
    ly_m = np.nanmedian(ly) if not np.all(np.isnan(ly)) else np.inf
    return "right" if ry_m < ly_m else "left"


# -----------------------------
# Series computation helpers
# -----------------------------

def _compute_elbow_flexion_series(frames: List[Dict[str, Any]], side: str) -> np.ndarray:
    """
    Elbow interior angle at elbow joint in degrees: angle(shoulder - elbow - wrist).
    Straight arm ≈ 180. Bent arm < 180.
    """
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


def _compute_wrist_y_series(frames: List[Dict[str, Any]], side: str) -> np.ndarray:
    y = np.full((len(frames),), np.nan, dtype=float)
    w_key = f"{side}_wrist"
    for i, fr in enumerate(frames):
        lms = fr.get("landmarks", {}) if isinstance(fr, dict) else {}
        if not isinstance(lms, dict):
            continue
        w = lms.get(w_key, None)
        if isinstance(w, dict) and w.get("y") is not None:
            y[i] = float(w["y"])
    return y


def _compute_visibility_series(frames: List[Dict[str, Any]], landmark_name: str) -> np.ndarray:
    v = np.full((len(frames),), np.nan, dtype=float)
    for i, fr in enumerate(frames):
        lms = fr.get("landmarks", {}) if isinstance(fr, dict) else {}
        if not isinstance(lms, dict):
            continue
        lm = lms.get(landmark_name, None)
        if isinstance(lm, dict) and lm.get("visibility") is not None:
            v[i] = float(lm["visibility"])
    return v


def _compute_timestamp_series(frames: List[Dict[str, Any]]) -> np.ndarray:
    t = np.full((len(frames),), np.nan, dtype=float)
    for i, fr in enumerate(frames):
        if isinstance(fr, dict) and fr.get("timestamp_ms") is not None:
            t[i] = float(fr["timestamp_ms"])
        else:
            t[i] = float(i) * (1000.0 / 30.0)  # fallback 30fps
    return t


# -----------------------------
# Math helpers
# -----------------------------

def _lm_xyz(lm: Any) -> Optional[np.ndarray]:
    if not isinstance(lm, dict):
        return None
    x, y, z = lm.get("x"), lm.get("y"), lm.get("z")
    if x is None or y is None or z is None:
        return None
    return np.array([float(x), float(y), float(z)], dtype=float)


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

    out[0] = out[1] if len(out) > 1 else out[0]
    return out


def _moving_average(x: np.ndarray, window: int = 5) -> np.ndarray:
    x = np.array(x, dtype=float)
    if window < 3 or len(x) < window:
        return x
    w = np.ones(window, dtype=float) / float(window)
    pad = window // 2
    xp = np.pad(x, (pad, pad), mode="edge")
    return np.convolve(xp, w, mode="valid")


def _nan_interpolate(x: np.ndarray) -> np.ndarray:
    x = np.array(x, dtype=float)
    if len(x) == 0 or np.all(np.isnan(x)):
        return x
    idx = np.arange(len(x))
    good = ~np.isnan(x)
    x[~good] = np.interp(idx[~good], idx[good], x[good])
    return x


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


def _clamp(v, lo, hi) -> int:
    v = int(v)
    lo = int(lo)
    hi = int(hi)
    if hi < lo:
        return lo
    return max(lo, min(hi, v))