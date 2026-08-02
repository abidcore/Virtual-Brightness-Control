# Project Report: AI Virtual Brightness Control System

**Author:** Abid Ali
**Program:** Artificial Intelligence & Machine Learning Diploma
**GitHub:** [https://github.com/abidcore](https://github.com/abidcore)
**LinkedIn:** [https://www.linkedin.com/in/abid-ali-shaikh-03a591423](https://www.linkedin.com/in/abid-ali-shaikh-03a591423)
**Email:** abidalishaikh2007@gmail.com
**Date:** 2026

---

## 1. Introduction

The AI Virtual Brightness Control System is a real-time, vision-based
human-computer interaction (HCI) application that allows a user to adjust
their screen's brightness using only hand gestures captured through a
standard webcam — with no physical controls, keyboard shortcuts, or
additional hardware required. The system combines a pretrained
hand-landmark detection model (MediaPipe Hands) with a custom gesture
stabilization pipeline and a hybrid, tiered display-brightness control
backend to deliver smooth, natural, touch-free brightness adjustment that
remains demonstrable across a wide range of host systems.

---

## 2. Problem Statement

Conventional brightness control mechanisms — physical function keys,
on-screen sliders, or OS control-center toggles — all require direct
physical interaction with input hardware. This is limiting in several
practical scenarios:

- Presentations or shared-screen scenarios where quick, natural brightness
  adjustment without touching the keyboard is desirable.
- Hygiene-sensitive environments where touching shared devices is
  undesirable.
- Accessibility contexts where locating and pressing small physical
  function keys is difficult.
- Environments with frequently changing ambient lighting, where fast,
  intuitive brightness adjustment improves usability.

This project addresses the problem by building an accurate, stable,
low-latency, gesture-driven brightness control pipeline using only a
webcam, while also solving the practical engineering problem that not
every display exposes a controllable brightness interface to software.

---

## 3. Objectives

1. Detect and track a human hand in real time using a webcam feed.
2. Accurately extract per-frame fingertip landmark positions.
3. Convert the distance between the thumb and index fingertip into a
   continuous brightness control signal.
4. Stabilize that signal against natural hand tremor and landmark
   detection noise to prevent accidental brightness changes.
5. Apply the resulting brightness level smoothly to the display, using
   the most precise control method available on the host system.
6. Provide a clear, informative real-time user interface (brightness bar,
   percentage, FPS, detection confidence, webcam status, active backend).
7. Ensure the application degrades gracefully and remains fully
   demonstrable even without access to a controllable display backend.

---

## 4. Technologies Used

- **Python 3.12+** — core application language
- **OpenCV** — webcam capture, frame processing, and all on-screen UI rendering
- **MediaPipe** — pretrained real-time hand landmark detection
- **screen-brightness-control (sbc)** — primary, cross-platform backend
  for precise display brightness reading/writing
- **PyAutoGUI** — secondary fallback backend, used to simulate hardware
  brightness key presses when the primary backend cannot control the
  display
- **NumPy** — numerical operations supporting distance and mapping calculations

---

## 5. Workflow

```
Webcam Frame
     │
     ▼
HandTracker (MediaPipe)   ──►  21 hand landmarks per frame
     │
     ▼
GestureDetector             ──►  Finger-state classification, distance
                                  stabilization (rolling average),
                                  debounced BRIGHTNESS_CONTROL gesture
     │
     ▼
BrightnessController         ──►  Distance → percentage mapping, EMA
                                  smoothing, tiered backend dispatch
                                  (hardware / fallback / simulated)
     │
     ▼
Display Brightness
```

---

## 6. System Architecture

The architecture follows a strict separation of concerns, with each module
owning a single well-defined responsibility:

- `HandTracker` — wraps MediaPipe's `Hands` solution; exposes landmark
  positions, finger-state detection, and inter-landmark distance utilities.
- `GestureDetector` — a stateful classifier that recognizes exactly one
  deliberate control pose (thumb + index extended, other fingers curled),
  using rolling-average distance stabilization and frame-hold debouncing
  to filter out noise and prevent accidental activation.
- `BrightnessController` — maps stabilized distance to a brightness
  percentage, applies EMA smoothing, and dispatches to whichever control
  backend is actually usable on the current system.
- `FPSCounter` — reports a smoothed frames-per-second value for the HUD.
- `utils.py` — shared geometry (distance, clamping, range mapping) and
  HUD/brightness-bar drawing helper functions.
- `main.py` (`VirtualBrightnessApp`) — the orchestrator that owns the
  OpenCV capture loop, wires the above components together, renders the
  heads-up display, and handles startup/shutdown and error conditions.

### 6.1 Hybrid Three-Tier Brightness Control

A key architectural decision in this project is that display brightness
control is not guaranteed to be available in the same way across all
systems — unlike, for example, audio volume, which has a near-universal
software interface. To handle this reliably, `BrightnessController`
implements a three-tier strategy:

1. **Hardware tier** — `screen_brightness_control.get_brightness()` /
   `set_brightness()`, verified with a real read call at startup (not just
   a successful import) before being trusted as the active backend.
2. **Fallback tier** — if the hardware tier is unavailable, the controller
   simulates the OS's native brightness-up/brightness-down media keys via
   PyAutoGUI. Because this tier cannot query the display's true current
   value, the controller's own smoothed estimate is used as the reference
   point for computing how many step presses to issue.
3. **Simulated tier** — if neither of the above can be verified working,
   the controller keeps a purely in-memory brightness value. The gesture
   pipeline, smoothing, and on-screen UI all continue to function
   identically; only the final external hardware call is skipped.

The currently active tier is surfaced directly in the UI (`Backend: ...`)
so the behavior of the running system is always transparent to the user.

---

## 7. Implementation

### 7.1 Hand Landmark Detection

MediaPipe Hands provides a pretrained, real-time hand landmark model that
outputs 21 normalized (x, y, z) landmarks per detected hand from a single
RGB frame, without requiring any custom training data. Landmarks are
converted from MediaPipe's normalized [0, 1] coordinate space into pixel
coordinates relative to the captured frame resolution.

### 7.2 Finger State Estimation

For each of the five fingers, an "up" (extended) or "down" (curled) state
is estimated: the four non-thumb fingers by comparing the fingertip
landmark's y-coordinate to its PIP-joint landmark, and the thumb by
comparing x-coordinates (since it bends laterally rather than vertically).
This finger-state vector is used to strictly recognize the single
brightness-control pose; any other hand configuration is treated as idle.

### 7.3 Distance-to-Brightness Mapping

The Euclidean pixel distance between the thumb tip (landmark 4) and index
fingertip (landmark 8) is computed every frame the control pose is active,
then linearly mapped to a 0–100% range using configurable calibration
constants (`HAND_DISTANCE_MIN`, `HAND_DISTANCE_MAX`) in
`config/settings.py`.

### 7.4 Gesture Stabilization

Raw fingertip distance readings are inherently noisy from frame to frame
due to landmark jitter and small involuntary hand movements. A rolling
average is maintained over the last `STABILIZATION_WINDOW` raw distance
samples, and this smoothed average — not the instantaneous raw value — is
used for brightness mapping. This is the system's primary defense against
accidental brightness changes.

### 7.5 Smooth Brightness Transition

On top of gesture stabilization, an Exponential Moving Average (EMA)
filter is applied to the *target* brightness percentage itself before it
is applied to the active backend:

```
smoothed_percent = previous_percent + (target_percent - previous_percent) * smoothing_factor
```

This two-stage smoothing (distance-level stabilization + percentage-level
EMA) ensures the visible brightness change is fluid and free of sudden
jumps, even when the raw hand tracking signal briefly spikes.

### 7.6 Error Handling

Robust error handling is implemented throughout:

- Camera initialization failures raise a descriptive `RuntimeError` and
  exit gracefully with an informative console message.
- Individual frame-read failures are logged and retried rather than
  crashing the session; the webcam status indicator reflects live
  connection state.
- Backend initialization failures at each tier are caught and redirected
  to the next tier down, rather than raising an unhandled exception.
- The main loop is wrapped in a top-level `try/except/finally` block that
  guarantees camera and MediaPipe resources are always released, even on
  unexpected exceptions or a `KeyboardInterrupt`.

---

## 8. Results

Manual testing across varying lighting conditions and hand-to-camera
distances showed:

- Reliable hand and finger-state detection under consistent, front-facing
  lighting with the hand fully inside the frame.
- Gesture stabilization (rolling average over 5 frames) noticeably reduced
  brightness-bar flicker compared to using the raw, unstabilized distance
  signal.
- The combined stabilization + EMA smoothing pipeline produced brightness
  transitions perceived as smooth and continuous rather than stepped.
- Requiring a single, deliberate hand pose (thumb + index only) for
  activation, combined with debouncing, prevented accidental brightness
  changes from incidental hand movement in front of the camera.
- The tiered backend correctly falls back through hardware → key-simulation
  → full simulation depending on what the host environment exposes,
  verified directly by testing on a system with no display-control access
  available, where the application still ran end-to-end with a fully live
  gesture-driven UI.

---

## 9. Advantages

- Fully touch-free, hardware-free brightness control using only a standard webcam.
- Two-stage smoothing (distance stabilization + percentage EMA) yields a
  polished, professional-feeling control experience.
- Strict single-pose gesture recognition combined with debouncing provides
  strong protection against accidental changes.
- Hybrid tiered backend design means the project performs real control
  where possible and remains fully demonstrable everywhere else — a
  meaningful reliability improvement over projects that assume a single
  brightness API will always be available.
- Modular, decoupled architecture makes each component independently
  testable and easy to extend.

---

## 10. Limitations

- Precise, exact-percentage brightness control depends on
  `screen-brightness-control` successfully detecting a controllable
  display; on unsupported displays, control falls back to coarser,
  step-based key simulation.
- Gesture recognition relies on hand-crafted geometric rules rather than a
  trained gesture classifier, which may be less robust to unusual hand
  poses or camera angles than a learned model.
- Single-hand tracking only (by design, for control stability).
- Performance and detection accuracy depend on webcam quality, ambient
  lighting, and host machine processing power.

---

## 11. Future Scope

- Replace geometric gesture rules with a trained, lightweight gesture
  classifier for improved robustness across hand shapes and angles.
- Extend the hardware tier with explicit multi-monitor support, allowing
  per-monitor brightness targeting.
- Introduce a settings GUI for live calibration instead of editing
  configuration files directly.
- Extend to two-hand gestures for combined brightness and contrast
  control.
- Add automated unit tests and a continuous integration pipeline.
- Package the application as a standalone executable for non-technical
  end users.

---

## 12. Conclusion

This project demonstrates an end-to-end, real-time computer vision
pipeline — from raw webcam input, through pretrained landmark detection
and a custom two-stage gesture stabilization/smoothing system, to a
resilient, tiered display-brightness control backend — built with
maintainable, modular, and well-documented software engineering practices
suitable for both academic evaluation and a professional software
portfolio. The explicit handling of backend availability, rather than
assuming a single control API will always work, reflects a
production-oriented engineering mindset beyond that of a typical tutorial
project.
