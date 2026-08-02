"""
src/gesture_detector.py
========================
Translates raw hand-landmark data into a discrete gesture state that the
BrightnessController can act on.

Recognized gesture
--------------------
- BRIGHTNESS_CONTROL : thumb + index finger extended, other three fingers
                        curled -> the thumb-index pixel distance drives
                        the screen brightness level

Any other hand pose (or no hand at all) is treated as IDLE and produces
no brightness change. This is an intentional, restrictive design choice:
by only reacting to one specific, deliberate hand pose, the system avoids
accidental brightness changes caused by incidental hand movement in front
of the camera.

Design notes
------------
- The raw thumb-index distance is extremely sensitive to natural hand
  tremor and MediaPipe landmark jitter. A rolling-average "stabilization"
  window smooths the distance signal before it is converted into a
  brightness percentage.
- The control gesture must be held for GESTURE_HOLD_FRAMES consecutive
  frames before it is confirmed active, so a single stray frame can't
  flip the mode or cause a visible brightness jump.
"""

from collections import deque
from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Tuple

from config import settings
from src.hand_tracker import HandTracker


class Gesture(Enum):
    """All gestures the system can recognize."""
    NONE = auto()
    BRIGHTNESS_CONTROL = auto()


@dataclass
class GestureResult:
    """Container describing the gesture detected on the current frame."""
    gesture: Gesture
    distance: float = 0.0                       # stabilized thumb-index distance
    thumb_point: Tuple[int, int] = (0, 0)
    index_point: Tuple[int, int] = (0, 0)
    raw_label: str = "IDLE"                      # human-readable, shown on the HUD


class GestureDetector:
    """
    Stateful gesture recognizer for the brightness-control pipeline. Holds
    a rolling distance buffer and a mode-transition debounce counter
    between frames.
    """

    THUMB_TIP = 4
    INDEX_TIP = 8

    def __init__(self, tracker: HandTracker) -> None:
        self._tracker = tracker

        # Rolling window of recent raw distances, used to stabilize the
        # brightness signal against frame-to-frame landmark jitter.
        self._distance_history: deque = deque(maxlen=settings.STABILIZATION_WINDOW)

        self._candidate_gesture = Gesture.NONE
        self._candidate_streak = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def detect(self, landmark_list: List[Tuple[int, int, int]]) -> GestureResult:
        """Main entry point: returns the gesture detected on this frame."""
        if not landmark_list:
            self._reset_streak()
            self._distance_history.clear()
            return GestureResult(Gesture.NONE, raw_label="NO HAND")

        fingers = self._tracker.fingers_up(landmark_list)
        thumb, index, middle, ring, pinky = fingers

        thumb_point = self._point_of(landmark_list, self.THUMB_TIP)
        index_point = self._point_of(landmark_list, self.INDEX_TIP)

        # Only thumb + index extended, all other fingers curled, is
        # recognized as the brightness control pose.
        if thumb and index and not middle and not ring and not pinky:
            raw_distance = self._tracker.find_distance(
                self.THUMB_TIP, self.INDEX_TIP, landmark_list
            )
            if raw_distance is None:
                self._distance_history.clear()
                self._reset_streak()
                return GestureResult(Gesture.NONE, thumb_point=thumb_point,
                                      index_point=index_point, raw_label="IDLE")

            stabilized_distance = self._stabilize(raw_distance)

            if not self._debounced(Gesture.BRIGHTNESS_CONTROL):
                return GestureResult(
                    Gesture.NONE, stabilized_distance, thumb_point, index_point,
                    "BRIGHTNESS_CONTROL (confirming)"
                )

            return GestureResult(
                Gesture.BRIGHTNESS_CONTROL, stabilized_distance, thumb_point,
                index_point, "BRIGHTNESS_CONTROL"
            )

        # Any other pose: no control, reset stabilization state so the
        # next control attempt starts from a clean, unbiased average.
        self._distance_history.clear()
        self._reset_streak()
        return GestureResult(Gesture.NONE, thumb_point=thumb_point,
                              index_point=index_point, raw_label="IDLE")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _point_of(landmark_list: List[Tuple[int, int, int]],
                   landmark_id: int) -> Tuple[int, int]:
        for lm_id, x, y in landmark_list:
            if lm_id == landmark_id:
                return x, y
        return 0, 0

    def _stabilize(self, raw_distance: float) -> float:
        """
        Gesture stabilization: returns the rolling average of the last
        STABILIZATION_WINDOW raw distance readings instead of the noisy
        instantaneous value. This is the primary safeguard against
        accidental brightness changes.
        """
        self._distance_history.append(raw_distance)
        return sum(self._distance_history) / len(self._distance_history)

    def _reset_streak(self) -> None:
        self._candidate_gesture = Gesture.NONE
        self._candidate_streak = 0

    def _debounced(self, gesture: Gesture) -> bool:
        """
        Requires a gesture to be seen for GESTURE_HOLD_FRAMES consecutive
        frames before it is considered "confirmed". This prevents a single
        noisy frame from flipping the mode label or triggering an
        unintended brightness change.
        """
        if self._candidate_gesture == gesture:
            self._candidate_streak += 1
        else:
            self._candidate_gesture = gesture
            self._candidate_streak = 1

        return self._candidate_streak >= settings.GESTURE_HOLD_FRAMES
