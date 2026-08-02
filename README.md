<div align="center">

# 🔆 AI Virtual Brightness Control System

### Control your screen's brightness using only hand gestures, in real time — powered by Computer Vision and AI.

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.9%2B-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10%2B-00A98F?style=for-the-badge&logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active-success?style=for-the-badge)

</div>

---

## 📌 Project Description

**AI Virtual Brightness Control System** is a real-time, vision-based
application that lets you adjust your screen's brightness purely through
hand gestures captured by a standard webcam. It uses **Google's MediaPipe
Hands** model to track 21 hand landmarks per frame, converts the distance
between your thumb and index fingertip into a target brightness level
through a custom **gesture stabilization pipeline**, and applies that level
using a **hybrid, three-tier control backend** — precise hardware control
via `screen-brightness-control` where available, a `pyautogui`-based key
simulation fallback where it isn't, and a fully functional simulation mode
for demonstration on any machine.

This project was built as a portfolio piece for an **AI & Machine Learning
diploma**, with an emphasis on clean architecture, modular design, and
production-style engineering practices rather than a quick single-file
script.

> 💡 Pinch your fingers together to dim the screen, spread them apart to
> brighten it — no keyboard, no slider, no touch required.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🖐️ **Real-time hand tracking** | 21-point hand landmark detection via MediaPipe, running live from webcam input |
| 🔆 **Distance-based brightness control** | Thumb-to-index fingertip distance is linearly mapped to a 0–100% brightness level |
| 🪄 **Smooth brightness adjustment** | Exponential Moving Average (EMA) filter on the target brightness prevents abrupt jumps |
| 📉 **Gesture stabilization** | A rolling-average window smooths the raw fingertip distance before conversion, filtering out landmark jitter and preventing accidental changes |
| 📊 **Dynamic brightness progress bar** | Live, color-coded vertical bar that fills/empties in real time |
| 🔢 **Live brightness percentage** | On-screen numeric readout of the current brightness level |
| 📈 **Live FPS counter** | On-screen, smoothed real-time frame rate |
| 🎯 **Detection confidence display** | Live MediaPipe hand-detection confidence score |
| 📷 **Webcam status indicator** | Visual ONLINE/OFFLINE indicator with automatic recovery on frame-read failure |
| ⌨️ **Safe exit shortcut** | Press `Q` or `ESC` to shut down cleanly at any time |
| 🛡️ **Robust error handling** | Graceful handling of missing cameras, dropped frames, and unavailable display-control backends |
| 🔀 **Hybrid control backend** | Automatically selects real hardware control, a key-simulation fallback, or a full UI-only simulation mode depending on what the host system supports |
| 🎨 **Clean professional UI overlay** | Semi-transparent HUD panel with FPS, webcam, confidence, mode, and active backend all visible at a glance |
| 🎚️ **Adjustable sensitivity** | Distance calibration, smoothing factors, and debounce timing are all tunable in a single settings file |
| ⚡ **Performance optimized** | Threshold-gated system calls avoid redundant brightness updates every frame |

---

## 🛠️ Technology Stack

- **Python 3.12+**
- **[OpenCV](https://opencv.org/)** — video capture, image processing, on-screen UI rendering
- **[MediaPipe](https://developers.google.com/mediapipe)** — real-time hand landmark detection
- **[screen-brightness-control](https://github.com/Crozzers/screen_brightness_control)** — cross-platform primary backend for reading/setting display brightness
- **[PyAutoGUI](https://pyautogui.readthedocs.io/)** — simulated brightness key presses, used as a fallback backend
- **[NumPy](https://numpy.org/)** — numerical operations and coordinate math

---

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/abidcore/AI-Virtual-Brightness-Control.git
cd AI-Virtual-Brightness-Control
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> ⚠️ **Note:** Real brightness control depends on what your display/OS
> exposes. `screen-brightness-control` works out of the box on most
> laptop displays (Windows WMI, macOS, and many Linux setups). If your
> specific monitor isn't controllable through it, the app automatically
> falls back to simulated brightness key presses via PyAutoGUI. If
> neither is available, the app still runs completely in a simulation
> mode with a fully live, gesture-driven UI.

### 4. Run the application

```bash
python main.py
```

Press **`Q`** or **`ESC`** in the video window at any time to exit safely.

---

## 🎮 Usage Instructions

| Gesture | Action |
|---|---|
| 👍☝️ Thumb + index finger extended, other fingers curled | Brightness control mode — move fingers apart to brighten, together to dim |
| Any other hand pose | Ignored (no brightness change) — this is intentional and prevents accidental adjustments |

All thresholds (distance range, smoothing factors, hold-frame counts,
update thresholds, etc.) can be tuned in **`config/settings.py`** without
touching any application logic.

---

## 📂 Folder Structure

```
AI-Virtual-Brightness-Control/
│
├── main.py                    # Application entry point / main loop
├── requirements.txt           # Python dependencies
├── README.md                  # Project documentation (this file)
├── LICENSE                    # MIT License
├── .gitignore                 # Git ignore rules
│
├── assets/
│   ├── demo.png                # Screenshot placeholder
│   └── logo.png                # Project logo placeholder
│
├── config/
│   ├── __init__.py
│   └── settings.py             # Centralized, tunable configuration
│
├── src/
│   ├── __init__.py
│   ├── hand_tracker.py         # MediaPipe hand detection wrapper
│   ├── gesture_detector.py     # Gesture recognition & stabilization engine
│   ├── brightness_controller.py # Hybrid 3-tier brightness control + smoothing
│   ├── utils.py                 # Geometry helpers & HUD/brightness-bar drawing
│   └── fps.py                   # FPS counter utility
│
└── docs/
    └── project_report.md       # Detailed technical project report
```

---

## 🖼️ Screenshots

> Replace the placeholder image below with an actual screen capture of the
> application running (webcam feed + hand landmarks + brightness bar HUD).

<div align="center">
  <img src="assets/demo.png" alt="AI Virtual Brightness Control System Demo" width="700"/>
</div>

---

## ✅ Advantages

- Fully touch-free, hardware-free brightness control using only a standard webcam
- Real-time responsiveness with two-stage smoothing for a polished feel
- Strong protection against accidental changes: a single, deliberate hand
  pose is required, backed by rolling-average stabilization and frame-hold
  debouncing
- Hybrid backend design means the project performs real control where
  possible, and remains fully demonstrable everywhere else
- Cleanly separated, independently testable modules (tracking, gesture
  logic, and display control are fully decoupled)

---

## 🚀 Future Scope

- 🧠 Replace geometric gesture rules with a trained lightweight gesture classifier for greater robustness
- 🎚️ Add a settings GUI for live calibration instead of editing config files
- 🖥️ Extend hardware backend support for multi-monitor setups with per-monitor brightness control
- ✋ Two-hand gestures for combined brightness + contrast control
- 📈 Session analytics: gesture accuracy and usage logging
- 🧪 Automated unit tests with `pytest` and a CI pipeline via GitHub Actions
- 📦 Packaging as a standalone executable (PyInstaller) for non-technical users
- ♿ Accessibility-focused calibration mode for users with limited hand mobility

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 👤 Author

**Abid Ali**
AI & Machine Learning Diploma Student

- GitHub: [@abidcore](https://github.com/abidcore)
- LinkedIn: [Abid Ali Shaikh](https://www.linkedin.com/in/abid-ali-shaikh-03a591423)
- Email: abidalishaikh2007@gmail.com

---

<div align="center">

⭐ If you found this project useful, consider giving it a star on GitHub!

</div>
