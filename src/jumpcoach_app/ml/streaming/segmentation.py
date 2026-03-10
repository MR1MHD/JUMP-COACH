"""
POSE-BASED SHOT SEGMENTATION

Release-anchored shot segmentation for streaming / emulated streaming.

Design:
- Do NOT immediately commit a shot when a load pattern appears.
- First enter a candidate window.
- Only confirm a real shot if a plausible release is detected inside that window.
- When release is confirmed:
    - emit shot_started = True
    - backfill the true shot start timestamp to the earlier candidate start
- End the shot using either:
    - peak follow-through pose
    - pose loss after release
    - max duration fallback

This version keeps start and release detection unchanged and only refines
shot end detection so it fires closer to the peak follow-through moment:
- wrist at / near highest point
- shooting-arm elbow extended
- knees extended
"""

from __future__ import annotations

import logging
from typing import Dict, Any, Optional

import cv2
import mediapipe as mp
import numpy as np

logger = logging.getLogger(__name__)


class PoseShotSegmenter:
    WAITING = "WAITING"
    CANDIDATE = "CANDIDATE"
    TRACKING = "TRACKING"

    def __init__(self, config=None):
        self.config = config or {}

        # Visibility
        self.min_visibility = float(self.config.get("segmentation_min_visibility", 0.45))
        self.side_history_window = int(self.config.get("side_history_window", 20))

        # EMA smoothing
        self.ema_alpha = float(self.config.get("ema_alpha", 0.35))

        # Load / candidate heuristics
        self.knee_bend_vel_threshold = float(self.config.get("knee_bend_vel_threshold", -20.0))
        self.elbow_load_vel_threshold = float(self.config.get("elbow_load_vel_threshold", -15.0))
        self.wrist_minus_shoulder_threshold = float(self.config.get("wrist_minus_shoulder_threshold", 0.01))

        # NEW:
        # Require wrist to still be moving upward during true load.
        # This blocks false re-triggers from lingering follow-through where
        # the wrist is high but already descending.
        self.wrist_load_vel_min = float(self.config.get("wrist_load_vel_min", 0.05))

        self.load_frames_required = int(self.config.get("load_frames_required", 2))
        self.max_candidate_duration_ms = int(self.config.get("max_candidate_duration_ms", 900))
        self.candidate_missing_pose_grace_ms = int(self.config.get("candidate_missing_pose_grace_ms", 200))

        # Release heuristics
        self.min_candidate_to_release_ms = int(self.config.get("min_candidate_to_release_ms", 120))
        self.release_elbow_vel_threshold = float(self.config.get("release_elbow_vel_threshold", 55.0))
        self.release_elbow_angle_min = float(self.config.get("release_elbow_angle_min", 110.0))
        self.release_frames_required = int(self.config.get("release_frames_required", 2))

        # End / peak follow-through heuristics
        self.min_release_to_end_ms = int(self.config.get("min_release_to_end_ms", 80))

        # NEW:
        # Make follow-through completion more conservative so it does not end too early.
        self.min_tracking_duration_for_apex_ms = int(
            self.config.get("min_tracking_duration_for_apex_ms", 320)
        )

        self.follow_frames_required = int(self.config.get("follow_frames_required", 2))

        # Relative peak tracking tolerances
        self.wrist_peak_drop_tolerance = float(self.config.get("wrist_peak_drop_tolerance", 0.006))
        self.elbow_peak_tolerance_deg = float(self.config.get("elbow_peak_tolerance_deg", 2.0))
        self.knee_peak_tolerance_deg = float(self.config.get("knee_peak_tolerance_deg", 2.0))

        # NEW:
        # Require a slightly longer settle window before finalizing end-of-shot.
        self.peak_settle_frames = int(self.config.get("peak_settle_frames", 3))

        # Safety timing
        self.cooldown_ms = int(self.config.get("cooldown_ms", 700))
        self.max_tracking_duration_ms = int(self.config.get("max_tracking_duration_ms", 1800))
        self.tracking_missing_pose_grace_ms = int(self.config.get("tracking_missing_pose_grace_ms", 250))

        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=float(self.config.get("confidence_threshold", 0.5)),
            min_tracking_confidence=float(self.config.get("confidence_threshold", 0.5)),
        )

        self.reset()

    @property
    def is_shot_active(self):
        return self.state == self.TRACKING

    def reset(self):
        self.state = self.WAITING

        self.load_counter = 0
        self.release_counter = 0
        self.follow_counter = 0

        self.shot_start_timestamp_ms = None
        self.release_timestamp_ms = None
        self.last_shot_end_timestamp_ms = None

        self.candidate_start_timestamp_ms = None
        self.candidate_locked_side = None

        self.side_history = []
        self.shooting_side = None
        self.locked_shooting_side = None

        self.smoothed = {}
        self.prev_smoothed = {}
        self.prev_timestamp_ms = None

        self.last_valid_pose_timestamp_ms = None

        self._reset_peak_follow_state()

    def _reset_candidate(self):
        self.state = self.WAITING
        self.load_counter = 0
        self.release_counter = 0
        self.candidate_start_timestamp_ms = None
        self.candidate_locked_side = None
        self.locked_shooting_side = None

        self.smoothed = {}
        self.prev_smoothed = {}
        self.prev_timestamp_ms = None
        self.last_valid_pose_timestamp_ms = None

        self._reset_peak_follow_state()

    def reset_for_next_shot(self):
        self.state = self.WAITING
        self.load_counter = 0
        self.release_counter = 0
        self.follow_counter = 0

        self.shot_start_timestamp_ms = None
        self.release_timestamp_ms = None

        self.candidate_start_timestamp_ms = None
        self.candidate_locked_side = None
        self.locked_shooting_side = None

        self.smoothed = {}
        self.prev_smoothed = {}
        self.prev_timestamp_ms = None
        self.last_valid_pose_timestamp_ms = None

        self._reset_peak_follow_state()

    def _reset_peak_follow_state(self):
        # Legacy peak fields kept for compatibility / debugging
        self.peak_follow_wrist_y = None
        self.peak_follow_timestamp_ms = None
        self.peak_follow_elbow_angle = None
        self.peak_follow_knee_angle = None
        self.peak_follow_wrist_minus_shoulder = None

        # Independent maxima for each required end-of-shot cue
        self.best_wrist_y = None
        self.best_wrist_timestamp_ms = None

        self.best_elbow_angle = None
        self.best_elbow_timestamp_ms = None

        self.best_knee_angle = None
        self.best_knee_timestamp_ms = None

        self.frames_since_any_peak_update = 0
        self.post_release_seen_frames = 0

    def _update_followthrough_peaks(
        self,
        timestamp_ms: int,
        wrist_y: float,
        elbow_angle: float,
        knee_angle: float,
        wrist_minus_shoulder: float,
    ) -> bool:
        """
        Track the three things the user explicitly wants for shot end:
        - highest wrist position  -> minimum wrist_y
        - greatest elbow extension -> maximum elbow_angle
        - greatest knee extension  -> maximum knee_angle

        Returns True if any peak improved on this frame.
        """
        peak_updated = False

        if self.best_wrist_y is None or wrist_y < (self.best_wrist_y - self.wrist_peak_drop_tolerance):
            self.best_wrist_y = wrist_y
            self.best_wrist_timestamp_ms = timestamp_ms
            peak_updated = True

        if self.best_elbow_angle is None or elbow_angle > (self.best_elbow_angle + self.elbow_peak_tolerance_deg):
            self.best_elbow_angle = elbow_angle
            self.best_elbow_timestamp_ms = timestamp_ms
            peak_updated = True

        if self.best_knee_angle is None or knee_angle > (self.best_knee_angle + self.knee_peak_tolerance_deg):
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
        """
        End of shot should not be before any of the required maxima occur.
        Therefore use the latest timestamp among:
        - highest wrist
        - greatest elbow extension
        - greatest knee extension
        """
        timestamps = [
            self.best_wrist_timestamp_ms,
            self.best_elbow_timestamp_ms,
            self.best_knee_timestamp_ms,
        ]
        timestamps = [t for t in timestamps if t is not None]
        if not timestamps:
            return None
        return max(timestamps)

    def update(self, frame: Dict[str, Any]):
        timestamp_ms = int(frame["timestamp_ms"])
        image = frame["image_bgr"]

        shot_started = False
        shot_completed = False
        reason = None

        completed_start_ts = None
        completed_release_ts = None
        completed_end_ts = None

        decision = {
            "shot_started": False,
            "shot_completed": False,
            "reason": None,
            "state": self.state,
            "shooting_side": self.locked_shooting_side or self.candidate_locked_side or self.shooting_side,
            "shot_start_timestamp_ms": self.shot_start_timestamp_ms,
            "release_timestamp_ms": self.release_timestamp_ms,
            "shot_end_timestamp_ms": None,
        }

        if self.last_shot_end_timestamp_ms is not None:
            if timestamp_ms - self.last_shot_end_timestamp_ms < self.cooldown_ms:
                return decision

        pose = self._infer_pose(image)

        if pose is None:
            logger.debug("No pose detected at %s ms", timestamp_ms)
            return self._handle_missing_pose(timestamp_ms, decision)

        self._update_side_history(pose)

        if self.state == self.TRACKING and self.locked_shooting_side is not None:
            side = self.locked_shooting_side
        elif self.state == self.CANDIDATE and self.candidate_locked_side is not None:
            side = self.candidate_locked_side
        else:
            side = self._select_side()

        if side is None:
            logger.debug("Could not determine shooting side at %s ms", timestamp_ms)
            return self._handle_missing_pose(timestamp_ms, decision)

        if not self._side_visible_for_segmentation(pose, side):
            logger.debug("Insufficient pose visibility for segmentation at %s ms (side=%s)", timestamp_ms, side)
            return self._handle_missing_pose(timestamp_ms, decision)

        self.last_valid_pose_timestamp_ms = timestamp_ms

        signals = self._extract_signals(pose, side)
        self._update_smoothed(signals)

        velocities = self._compute_velocities(timestamp_ms)
        if velocities is None:
            decision["shooting_side"] = side
            return decision

        elbow_angle = self.smoothed["elbow_angle"]
        knee_angle = self.smoothed["knee_angle"]
        wrist_y = self.smoothed["wrist_y"]
        shoulder_y = self.smoothed["shoulder_y"]
        hip_y = self.smoothed["hip_y"]

        elbow_vel = velocities["elbow_angle"]
        knee_vel = velocities["knee_angle"]
        wrist_vel_up = -velocities["wrist_y"]
        shoulder_vel_up = -velocities["shoulder_y"]

        wrist_minus_shoulder = shoulder_y - wrist_y
        wrist_above_shoulder = wrist_y < shoulder_y
        shoulder_elevated = shoulder_y < hip_y

        logger.debug(
            "t=%s side=%s candidate_side=%s locked_side=%s state=%s elbow_angle=%.2f knee_angle=%.2f elbow_vel=%.2f knee_vel=%.2f wrist_up=%.4f shoulder_up=%.4f wrist_minus_shoulder=%.4f wrist_above_shoulder=%s shoulder_elevated=%s",
            timestamp_ms,
            side,
            self.candidate_locked_side,
            self.locked_shooting_side,
            self.state,
            elbow_angle,
            knee_angle,
            elbow_vel,
            knee_vel,
            wrist_vel_up,
            shoulder_vel_up,
            wrist_minus_shoulder,
            wrist_above_shoulder,
            shoulder_elevated,
        )

        if self.state == self.WAITING:
            load_pattern = (
                knee_vel <= self.knee_bend_vel_threshold
                and elbow_vel <= self.elbow_load_vel_threshold
                and wrist_minus_shoulder >= self.wrist_minus_shoulder_threshold
                and wrist_vel_up >= self.wrist_load_vel_min
            )

            if load_pattern:
                self.load_counter += 1
                if self.candidate_locked_side is None:
                    self.candidate_locked_side = side
                logger.debug(
                    "LOAD candidate frame %s/%s at %s ms",
                    self.load_counter,
                    self.load_frames_required,
                    timestamp_ms,
                )
            else:
                self.load_counter = 0
                self.candidate_locked_side = None

            if self.load_counter >= self.load_frames_required:
                self.state = self.CANDIDATE
                self.candidate_start_timestamp_ms = timestamp_ms
                self.candidate_locked_side = side
                self.release_counter = 0
                self._reset_peak_follow_state()
                logger.info(
                    "SHOT CANDIDATE started at %s ms (side=%s)",
                    timestamp_ms,
                    side,
                )

        elif self.state == self.CANDIDATE:
            if side != self.candidate_locked_side:
                side = self.candidate_locked_side

            candidate_elapsed = timestamp_ms - self.candidate_start_timestamp_ms

            if candidate_elapsed > self.max_candidate_duration_ms:
                logger.debug(
                    "Discarding candidate at %s ms (candidate timed out)",
                    timestamp_ms,
                )
                self._reset_candidate()
                decision["state"] = self.state
                return decision

            release_pattern = (
                candidate_elapsed >= self.min_candidate_to_release_ms
                and elbow_vel >= self.release_elbow_vel_threshold
                and elbow_angle >= self.release_elbow_angle_min
            )

            if release_pattern:
                self.release_counter += 1
                logger.debug(
                    "RELEASE candidate frame %s/%s at %s ms",
                    self.release_counter,
                    self.release_frames_required,
                    timestamp_ms,
                )
            else:
                self.release_counter = 0

            if self.release_counter >= self.release_frames_required:
                self.state = self.TRACKING
                self.locked_shooting_side = self.candidate_locked_side
                self.shot_start_timestamp_ms = self.candidate_start_timestamp_ms
                self.release_timestamp_ms = timestamp_ms
                self.follow_counter = 0
                shot_started = True

                self._reset_peak_follow_state()
                self.post_release_seen_frames = 0
                self.frames_since_any_peak_update = 0

                self._update_followthrough_peaks(
                    timestamp_ms=timestamp_ms,
                    wrist_y=wrist_y,
                    elbow_angle=elbow_angle,
                    knee_angle=knee_angle,
                    wrist_minus_shoulder=wrist_minus_shoulder,
                )

                logger.info(
                    "SHOT START confirmed at %s ms (backfilled start=%s ms, release=%s ms, side=%s)",
                    timestamp_ms,
                    self.shot_start_timestamp_ms,
                    self.release_timestamp_ms,
                    self.locked_shooting_side,
                )

        elif self.state == self.TRACKING:
            tracking_elapsed = (
                timestamp_ms - self.release_timestamp_ms
                if self.release_timestamp_ms is not None
                else 0
            )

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
                    "FOLLOW-THROUGH peaks | wrist_ts=%s elbow_ts=%s knee_ts=%s combined_ts=%s settle=%s/%s",
                    self.best_wrist_timestamp_ms,
                    self.best_elbow_timestamp_ms,
                    self.best_knee_timestamp_ms,
                    combined_peak_ts,
                    self.frames_since_any_peak_update,
                    self.peak_settle_frames,
                )

                if (
                    combined_peak_ts is not None
                    and self.post_release_seen_frames >= self.follow_frames_required
                    and tracking_elapsed >= self.min_tracking_duration_for_apex_ms
                    and timestamp_ms > combined_peak_ts
                    and self.frames_since_any_peak_update >= self.peak_settle_frames
                ):
                    shot_completed = True
                    reason = "followthrough_apex"

                    completed_start_ts = self.shot_start_timestamp_ms
                    completed_release_ts = self.release_timestamp_ms
                    completed_end_ts = combined_peak_ts

                    logger.info(
                        "SHOT SUMMARY | start=%s ms | release=%s ms | end=%s ms (followthrough_apex)",
                        completed_start_ts,
                        completed_release_ts,
                        completed_end_ts,
                    )

                    self.last_shot_end_timestamp_ms = completed_end_ts
                    self.reset_for_next_shot()

            if not shot_completed and tracking_elapsed >= self.max_tracking_duration_ms:
                shot_completed = True
                reason = "timeout_fallback"

                completed_start_ts = self.shot_start_timestamp_ms
                completed_release_ts = self.release_timestamp_ms
                combined_peak_ts = self._get_combined_peak_timestamp()
                completed_end_ts = combined_peak_ts if combined_peak_ts is not None else timestamp_ms

                logger.info(
                    "SHOT SUMMARY | start=%s ms | release=%s ms | end=%s ms (timeout_fallback)",
                    completed_start_ts,
                    completed_release_ts,
                    completed_end_ts,
                )

                self.last_shot_end_timestamp_ms = completed_end_ts
                self.reset_for_next_shot()

        decision.update(
            {
                "shot_started": shot_started,
                "shot_completed": shot_completed,
                "reason": reason,
                "state": self.state,
                "shooting_side": self.locked_shooting_side or self.candidate_locked_side or side,
                "shot_start_timestamp_ms": completed_start_ts if shot_completed else self.shot_start_timestamp_ms,
                "release_timestamp_ms": completed_release_ts if shot_completed else self.release_timestamp_ms,
                "shot_end_timestamp_ms": completed_end_ts,
                "candidate_start_timestamp_ms": self.candidate_start_timestamp_ms,
                "elbow_angle": round(float(elbow_angle), 3),
                "knee_angle": round(float(knee_angle), 3),
                "elbow_velocity": round(float(elbow_vel), 3),
                "knee_velocity": round(float(knee_vel), 3),
                "wrist_velocity_up": round(float(wrist_vel_up), 6),
                "shoulder_velocity_up": round(float(shoulder_vel_up), 6),
                "wrist_minus_shoulder": round(float(wrist_minus_shoulder), 6),
                "wrist_above_shoulder": wrist_above_shoulder,
                "shoulder_elevated": shoulder_elevated,
            }
        )

        return decision

    def _handle_missing_pose(self, timestamp_ms: int, decision: Dict[str, Any]) -> Dict[str, Any]:
        if self.state == self.WAITING:
            return decision

        if self.last_valid_pose_timestamp_ms is None:
            return decision

        missing_elapsed = timestamp_ms - self.last_valid_pose_timestamp_ms

        if self.state == self.CANDIDATE:
            if missing_elapsed <= self.candidate_missing_pose_grace_ms:
                logger.debug(
                    "Candidate missing-pose grace active at %s ms (%s ms since last valid pose)",
                    timestamp_ms,
                    missing_elapsed,
                )
                return decision

            logger.debug(
                "Discarding candidate at %s ms due to prolonged missing pose",
                timestamp_ms,
            )
            self._reset_candidate()
            decision.update({"state": self.state})
            return decision

        if self.state == self.TRACKING:
            if missing_elapsed <= self.tracking_missing_pose_grace_ms:
                logger.debug(
                    "Tracking missing-pose grace active at %s ms (%s ms since last valid pose)",
                    timestamp_ms,
                    missing_elapsed,
                )
                return decision

            combined_peak_ts = self._get_combined_peak_timestamp()
            end_ts = combined_peak_ts if combined_peak_ts is not None else timestamp_ms
            start_ts = self.shot_start_timestamp_ms
            release_ts = self.release_timestamp_ms

            logger.info(
                "SHOT SUMMARY | start=%s ms | release=%s ms | end=%s ms (pose_lost_after_release)",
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

    def _infer_pose(self, image):
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        result = self.pose.process(rgb)

        if not result.pose_landmarks:
            return None

        landmarks = result.pose_landmarks.landmark
        pl = self.mp_pose.PoseLandmark

        def p(lm):
            l = landmarks[lm.value]
            return np.array([l.x, l.y, l.z, l.visibility], dtype=float)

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
        }

    def _update_side_history(self, pose):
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

    def _select_side(self):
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

    def _extract_signals(self, pose, side):
        s = pose[f"{side}_shoulder"]
        e = pose[f"{side}_elbow"]
        w = pose[f"{side}_wrist"]

        h = pose[f"{side}_hip"]
        k = pose[f"{side}_knee"]
        a = pose[f"{side}_ankle"]

        elbow_angle = self._angle(s[:3], e[:3], w[:3])
        knee_angle = self._angle(h[:3], k[:3], a[:3])

        return {
            "elbow_angle": elbow_angle,
            "knee_angle": knee_angle,
            "wrist_y": w[1],
            "shoulder_y": s[1],
            "hip_y": h[1],
        }

    def _update_smoothed(self, signals):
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

        dt_ms = timestamp_ms - self.prev_timestamp_ms
        if dt_ms <= 0:
            return None

        dt_s = dt_ms / 1000.0
        velocities = {}

        for key, value in self.smoothed.items():
            prev = self.prev_smoothed.get(key, value)
            velocities[key] = (value - prev) / dt_s

        self.prev_timestamp_ms = timestamp_ms
        self.prev_smoothed = dict(self.smoothed)

        return velocities

    @staticmethod
    def _angle(a, b, c):
        ab = a - b
        cb = c - b

        denom = np.linalg.norm(ab) * np.linalg.norm(cb)
        if denom == 0:
            return 180.0

        cos = np.dot(ab, cb) / denom
        cos = np.clip(cos, -1.0, 1.0)
        return float(np.degrees(np.arccos(cos)))


MotionShotSegmenter = PoseShotSegmenter