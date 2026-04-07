"""
APEX-ANCHORED SHOT SEGMENTATION  (v3)

Fundamental design change from v1/v2:
────────────────────────────────────
Previous versions tried to detect the START of a shot (load pattern) then
waited for release.  The load phase is the most variable part of a shot —
it differs by shooter, shot speed, and camera angle.  Every threshold
tuning attempt oscillated between missing real shots and overdetecting
false ones.

This version FLIPS THE ANCHOR POINT:
  1.  Continuously monitor a rolling history of pose signals
  2.  Detect a "release apex" — the wrist reaching its HIGHEST point while
      the elbow is extended — which is the single most invariant moment
      across all shooting styles
  3.  Confirm the apex is a real shot using contextual checks
  4.  BACKFILL the shot start from the history buffer
  5.  Track follow-through peaks for the shot end (reuses the proven
      peak-settle logic from v2)

Why this works better:
  • The wrist-at-peak-with-arm-extended pattern is universal to every
    jump/set shot regardless of how the load phase looks
  • We never need to detect "knees bending + elbow flexing" which was
    the brittle gate
  • We detect a directional change (wrist was ascending, now stopped)
    rather than an absolute velocity threshold
  • False triggers from follow-through/recovery are blocked because
    the wrist must have been ASCENDING to its current position — a
    descending or stationary wrist at shoulder height is rejected

States:
  MONITORING  – default state, watching for upward wrist movement
  ASCENDING   – wrist is actively moving up + elbow extending; tracking apex
  CONFIRMING  – wrist has peaked; verifying it's a real shot
  TRACKING    – shot confirmed; tracking follow-through for shot end

Compatible with:
  • LocalVideoStreamEmulator path
  • WebRTC streaming path
  • PracticeSessionAnalyzer (same update() / reset_for_next_shot() API)
"""

from __future__ import annotations

import logging
from collections import deque
from typing import Dict, Any, Optional, List, Tuple

import cv2
import mediapipe as mp
import numpy as np

logger = logging.getLogger(__name__)


class ApexShotSegmenter:
    """Apex-anchored shot segmenter for streaming frame-by-frame input."""

    # ── States ──────────────────────────────────────────────────────
    MONITORING = "MONITORING"
    ASCENDING = "ASCENDING"
    TRACKING = "TRACKING"

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}

        # ── Pose / side ─────────────────────────────────────────────
        self.min_visibility = float(
            self.config.get("segmentation_min_visibility", 0.30)
        )
        self.side_history_window = int(self.config.get("side_history_window", 20))

        # ── Signal smoothing ────────────────────────────────────────
        self.ema_alpha = float(self.config.get("ema_alpha", 0.35))

        # ── Velocity normalization (local vs WebRTC consistency) ────
        self.expected_fps = float(self.config.get("fps", 30))
        self.expected_dt_ms = 1000.0 / self.expected_fps
        self.dt_clamp_low = float(self.config.get("dt_clamp_low", 0.75))
        self.dt_clamp_high = float(self.config.get("dt_clamp_high", 1.25))

        # ── Ascending detection ─────────────────────────────────────
        # Minimum sustained upward wrist velocity to enter ASCENDING
        # (in normalized-image-coords per second, sign-flipped so positive = up)
        self.ascend_wrist_vel_min = float(self.config.get("ascend_wrist_vel_min", 0.15))
        # Elbow must be opening (positive velocity) OR already >90° to enter
        self.ascend_elbow_vel_min = float(self.config.get("ascend_elbow_vel_min", 2.0))
        self.ascend_elbow_angle_alt_min = float(
            self.config.get("ascend_elbow_angle_alt_min", 85.0)
        )
        # Frames of ascending signal before entering ASCENDING
        self.ascend_frames_required = int(self.config.get("ascend_frames_required", 2))

        # ── Apex (release) confirmation ─────────────────────────────
        # Frames where wrist has NOT improved before we declare it peaked
        self.apex_settle_frames = int(self.config.get("apex_settle_frames", 3))
        # Wrist must be above shoulder by at least this margin (in image-y)
        # Negative margin = wrist can be slightly below shoulder
        self.apex_wrist_above_shoulder_margin = float(
            self.config.get("apex_wrist_above_shoulder_margin", -0.02)
        )
        # Elbow must be at least this extended at the apex
        self.apex_elbow_angle_min = float(self.config.get("apex_elbow_angle_min", 80.0))
        # Knee must be at least this extended at the apex.
        # This blocks false triggers from rebounds where the player is bending
        # down to grab the ball while raising their arms — knees stay bent.
        # Real shots always extend the legs (jump or push), so knee > 90° at apex.
        self.apex_knee_angle_min = float(self.config.get("apex_knee_angle_min", 90.0))
        # Minimum vertical excursion of the wrist during ascent
        # (in normalized image coords — typically 0.03 = 3% of frame height)
        self.apex_min_wrist_excursion = float(
            self.config.get("apex_min_wrist_excursion", 0.03)
        )
        # Stall-based timeout: if the wrist hasn't improved for this long, abort.
        # This replaces the old hard time limit so slow continuous ascents survive.
        self.ascent_stall_timeout_ms = int(
            self.config.get("ascent_stall_timeout_ms", 400)
        )
        # Absolute safety limit — abort even if still ascending (prevents runaway)
        self.max_ascent_duration_ms = int(
            self.config.get("max_ascent_duration_ms", 3000)
        )

        # ── Start backfill ──────────────────────────────────────────
        # How far back (ms) from the ascent onset to place the shot start
        # This captures the preparation/load that preceded the upward motion
        self.start_backfill_ms = int(self.config.get("start_backfill_ms", 200))

        # ── Follow-through / end (reused from v2) ──────────────────
        self.min_release_to_end_ms = int(self.config.get("min_release_to_end_ms", 80))
        self.min_tracking_duration_for_apex_ms = int(
            self.config.get("min_tracking_duration_for_apex_ms", 320)
        )
        self.follow_frames_required = int(self.config.get("follow_frames_required", 2))
        self.wrist_peak_drop_tolerance = float(
            self.config.get("wrist_peak_drop_tolerance", 0.006)
        )
        self.elbow_peak_tolerance_deg = float(
            self.config.get("elbow_peak_tolerance_deg", 2.0)
        )
        self.knee_peak_tolerance_deg = float(
            self.config.get("knee_peak_tolerance_deg", 2.0)
        )
        self.peak_settle_frames = int(self.config.get("peak_settle_frames", 3))

        # ── Safety / anti-retrigger ─────────────────────────────────
        self.cooldown_ms = int(self.config.get("cooldown_ms", 500))
        self.max_tracking_duration_ms = int(
            self.config.get("max_tracking_duration_ms", 1800)
        )
        self.tracking_missing_pose_grace_ms = int(
            self.config.get("tracking_missing_pose_grace_ms", 250)
        )
        self.ascending_missing_pose_grace_ms = int(
            self.config.get("ascending_missing_pose_grace_ms", 150)
        )

        # Reset gating — require the wrist to drop back down between shots
        self.require_reset_between_shots = bool(
            self.config.get("require_reset_between_shots", True)
        )
        self.reset_wrist_below_shoulder_margin = float(
            self.config.get("reset_wrist_below_shoulder_margin", 0.01)
        )
        self.reset_elbow_angle_max = float(
            self.config.get("reset_elbow_angle_max", 130.0)
        )
        self.reset_frames_required = int(self.config.get("reset_frames_required", 3))

        # ── History buffer size (frames) ────────────────────────────
        self.history_buffer_size = int(self.config.get("history_buffer_size", 45))

        # ── MediaPipe ───────────────────────────────────────────────
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=float(
                self.config.get("confidence_threshold", 0.5)
            ),
            min_tracking_confidence=float(self.config.get("confidence_threshold", 0.5)),
        )

        self.reset()

    # ================================================================
    # Public API  (matches PoseShotSegmenter interface)
    # ================================================================

    @property
    def is_shot_active(self) -> bool:
        return self.state == self.TRACKING

    def reset(self) -> None:
        """Full reset — new session."""
        self.state = self.MONITORING

        # Side selection
        self.side_history: List[Tuple[float, float]] = []
        self.shooting_side: Optional[str] = None
        self.locked_shooting_side: Optional[str] = None

        # Signal state
        self.smoothed: Dict[str, float] = {}
        self.prev_smoothed: Dict[str, float] = {}
        self.prev_timestamp_ms: Optional[int] = None
        self.last_valid_pose_timestamp_ms: Optional[int] = None

        # History buffer for start-backfill
        self.signal_history: deque = deque(maxlen=self.history_buffer_size)

        # Ascending state
        self.ascend_counter = 0
        self.ascent_start_timestamp_ms: Optional[int] = None
        self.ascent_start_wrist_y: Optional[float] = None
        self.ascending_locked_side: Optional[str] = None
        self.best_ascent_wrist_y: Optional[float] = None
        self.frames_since_wrist_improved: int = 0
        self.last_wrist_improvement_timestamp_ms: Optional[int] = None

        # Shot timing
        self.shot_start_timestamp_ms: Optional[int] = None
        self.release_timestamp_ms: Optional[int] = None
        self.last_shot_end_timestamp_ms: Optional[int] = None

        # Reset gating
        self.awaiting_reset_after_shot = False
        self.reset_counter = self.reset_frames_required  # first shot needs no reset

        # Follow-through peaks (same as v2)
        self._reset_peak_follow_state()

    def reset_for_next_shot(self) -> None:
        """Reset after a completed shot, keeping session-level state."""
        self.state = self.MONITORING

        # Keep side_history intact for continuity
        self.locked_shooting_side = None

        # Reset signal smoothing so we don't carry stale velocities
        self.smoothed = {}
        self.prev_smoothed = {}
        self.prev_timestamp_ms = None
        self.last_valid_pose_timestamp_ms = None

        # History buffer stays — useful for next shot's start-backfill
        # (old entries will naturally age out)

        # Ascending state
        self.ascend_counter = 0
        self.ascent_start_timestamp_ms = None
        self.ascent_start_wrist_y = None
        self.ascending_locked_side = None
        self.best_ascent_wrist_y = None
        self.frames_since_wrist_improved = 0
        self.last_wrist_improvement_timestamp_ms = None

        # Timing
        self.shot_start_timestamp_ms = None
        self.release_timestamp_ms = None

        # Reset gating
        self.awaiting_reset_after_shot = self.require_reset_between_shots
        self.reset_counter = (
            0 if self.require_reset_between_shots else self.reset_frames_required
        )

        self._reset_peak_follow_state()

    def update(self, frame: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process one frame.  Returns a decision dict compatible with
        PracticeSessionAnalyzer expectations.
        """
        timestamp_ms = int(frame["timestamp_ms"])
        image = frame["image_bgr"]

        decision = self._empty_decision(timestamp_ms)

        # ── Cooldown after previous shot ────────────────────────────
        if self.last_shot_end_timestamp_ms is not None:
            if timestamp_ms - self.last_shot_end_timestamp_ms < self.cooldown_ms:
                return decision

        # ── Pose inference ──────────────────────────────────────────
        pose = self._infer_pose(image)

        if pose is None:
            return self._handle_missing_pose(timestamp_ms, decision)

        self._update_side_history(pose)

        # ── Side selection ──────────────────────────────────────────
        if self.state == self.TRACKING and self.locked_shooting_side:
            side = self.locked_shooting_side
        elif self.state == self.ASCENDING and self.ascending_locked_side:
            side = self.ascending_locked_side
        else:
            side = self._select_side()

        if side is None:
            return self._handle_missing_pose(timestamp_ms, decision)

        if not self._side_visible_for_segmentation(pose, side):
            return self._handle_missing_pose(timestamp_ms, decision)

        self.last_valid_pose_timestamp_ms = timestamp_ms

        # ── Extract & smooth signals ────────────────────────────────
        signals = self._extract_signals(pose, side)
        self._update_smoothed(signals)

        velocities = self._compute_velocities(timestamp_ms)
        if velocities is None:
            decision["shooting_side"] = side
            return decision

        # ── Unpack smoothed values ──────────────────────────────────
        elbow_angle = self.smoothed["elbow_angle"]
        knee_angle = self.smoothed["knee_angle"]
        wrist_y = self.smoothed["wrist_y"]
        shoulder_y = self.smoothed["shoulder_y"]
        # hip_y = self.smoothed["hip_y"]
        # head_y = self.smoothed["head_y"]

        elbow_vel = velocities["elbow_angle"]
        # knee_vel = velocities["knee_angle"]
        wrist_vel_up = -velocities["wrist_y"]  # positive = upward

        wrist_minus_shoulder = shoulder_y - wrist_y  # positive = wrist above shoulder
        wrist_above_shoulder = (
            wrist_minus_shoulder > self.apex_wrist_above_shoulder_margin
        )

        # ── Store in history buffer ─────────────────────────────────
        self.signal_history.append(
            {
                "timestamp_ms": timestamp_ms,
                "wrist_y": wrist_y,
                "shoulder_y": shoulder_y,
                "elbow_angle": elbow_angle,
                "knee_angle": knee_angle,
                "wrist_vel_up": wrist_vel_up,
                "elbow_vel": elbow_vel,
                "side": side,
            }
        )

        # ── Debug logging ───────────────────────────────────────────
        logger.debug(
            "t=%s side=%s state=%s elbow=%.1f knee=%.1f wrist_y=%.4f "
            "wrist_vel_up=%.4f elbow_vel=%.1f wrist_above_sh=%s "
            "reset_ctr=%s awaiting_reset=%s",
            timestamp_ms,
            side,
            self.state,
            elbow_angle,
            knee_angle,
            wrist_y,
            wrist_vel_up,
            elbow_vel,
            wrist_above_shoulder,
            self.reset_counter,
            self.awaiting_reset_after_shot,
        )

        # ════════════════════════════════════════════════════════════
        # STATE MACHINE
        # ════════════════════════════════════════════════════════════

        if self.state == self.MONITORING:
            decision = self._state_monitoring(
                timestamp_ms,
                side,
                elbow_angle,
                knee_angle,
                wrist_y,
                shoulder_y,
                wrist_vel_up,
                elbow_vel,
                wrist_above_shoulder,
                decision,
            )

        elif self.state == self.ASCENDING:
            decision = self._state_ascending(
                timestamp_ms,
                side,
                elbow_angle,
                knee_angle,
                wrist_y,
                shoulder_y,
                wrist_vel_up,
                elbow_vel,
                wrist_minus_shoulder,
                wrist_above_shoulder,
                decision,
            )

        elif self.state == self.TRACKING:
            decision = self._state_tracking(
                timestamp_ms,
                elbow_angle,
                knee_angle,
                wrist_y,
                wrist_minus_shoulder,
                decision,
            )

        # ── Populate common debug fields ────────────────────────────
        decision.update(
            {
                "shooting_side": self.locked_shooting_side
                or self.ascending_locked_side
                or side,
                "elbow_angle": round(float(elbow_angle), 3),
                "knee_angle": round(float(knee_angle), 3),
                "elbow_velocity": round(float(elbow_vel), 3),
                "wrist_velocity_up": round(float(wrist_vel_up), 6),
                "wrist_minus_shoulder": round(float(wrist_minus_shoulder), 6),
                "wrist_above_shoulder": wrist_above_shoulder,
            }
        )

        return decision

    # ================================================================
    # MONITORING state
    # ================================================================

    def _state_monitoring(
        self,
        timestamp_ms: int,
        side: str,
        elbow_angle: float,
        knee_angle: float,
        wrist_y: float,
        shoulder_y: float,
        wrist_vel_up: float,
        elbow_vel: float,
        wrist_above_shoulder: bool,
        decision: Dict[str, Any],
    ) -> Dict[str, Any]:
        # ── Reset gate (only after a completed shot) ────────────────
        if self.awaiting_reset_after_shot:
            wrist_below = (
                shoulder_y - wrist_y
            ) <= self.reset_wrist_below_shoulder_margin
            elbow_relaxed = elbow_angle <= self.reset_elbow_angle_max

            if wrist_below and elbow_relaxed:
                self.reset_counter += 1
            else:
                self.reset_counter = 0

            if self.reset_counter >= self.reset_frames_required:
                self.awaiting_reset_after_shot = False
                logger.debug("Reset gate satisfied at %s ms", timestamp_ms)

        if self.awaiting_reset_after_shot:
            return decision

        # ── Check for ascending pattern ─────────────────────────────
        # Core idea: wrist is moving UP meaningfully, AND the elbow is
        # either opening or already in a shot-like angle range.
        wrist_ascending = wrist_vel_up >= self.ascend_wrist_vel_min
        elbow_opening = (
            elbow_vel >= self.ascend_elbow_vel_min
            or elbow_angle >= self.ascend_elbow_angle_alt_min
        )

        ascending_pattern = wrist_ascending and elbow_opening

        logger.debug(
            "MONITORING | wrist_vel_up=%.4f (thr=%.4f) wrist_ascending=%s "
            "elbow_vel=%.1f elbow_angle=%.1f elbow_opening=%s → pattern=%s",
            wrist_vel_up,
            self.ascend_wrist_vel_min,
            wrist_ascending,
            elbow_vel,
            elbow_angle,
            elbow_opening,
            ascending_pattern,
        )

        if ascending_pattern:
            self.ascend_counter += 1
            if self.ascending_locked_side is None:
                self.ascending_locked_side = side
        else:
            self.ascend_counter = 0
            self.ascending_locked_side = None

        if self.ascend_counter >= self.ascend_frames_required:
            self.state = self.ASCENDING
            self.ascending_locked_side = side
            self.ascent_start_timestamp_ms = timestamp_ms
            self.ascent_start_wrist_y = wrist_y
            self.best_ascent_wrist_y = wrist_y
            self.frames_since_wrist_improved = 0
            self.last_wrist_improvement_timestamp_ms = timestamp_ms

            logger.debug(
                "ASCENDING started at %s ms (side=%s, wrist_y=%.4f)",
                timestamp_ms,
                side,
                wrist_y,
            )

        decision["state"] = self.state
        return decision

    # ================================================================
    # ASCENDING state
    # ================================================================

    def _state_ascending(
        self,
        timestamp_ms: int,
        side: str,
        elbow_angle: float,
        knee_angle: float,
        wrist_y: float,
        shoulder_y: float,
        wrist_vel_up: float,
        elbow_vel: float,
        wrist_minus_shoulder: float,
        wrist_above_shoulder: bool,
        decision: Dict[str, Any],
    ) -> Dict[str, Any]:
        # Force side consistency
        side = self.ascending_locked_side or side

        # ── Timeout checks ──────────────────────────────────────────
        ascent_elapsed = timestamp_ms - self.ascent_start_timestamp_ms

        # Absolute safety limit (prevents runaway in degenerate cases)
        if ascent_elapsed > self.max_ascent_duration_ms:
            logger.debug(
                "Ascent hit absolute safety limit at %s ms — resetting", timestamp_ms
            )
            self._reset_ascending()
            decision["state"] = self.state
            return decision

        # Stall-based timeout: if the wrist hasn't improved for too long,
        # the motion has stalled and this isn't a real shot ascent.
        # This allows slow continuous ascents (like set shots) to survive
        # while still aborting on non-shot arm raises that plateau.
        if self.last_wrist_improvement_timestamp_ms is not None:
            stall_elapsed = timestamp_ms - self.last_wrist_improvement_timestamp_ms
            if stall_elapsed > self.ascent_stall_timeout_ms:
                logger.debug(
                    "Ascent stalled at %s ms (no wrist improvement for %s ms) — resetting",
                    timestamp_ms,
                    stall_elapsed,
                )
                self._reset_ascending()
                decision["state"] = self.state
                return decision

        # ── Track wrist peak ────────────────────────────────────────
        # In image coords, lower Y = higher wrist
        if self.best_ascent_wrist_y is None or wrist_y < self.best_ascent_wrist_y:
            self.best_ascent_wrist_y = wrist_y
            self.frames_since_wrist_improved = 0
            self.last_wrist_improvement_timestamp_ms = timestamp_ms
        else:
            self.frames_since_wrist_improved += 1

        logger.debug(
            "ASCENDING | elapsed=%s wrist_y=%.4f best=%.4f settle=%s/%s "
            "elbow=%.1f wrist_above_sh=%s",
            ascent_elapsed,
            wrist_y,
            self.best_ascent_wrist_y,
            self.frames_since_wrist_improved,
            self.apex_settle_frames,
            elbow_angle,
            wrist_above_shoulder,
        )

        # ── Check if wrist has peaked (apex reached) ────────────────
        if self.frames_since_wrist_improved >= self.apex_settle_frames:
            # Wrist has stopped ascending — evaluate if this is a real shot

            # Check 1: wrist excursion — did it travel enough?
            excursion = (
                self.ascent_start_wrist_y or wrist_y
            ) - self.best_ascent_wrist_y
            excursion_ok = excursion >= self.apex_min_wrist_excursion

            # Check 2: elbow is at least somewhat extended
            elbow_ok = elbow_angle >= self.apex_elbow_angle_min

            # Check 3: wrist reached above shoulder (or close)
            # Use the BEST wrist position, not current
            best_wrist_above = (
                shoulder_y - self.best_ascent_wrist_y
            ) > self.apex_wrist_above_shoulder_margin

            # Check 4: knees are at least somewhat extended
            # Blocks rebounds where the player bends down to grab the ball
            # (knees stay very bent) while raising their arms (wrist goes up).
            # Real shots always involve leg extension — jump or push.
            knee_ok = knee_angle >= self.apex_knee_angle_min

            logger.debug(
                "APEX CHECK | excursion=%.4f (min=%.4f) ok=%s | "
                "elbow=%.1f (min=%.1f) ok=%s | knee=%.1f (min=%.1f) ok=%s | "
                "wrist_above_sh=%s",
                excursion,
                self.apex_min_wrist_excursion,
                excursion_ok,
                elbow_angle,
                self.apex_elbow_angle_min,
                elbow_ok,
                knee_angle,
                self.apex_knee_angle_min,
                knee_ok,
                best_wrist_above,
            )

            if excursion_ok and elbow_ok and best_wrist_above and knee_ok:
                # ── SHOT CONFIRMED ──────────────────────────────────
                # Release timestamp = when the best wrist peak occurred
                # (approximate: the frame where best_ascent_wrist_y was set)
                # We'll use the timestamp from apex_settle_frames ago
                release_ts = self._estimate_peak_timestamp(timestamp_ms)

                # Backfill the shot start
                start_ts = self._backfill_shot_start(release_ts)

                self.state = self.TRACKING
                self.locked_shooting_side = self.ascending_locked_side
                self.shot_start_timestamp_ms = start_ts
                self.release_timestamp_ms = release_ts

                self._reset_peak_follow_state()
                self.post_release_seen_frames = 0
                self.frames_since_any_peak_update = 0

                # Initialize follow-through peaks from current frame
                self._update_followthrough_peaks(
                    timestamp_ms=timestamp_ms,
                    wrist_y=wrist_y,
                    elbow_angle=elbow_angle,
                    knee_angle=knee_angle,
                    wrist_minus_shoulder=wrist_minus_shoulder,
                )

                logger.debug(
                    "SHOT CONFIRMED | start=%s ms | release=%s ms | side=%s | "
                    "excursion=%.4f | elbow_at_apex=%.1f | knee_at_apex=%.1f",
                    start_ts,
                    release_ts,
                    self.locked_shooting_side,
                    excursion,
                    elbow_angle,
                    knee_angle,
                )

                decision.update(
                    {
                        "shot_started": True,
                        "state": self.state,
                        "shot_start_timestamp_ms": start_ts,
                        "release_timestamp_ms": release_ts,
                    }
                )
                return decision
            else:
                # Failed confirmation — not a real shot
                logger.debug(
                    "Apex failed confirmation at %s ms — resetting to MONITORING",
                    timestamp_ms,
                )
                self._reset_ascending()
                decision["state"] = self.state
                return decision

        # ── Abort if wrist starts descending sharply without ever
        #    having gone above shoulder ──────────────────────────────
        # (Catches arm waves / non-shot motions early)
        if ascent_elapsed > 300 and wrist_vel_up < -0.1 and not wrist_above_shoulder:
            logger.debug(
                "Ascent aborted — wrist descending without reaching shoulder at %s ms",
                timestamp_ms,
            )
            self._reset_ascending()
            decision["state"] = self.state
            return decision

        decision["state"] = self.state
        return decision

    # ================================================================
    # TRACKING state  (follow-through → shot end)
    # ================================================================

    def _state_tracking(
        self,
        timestamp_ms: int,
        elbow_angle: float,
        knee_angle: float,
        wrist_y: float,
        wrist_minus_shoulder: float,
        decision: Dict[str, Any],
    ) -> Dict[str, Any]:
        tracking_elapsed = (
            timestamp_ms - self.release_timestamp_ms
            if self.release_timestamp_ms is not None
            else 0
        )

        # ── Track follow-through peaks ──────────────────────────────
        if tracking_elapsed >= self.min_release_to_end_ms:
            self.post_release_seen_frames += 1

            peak_updated = self._update_followthrough_peaks(
                timestamp_ms=timestamp_ms,
                wrist_y=wrist_y,
                elbow_angle=elbow_angle,
                knee_angle=knee_angle,
                wrist_minus_shoulder=wrist_minus_shoulder,
            )

            if peak_updated:
                self.frames_since_any_peak_update = 0
            else:
                self.frames_since_any_peak_update += 1

            combined_peak_ts = self._get_combined_peak_timestamp()

            logger.debug(
                "TRACKING | elapsed=%s peaks wrist=%s elbow=%s knee=%s "
                "combined=%s settle=%s/%s",
                tracking_elapsed,
                self.best_wrist_timestamp_ms,
                self.best_elbow_timestamp_ms,
                self.best_knee_timestamp_ms,
                combined_peak_ts,
                self.frames_since_any_peak_update,
                self.peak_settle_frames,
            )

            # ── Shot complete: all peaks have settled ───────────────
            if (
                combined_peak_ts is not None
                and self.post_release_seen_frames >= self.follow_frames_required
                and tracking_elapsed >= self.min_tracking_duration_for_apex_ms
                and timestamp_ms > combined_peak_ts
                and self.frames_since_any_peak_update >= self.peak_settle_frames
            ):
                end_ts = combined_peak_ts
                start_ts = self.shot_start_timestamp_ms
                release_ts = self.release_timestamp_ms

                logger.debug(
                    "SHOT COMPLETE | start=%s ms | release=%s ms | end=%s ms",
                    start_ts,
                    release_ts,
                    end_ts,
                )

                self.last_shot_end_timestamp_ms = end_ts
                self.reset_for_next_shot()

                decision.update(
                    {
                        "shot_completed": True,
                        "reason": "followthrough_apex",
                        "state": self.state,
                        "shot_start_timestamp_ms": start_ts,
                        "release_timestamp_ms": release_ts,
                        "shot_end_timestamp_ms": end_ts,
                    }
                )
                return decision

        # ── Timeout fallback ────────────────────────────────────────
        if tracking_elapsed >= self.max_tracking_duration_ms:
            combined_peak_ts = self._get_combined_peak_timestamp()
            end_ts = combined_peak_ts if combined_peak_ts is not None else timestamp_ms
            start_ts = self.shot_start_timestamp_ms
            release_ts = self.release_timestamp_ms

            logger.debug(
                "SHOT COMPLETE (timeout) | start=%s ms | release=%s ms | end=%s ms",
                start_ts,
                release_ts,
                end_ts,
            )

            self.last_shot_end_timestamp_ms = end_ts
            self.reset_for_next_shot()

            decision.update(
                {
                    "shot_completed": True,
                    "reason": "timeout_fallback",
                    "state": self.state,
                    "shot_start_timestamp_ms": start_ts,
                    "release_timestamp_ms": release_ts,
                    "shot_end_timestamp_ms": end_ts,
                }
            )
            return decision

        decision["state"] = self.state
        return decision

    # ================================================================
    # Follow-through peak tracking  (reused from v2)
    # ================================================================

    def _reset_peak_follow_state(self) -> None:
        self.peak_follow_wrist_y: Optional[float] = None
        self.peak_follow_timestamp_ms: Optional[int] = None
        self.peak_follow_elbow_angle: Optional[float] = None
        self.peak_follow_knee_angle: Optional[float] = None
        self.peak_follow_wrist_minus_shoulder: Optional[float] = None

        self.best_wrist_y: Optional[float] = None
        self.best_wrist_timestamp_ms: Optional[int] = None
        self.best_elbow_angle: Optional[float] = None
        self.best_elbow_timestamp_ms: Optional[int] = None
        self.best_knee_angle: Optional[float] = None
        self.best_knee_timestamp_ms: Optional[int] = None

        self.frames_since_any_peak_update: int = 0
        self.post_release_seen_frames: int = 0

    def _update_followthrough_peaks(
        self,
        timestamp_ms: int,
        wrist_y: float,
        elbow_angle: float,
        knee_angle: float,
        wrist_minus_shoulder: float,
    ) -> bool:
        peak_updated = False

        if self.best_wrist_y is None or wrist_y < (
            self.best_wrist_y - self.wrist_peak_drop_tolerance
        ):
            self.best_wrist_y = wrist_y
            self.best_wrist_timestamp_ms = timestamp_ms
            peak_updated = True

        if self.best_elbow_angle is None or elbow_angle > (
            self.best_elbow_angle + self.elbow_peak_tolerance_deg
        ):
            self.best_elbow_angle = elbow_angle
            self.best_elbow_timestamp_ms = timestamp_ms
            peak_updated = True

        if self.best_knee_angle is None or knee_angle > (
            self.best_knee_angle + self.knee_peak_tolerance_deg
        ):
            self.best_knee_angle = knee_angle
            self.best_knee_timestamp_ms = timestamp_ms
            peak_updated = True

        combined_end_ts = self._get_combined_peak_timestamp()
        if combined_end_ts == timestamp_ms:
            self.peak_follow_wrist_y = wrist_y
            self.peak_follow_timestamp_ms = timestamp_ms
            self.peak_follow_elbow_angle = elbow_angle
            self.peak_follow_knee_angle = knee_angle
            self.peak_follow_wrist_minus_shoulder = wrist_minus_shoulder

        return peak_updated

    def _get_combined_peak_timestamp(self) -> Optional[int]:
        timestamps = [
            self.best_wrist_timestamp_ms,
            self.best_elbow_timestamp_ms,
            self.best_knee_timestamp_ms,
        ]
        timestamps = [t for t in timestamps if t is not None]
        return max(timestamps) if timestamps else None

    # ================================================================
    # Start backfill
    # ================================================================

    def _backfill_shot_start(self, release_ts: int) -> int:
        """
        Look backward through the signal history to find where the
        upward motion began, then step back a bit more to capture
        the preparation phase.
        """
        if not self.signal_history:
            return release_ts

        # Find the onset of the current ascent:
        # Walk backward from the most recent history entry and find
        # where wrist_vel_up first became consistently positive
        history = list(self.signal_history)

        # Start from the end and walk backward
        onset_ts = release_ts
        consecutive_non_ascending = 0
        threshold = 2  # frames of non-ascending to declare onset

        for i in range(len(history) - 1, -1, -1):
            h = history[i]
            if h["timestamp_ms"] >= release_ts:
                continue  # skip post-release entries

            if h["wrist_vel_up"] < 0.02:  # wrist not ascending
                consecutive_non_ascending += 1
                if consecutive_non_ascending >= threshold:
                    # The frame after this is where ascending began
                    if i + 1 < len(history):
                        onset_ts = history[i + 1]["timestamp_ms"]
                    break
            else:
                consecutive_non_ascending = 0
                onset_ts = h["timestamp_ms"]

        # Step back further to capture preparation
        target_start_ts = onset_ts - self.start_backfill_ms

        # Find the closest history entry to target_start_ts
        best_ts = onset_ts
        for h in history:
            if h["timestamp_ms"] <= target_start_ts:
                best_ts = h["timestamp_ms"]
            elif h["timestamp_ms"] >= onset_ts:
                break

        # Don't let start go past release
        if best_ts >= release_ts:
            best_ts = onset_ts

        return best_ts

    def _estimate_peak_timestamp(self, current_ts: int) -> int:
        """
        The peak occurred apex_settle_frames ago.  Find the approximate
        timestamp from history.
        """
        history = list(self.signal_history)
        if len(history) <= self.apex_settle_frames:
            return current_ts

        idx = max(0, len(history) - 1 - self.apex_settle_frames)
        return history[idx]["timestamp_ms"]

    # ================================================================
    # Ascending state management
    # ================================================================

    def _reset_ascending(self) -> None:
        self.state = self.MONITORING
        self.ascend_counter = 0
        self.ascent_start_timestamp_ms = None
        self.ascent_start_wrist_y = None
        self.ascending_locked_side = None
        self.best_ascent_wrist_y = None
        self.frames_since_wrist_improved = 0
        self.last_wrist_improvement_timestamp_ms = None

    # ================================================================
    # Missing pose handling
    # ================================================================

    def _handle_missing_pose(
        self, timestamp_ms: int, decision: Dict[str, Any]
    ) -> Dict[str, Any]:
        if self.state == self.MONITORING:
            return decision

        if self.last_valid_pose_timestamp_ms is None:
            return decision

        missing_elapsed = timestamp_ms - self.last_valid_pose_timestamp_ms

        if self.state == self.ASCENDING:
            if missing_elapsed <= self.ascending_missing_pose_grace_ms:
                return decision
            logger.debug("Ascending aborted — pose lost at %s ms", timestamp_ms)
            self._reset_ascending()
            decision["state"] = self.state
            return decision

        if self.state == self.TRACKING:
            if missing_elapsed <= self.tracking_missing_pose_grace_ms:
                return decision

            combined_peak_ts = self._get_combined_peak_timestamp()
            end_ts = combined_peak_ts if combined_peak_ts is not None else timestamp_ms
            start_ts = self.shot_start_timestamp_ms
            release_ts = self.release_timestamp_ms

            logger.debug(
                "SHOT COMPLETE (pose lost) | start=%s ms | release=%s ms | end=%s ms",
                start_ts,
                release_ts,
                end_ts,
            )
            self.last_shot_end_timestamp_ms = end_ts
            self.reset_for_next_shot()
            decision.update(
                {
                    "shot_completed": True,
                    "reason": "pose_lost_after_release",
                    "state": self.state,
                    "shot_start_timestamp_ms": start_ts,
                    "release_timestamp_ms": release_ts,
                    "shot_end_timestamp_ms": end_ts,
                }
            )
            return decision

        return decision

    # ================================================================
    # Decision helper
    # ================================================================

    def _empty_decision(self, timestamp_ms: int) -> Dict[str, Any]:
        return {
            "shot_started": False,
            "shot_completed": False,
            "reason": None,
            "state": self.state,
            "shooting_side": self.locked_shooting_side
            or self.ascending_locked_side
            or self.shooting_side,
            "shot_start_timestamp_ms": self.shot_start_timestamp_ms,
            "release_timestamp_ms": self.release_timestamp_ms,
            "shot_end_timestamp_ms": None,
        }

    # ================================================================
    # Pose inference & signal extraction  (same as v2)
    # ================================================================

    def _infer_pose(self, image):
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        result = self.pose.process(rgb)

        if not result.pose_landmarks:
            return None

        landmarks = result.pose_landmarks.landmark
        pl = self.mp_pose.PoseLandmark

        def p(lm):
            lm_point = landmarks[lm.value]
            return np.array(
                [lm_point.x, lm_point.y, lm_point.z, lm_point.visibility], dtype=float
            )

        return {
            "left_shoulder": p(pl.LEFT_SHOULDER),
            "right_shoulder": p(pl.RIGHT_SHOULDER),
            "left_elbow": p(pl.LEFT_ELBOW),
            "right_elbow": p(pl.RIGHT_ELBOW),
            "left_wrist": p(pl.LEFT_WRIST),
            "right_wrist": p(pl.RIGHT_WRIST),
            "left_hip": p(pl.LEFT_HIP),
            "right_hip": p(pl.RIGHT_HIP),
            "left_knee": p(pl.LEFT_KNEE),
            "right_knee": p(pl.RIGHT_KNEE),
            "left_ankle": p(pl.LEFT_ANKLE),
            "right_ankle": p(pl.RIGHT_ANKLE),
            "left_eye": p(pl.LEFT_EYE),
            "right_eye": p(pl.RIGHT_EYE),
            "nose": p(pl.NOSE),
        }

    def _update_side_history(self, pose) -> None:
        left_score = (
            pose["left_wrist"][3]
            + pose["left_elbow"][3]
            + 0.25 * pose["left_shoulder"][3]
        )
        right_score = (
            pose["right_wrist"][3]
            + pose["right_elbow"][3]
            + 0.25 * pose["right_shoulder"][3]
        )
        self.side_history.append((left_score, right_score))
        if len(self.side_history) > self.side_history_window:
            self.side_history.pop(0)

    def _select_side(self) -> Optional[str]:
        if not self.side_history:
            return None
        left = np.median([x[0] for x in self.side_history])
        right = np.median([x[1] for x in self.side_history])
        self.shooting_side = "left" if left > right else "right"
        return self.shooting_side

    def _side_visible_for_segmentation(self, pose, side: str) -> bool:
        required = [
            pose[f"{side}_shoulder"],
            pose[f"{side}_elbow"],
            pose[f"{side}_wrist"],
            pose[f"{side}_hip"],
            pose[f"{side}_knee"],
            pose[f"{side}_ankle"],
        ]
        return all(j[3] >= self.min_visibility for j in required)

    def _extract_signals(self, pose, side) -> Dict[str, float]:
        s = pose[f"{side}_shoulder"]
        e = pose[f"{side}_elbow"]
        w = pose[f"{side}_wrist"]
        h = pose[f"{side}_hip"]
        k = pose[f"{side}_knee"]
        a = pose[f"{side}_ankle"]

        nose = pose["nose"]
        left_eye = pose["left_eye"]
        right_eye = pose["right_eye"]
        head_y = float(np.nanmedian([nose[1], left_eye[1], right_eye[1]]))

        return {
            "elbow_angle": self._angle(s[:3], e[:3], w[:3]),
            "knee_angle": self._angle(h[:3], k[:3], a[:3]),
            "wrist_y": float(w[1]),
            "shoulder_y": float(s[1]),
            "hip_y": float(h[1]),
            "head_y": head_y,
        }

    def _update_smoothed(self, signals: Dict[str, float]) -> None:
        for key, value in signals.items():
            if key not in self.smoothed:
                self.smoothed[key] = float(value)
            else:
                self.smoothed[key] = (
                    self.ema_alpha * float(value)
                    + (1.0 - self.ema_alpha) * self.smoothed[key]
                )

    def _compute_velocities(self, timestamp_ms: int) -> Optional[Dict[str, float]]:
        if self.prev_timestamp_ms is None:
            self.prev_timestamp_ms = timestamp_ms
            self.prev_smoothed = dict(self.smoothed)
            return None

        raw_dt_ms = timestamp_ms - self.prev_timestamp_ms
        if raw_dt_ms <= 0:
            return None

        # Clamped dt for local/WebRTC consistency
        dt_ms = max(
            self.expected_dt_ms * self.dt_clamp_low,
            min(self.expected_dt_ms * self.dt_clamp_high, raw_dt_ms),
        )
        dt_s = dt_ms / 1000.0

        velocities = {}
        for key, value in self.smoothed.items():
            prev = self.prev_smoothed.get(key, value)
            velocities[key] = (value - prev) / dt_s

        self.prev_timestamp_ms = timestamp_ms
        self.prev_smoothed = dict(self.smoothed)
        return velocities

    @staticmethod
    def _angle(a, b, c) -> float:
        ab = a - b
        cb = c - b
        denom = np.linalg.norm(ab) * np.linalg.norm(cb)
        if denom == 0:
            return 180.0
        cos = np.dot(ab, cb) / denom
        cos = np.clip(cos, -1.0, 1.0)
        return float(np.degrees(np.arccos(cos)))


# Alias for drop-in compatibility with session.py
MotionShotSegmenter = ApexShotSegmenter
