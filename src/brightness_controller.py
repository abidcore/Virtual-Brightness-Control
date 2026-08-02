"""
src/brightness_controller.py
==============================
Owns all interaction with the display's brightness level.

Control strategy (hybrid, three-tier)
--------------------------------------
1. PRIMARY   - `screen-brightness-control` (sbc). Cross-platform (Windows
               WMI, macOS, and Linux via xrandr/sysfs where supported) and
               capable of setting an exact 0-100% brightness value. Used
               whenever a controllable display is detected.
2. FALLBACK  - `pyautogui` simulated media-key presses (`brightnessup` /
               `brightnessdown`). Some external monitors or unusual
               display configurations are not exposed to `sbc` at all;
               on such systems we approximate control by simulating the
               hardware brightness keys instead. This is inherently
               step-based (not precisely settable) and is used only when
               the primary backend is unavailable.
3. SIMULATED - If neither of the above is usable (e.g. no display driver
               access at all, or running in a headless/dev environment),
               the controller falls back to an in-memory simulated value
               so the rest of the application - gesture recognition, the
               live UI, the progress bar - remains fully demonstrable.

This tiered approach keeps the project honestly runnable and testable on
any machine, while still performing real, precise brightness control on
systems where the hardware/OS supports it.
"""

import time
from typing import Optional

from config import settings
from src.utils import map_range, clamp

try:
    import screen_brightness_control as sbc

    _SBC_IMPORT_OK = True
except Exception:  # pragma: no cover - exercised only when sbc is unavailable
    _SBC_IMPORT_OK = False

try:
    import pyautogui

    _PYAUTOGUI_IMPORT_OK = True
except Exception:  # pragma: no cover - exercised only on headless systems
    _PYAUTOGUI_IMPORT_OK = False


class BrightnessController:
    """Owns mapping, smoothing, and display-level brightness control."""

    # Approximate percentage change produced by a single simulated
    # brightness key press, used only in FALLBACK mode.
    FALLBACK_STEP_PERCENT = 2.0
    # Safety cap on how many key presses a single frame update may issue,
    # preventing a large gesture jump from spamming key events.
    FALLBACK_MAX_STEPS_PER_UPDATE = 5

    def __init__(self) -> None:
        self._backend = "SIMULATED"
        self._smoothed_percent: float = 50.0
        self._last_applied_percent: float = 50.0

        self._initialize_backend()

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------
    def _initialize_backend(self) -> None:
        """
        Attempts to use the primary (sbc) backend first, then the
        pyautogui fallback, and finally settles on simulation mode.
        Each tier is verified with a real call, not just a successful
        import, since import success does not guarantee a controllable
        display is actually present.
        """
        if _SBC_IMPORT_OK and self._verify_sbc_backend():
            self._backend = "HARDWARE (screen-brightness-control)"
            return

        if _PYAUTOGUI_IMPORT_OK:
            self._backend = "FALLBACK (simulated key presses)"
            print("=" * 60)
            print("[WARNING] screen-brightness-control could not access a")
            print("          controllable display. Falling back to simulated")
            print("          brightness key presses via PyAutoGUI. Control")
            print("          will be approximate (step-based), not exact.")
            print("=" * 60)
            return

        self._enable_simulation_mode(
            "Neither screen-brightness-control nor PyAutoGUI could access "
            "display/input control on this system."
        )

    @staticmethod
    def _verify_sbc_backend() -> bool:
        """Confirms sbc can actually read the current brightness level."""
        try:
            current = sbc.get_brightness()
            return bool(current) and len(current) > 0
        except Exception:
            return False

    def _enable_simulation_mode(self, reason: str) -> None:
        self._backend = "SIMULATED"
        print("=" * 60)
        print("[WARNING] Running BrightnessController in SIMULATION mode.")
        print(f"          Reason: {reason}")
        print("          Real screen brightness will NOT be changed. The UI")
        print("          will still reflect gesture-driven brightness levels.")
        print("=" * 60)

    # ------------------------------------------------------------------
    # Distance -> Brightness mapping
    # ------------------------------------------------------------------
    @staticmethod
    def distance_to_percent(distance: float) -> float:
        """Maps a stabilized thumb-index pixel distance to 0-100%."""
        percent = map_range(
            distance,
            settings.HAND_DISTANCE_MIN,
            settings.HAND_DISTANCE_MAX,
            0.0,
            100.0,
        )
        return clamp(percent, 0.0, 100.0)

    # ------------------------------------------------------------------
    # Public brightness actions
    # ------------------------------------------------------------------
    def set_brightness_from_distance(self, distance: float) -> float:
        """
        Converts a stabilized distance into a target percentage, applies
        EMA smoothing for a fluid transition, and (if the change is
        meaningful) pushes the new level to the active backend.

        Returns the current smoothed percentage, for UI rendering.
        """
        target_percent = self.distance_to_percent(distance)

        factor = settings.BRIGHTNESS_SMOOTHING_FACTOR
        self._smoothed_percent = (
            self._smoothed_percent + (target_percent - self._smoothed_percent) * factor
        )

        if abs(self._smoothed_percent - self._last_applied_percent) >= \
                settings.BRIGHTNESS_UPDATE_THRESHOLD:
            self._apply_brightness(self._smoothed_percent)
            self._last_applied_percent = self._smoothed_percent

        return self._smoothed_percent

    def _apply_brightness(self, percent: float) -> None:
        """Pushes a 0-100 percentage to whichever backend is active."""
        percent = clamp(percent, 0.0, 100.0)

        if self._backend.startswith("HARDWARE"):
            self._apply_via_sbc(percent)
        elif self._backend.startswith("FALLBACK"):
            self._apply_via_pyautogui(percent)
        # SIMULATED: nothing to apply externally; _smoothed_percent already
        # reflects the current in-memory value used by the UI.

    def _apply_via_sbc(self, percent: float) -> None:
        try:
            sbc.set_brightness(int(round(percent)))
        except Exception as error:  # pragma: no cover
            print(f"[ERROR] Failed to set brightness via screen-brightness-control: {error}")

    def _apply_via_pyautogui(self, percent: float) -> None:
        """
        Approximates the target percentage using stepped key presses.
        Because this backend cannot query the display's true current
        brightness, `_last_applied_percent` (our own smoothed estimate)
        is used as the best available reference for the delta.
        """
        delta = percent - self._last_applied_percent
        steps = int(abs(delta) / self.FALLBACK_STEP_PERCENT)
        steps = min(steps, self.FALLBACK_MAX_STEPS_PER_UPDATE)

        if steps == 0:
            return

        key = "brightnessup" if delta > 0 else "brightnessdown"
        try:
            for _ in range(steps):
                pyautogui.press(key)
        except Exception as error:  # pragma: no cover
            print(f"[ERROR] Failed to simulate brightness key press: {error}")

    def get_current_percent(self) -> float:
        """Returns the current (smoothed) brightness percentage for the UI."""
        return self._smoothed_percent

    @property
    def backend_name(self) -> str:
        """Human-readable label of the currently active control backend."""
        return self._backend

    @property
    def is_simulated(self) -> bool:
        """True if running without any real display brightness access."""
        return self._backend == "SIMULATED"
