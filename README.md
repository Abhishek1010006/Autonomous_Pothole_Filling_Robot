# Autonomous Pothole Detection, Alignment & Filling Robot

An end-to-end autonomous road-maintenance robotic system powered by an **NVIDIA Jetson Nano** and **Arduino Nano**. The robot patrols road surfaces in real time using a **TensorRT-accelerated YOLOv8** detector, visually aligns its filling mechanism over detected potholes, actuates a servo-driven hopper to fill them, logs **GPS coordinates** to CSV, and records annotated video. The repository also includes an **Intel RealSense RGB-D volumetric estimation module** for computing pothole surface area, depth profile, and fill volume.
--- 

## Repository Structure

```text
autonomous-pothole-filling-robot/
├── README.md                              # Project documentation, wiring, setup & usage guide
├── LICENSE                                # Repository license
├── .gitignore                             # Ignores recordings, model binaries & cache files
├── config/
│   └── robot_config.yaml                  # Centralized ports, baud rates, thresholds & paths
├── firmware/
│   └── pothole_robot_controller/
│       └── pothole_robot_controller.ino   # Arduino Nano BTS7960 motor & hopper servo firmware
├── jetson/
│   ├── requirements.txt                   # Python dependencies for Jetson Nano
│   ├── config_loader.py                   # YAML configuration loader
│   ├── robot_main.py                      # Dual-mode supervisor (Manual 'M' / Autonomous 'A')
│   ├── manual_control.py                  # Keyboard teleoperation over USB serial
│   └── autonomous_align_fill.py           # TensorRT YOLOv8 inference, alignment, fill & GPS/video log
├── volume_estimation/
│   ├── requirements.txt                   # Python dependencies for RealSense workstation
│   └── realsense_volume.py                # RGB-D GrabCut segmentation & pothole volume estimation
├── scripts/
│   ├── export_onnx.py                     # Export YOLOv8 .pt weights to ONNX
│   ├── build_trt_engine.sh                # Compile FP16 TensorRT .engine on Jetson Nano
│   └── setup_jetson_uart.sh               # Enable /dev/ttyTHS1 UART & dialout permissions
├── models/
│   └── README.md                          # Guide for placing best.pt, best.onnx & .engine files
├── hardware/
│   ├── schematics/
│   │   ├── pothole_robot_diagram.pdf      # Full Fritzing circuit & wiring schematic
│   │   ├── pothole_robot_bom.png          # Hardware Bill of Materials diagram
│   │   └── jetson_nano_pinout.png         # Jetson Nano J41 40-pin header & UART pinout
│   └── docs/
│       └── working_flowchart.png          # End-to-end system workflow diagram
└── recordings/
    └── .gitkeep                           # Output folder for annotated .avi videos & GPS .csv logs
---
```

## Table of Contents

1. [System Architecture & Workflow](#system-architecture--workflow)
2. [Features](#features)
3. [Hardware Bill of Materials (BOM)](#hardware-bill-of-materials-bom)
4. [Wiring & Pin Configuration](#wiring--pin-configuration)
5. [Repository Structure](#repository-structure)
6. [Prerequisites & Installation](#prerequisites--installation)
7. [Model Export & TensorRT Engine Build](#model-export--tensorrt-engine-build)
8. [Running the Robot](#running-the-robot)
9. [RealSense 3D Volume Estimation Module](#realsense-3d-volume-estimation-module)
10. [Serial Communication Protocol](#serial-communication-protocol)
11. [Configuration & Tuning Parameters](#configuration--tuning-parameters)
12. [Data Outputs (Video & GPS Logs)](#data-outputs-video--gps-logs)
13. [Troubleshooting](#troubleshooting)
14. [Future Improvements](#future-improvements)

---

## System Architecture & Workflow

![Working Flowchart](hardware/docs/working_flowchart.png)

```mermaid
flowchart TD
    A[Start System: jetson/robot_main.py] --> B{Operating Mode}
    B -->|Manual Mode| C[Keyboard Teleop: F/B/L/R/P/T/S]
    C -->|Press A| D[Autonomous Mode: jetson/autonomous_align_fill.py]
    B -->|Autonomous Mode| D
    D --> E[Capture 640x480 Frame & Run YOLOv8 TensorRT + NMS]
    E --> F{Pothole Detected?<br/>conf >= 0.40}
    F -->|No| G[Patrol Forward: Send 'F']
    G --> E
    F -->|Yes| H{Horizontally Aligned?<br/>abs error_x <= 70 px}
    H -->|Left of Center| I[Steer Left: Send 'L'] --> E
    H -->|Right of Center| J[Steer Right: Send 'R'] --> E
    H -->|Centered| K{Reached Trigger Row?<br/>cy >= 360 px}
    K -->|No| L[Approach: Send 'F'] --> E
    K -->|Yes| M[Send 'P' to Arduino & Log GPS to CSV]
    M --> N[Arduino Stops, Aligns Hopper & Opens Servo]
    N --> O[Cooldown Wait 8.0s] --> E
    D -->|Press M| C
```

### Subsystem Split
| Subsystem | Compute / Controller | Responsibility |
|---|---|---|
| **Perception & Navigation** | NVIDIA Jetson Nano | Camera capture, YOLOv8 TensorRT inference (`ctypes` + `libcudart`), NMS, visual servoing state machine, NMEA GPS parsing, AVI video & CSV logging |
| **Actuation & Motion** | Arduino Nano (Rev 3.0) | Differential PWM motor control via dual BTS7960 H-bridges and filling-hopper servo actuation over USB serial |
| **Volumetric Analysis** | Host PC + Intel RealSense | RGB-D aligned YOLOv8 detection, GrabCut segmentation, road-surface collar depth estimation, area (cm²) & volume (cm³) integration |

---

## Features

- **Dual-Mode Operation:** Seamless runtime switching between **Manual Keyboard Control (`M`)** and **Autonomous Detection & Filling (`A`)**, with clean `Q` exit handling.
- **Lightweight TensorRT Inference:** Executes compiled YOLOv8 `.engine` models directly on Jetson Nano GPU using Python `ctypes` bindings to `libcudart` (no PyCUDA build required) with OpenCV NMS filtering.
- **Closed-Loop Visual Alignment:** Steers dynamically based on bounding-box centroid offset (`error_x`) and vertical trigger line (`stop_y_px`), followed by a calibrated Arduino hopper-alignment crawl and fill sequence.
- **GPS Geo-Tagging & Evidence Recording:** Non-blocking NMEA (`$GNGGA` / `$GPGGA`) UART GPS parser logs timestamped coordinates, altitude, satellite count, and HDOP to CSV alongside timestamped XVID/MJPG `.avi` footage.
- **RGB-D Volume Estimation:** Standalone Intel RealSense pipeline computes real-world pixel area $dA = Z^2 / (f_x \cdot f_y)$ and integrates depression volume $dV = \max(0, Z - Z_{\text{ref}}) \cdot dA$.
- **Centralized Configuration:** All ports, baud rates, thresholds, and file paths live in `config/robot_config.yaml`.

---

## Hardware Bill of Materials (BOM)

![Robot Components BOM](hardware/schematics/pothole_robot_bom.png)

| Component | Specification | Qty | Purpose |
|---|---|---:|---|
| **NVIDIA Jetson Nano** | Developer Kit (4GB recommended) | 1 | Edge AI inference, GPS logging, mission control |
| **Arduino Nano** | Rev 3.0 (ATmega328P) | 1 | Real-time PWM motor & servo control |
| **Motor Driver (`drv-1012`)** | BTS7960 / IBT-2 43A H-Bridge | 2 | Independent left & right drive channels |
| **DC Motors** | 3V–12V geared DC motors | 4 | 4WD differential-drive chassis |
| **Servo Motor** | High-torque standard servo | 1 | Pothole-filler hopper gate actuation |
| **Battery** | 3S 11.1V 5000mAh LiPo | 1 | Main power source |
| **DC-DC Buck Converter** | `XL4016` high-current step-down | 1 | Regulated 5V supply for Jetson Nano & servo |
| **USB Camera** | 640×480 @ 30 FPS UVC webcam | 1 | Front-facing pothole vision on Jetson Nano |
| **GPS Module** | UART NMEA GPS (115200 baud) | 1 | Geo-tagging filled potholes |
| **Intel RealSense** *(Optional)* | D435 / D435i / D455 | 1 | RGB-D pothole area, depth & volume estimation |

> Full Fritzing wiring diagram: [`hardware/schematics/pothole_robot_diagram.pdf`](hardware/schematics/pothole_robot_diagram.pdf)

---

## Wiring & Pin Configuration

### 1. Arduino Nano ↔ BTS7960 Motor Drivers & Servo

> **Safety Notice:** Always set the `XL4016` buck converter output to **5.0V–5.1V** with a multimeter before connecting the Jetson Nano or servo. Double-check `VM+` / `VM-` battery polarity on both BTS7960 boards before powering on. Power the servo from the external 5V `XL4016` rail—**not** from the Arduino Nano 5V pin—and share a common ground across all boards.

| Component & Pin | Connects To | Notes |
|---|---|---|
| **Right BTS7960** — `R_PWM` | Arduino Nano `D5` | Forward PWM (`RIGHT_RPWM`) |
| **Right BTS7960** — `L_PWM` | Arduino Nano `D6` | Reverse PWM (`RIGHT_LPWM`) |
| **Right BTS7960** — `R_EN`, `L_EN`, `VCC` | Arduino Nano `5V` | Pulled HIGH permanently to enable driver |
| **Right BTS7960** — `GND` | Arduino Nano `GND` | Common logic ground |
| **Left BTS7960** — `R_PWM` | Arduino Nano `D11` | Forward PWM (`LEFT_RPWM`) |
| **Left BTS7960** — `L_PWM` | Arduino Nano `D3` | Reverse PWM (`LEFT_LPWM`) |
| **Left BTS7960** — `R_EN`, `L_EN`, `VCC` | Arduino Nano `5V` | Pulled HIGH permanently to enable driver |
| **Left BTS7960** — `GND` | Arduino Nano `GND` | Common logic ground |
| **Filling Servo** — `Signal` | Arduino Nano `D9` | `SERVO_PIN` (Timer1) |
| **Filling Servo** — `VCC` / `GND` | `XL4016` 5V Out / Common `GND` | Dedicated regulated 5V rail |
| **Arduino Nano** — `USB` | Jetson Nano USB Port | `/dev/ttyUSB0` @ `9600` baud |

- **High-Current Power:** Connect the `11.1V LiPo` (through a main switch and inline fuse) to `VM+` / `VM-` on both BTS7960 screw terminals and to the `XL4016` input. Wire the two right DC motors in parallel to Right `Motor+`/`Motor-` and the two left DC motors in parallel to Left `Motor+`/`Motor-`.

### 2. Jetson Nano 40-Pin Header ↔ GPS Module (`/dev/ttyTHS1`)

![Jetson Nano Pin Configuration](hardware/schematics/jetson_nano_pinout.png)

| GPS Pin | Jetson Nano J41 Header Pin | Signal / Function |
|---|---|---|
| `VCC` | Pin 1 (`3.3V`) or Pin 2 (`5V`)* | Module power (*verify GPS datasheet) |
| `GND` | Pin 6 (`GND`) | Common ground |
| `TX` | Pin 10 (`UART2_RXD` / `D15`) | NMEA data into Jetson (`/dev/ttyTHS1`) |
| `RX` | Pin 8 (`UART2_TXD` / `D14`) | Commands to GPS (`/dev/ttyTHS1`) |

---

## Repository Structure

```text
autonomous-pothole-filling-robot/
├── README.md
├── LICENSE
├── .gitignore
├── config/
│   └── robot_config.yaml
├── firmware/
│   └── pothole_robot_controller/
│       └── pothole_robot_controller.ino
├── jetson/
│   ├── requirements.txt
│   ├── config_loader.py
│   ├── robot_main.py
│   ├── manual_control.py
│   └── autonomous_align_fill.py
├── volume_estimation/
│   ├── requirements.txt
│   └── realsense_volume.py
├── scripts/
│   ├── export_onnx.py
│   ├── build_trt_engine.sh
│   └── setup_jetson_uart.sh
├── models/
│   └── README.md
├── hardware/
│   ├── schematics/
│   │   ├── pothole_robot_diagram.pdf
│   │   ├── pothole_robot_bom.png
│   │   └── jetson_nano_pinout.png
│   └── docs/
│       └── working_flowchart.png
└── recordings/
    └── .gitkeep
```

---

## Prerequisites & Installation

### 1. Flash Arduino Nano Firmware
1. Open `firmware/pothole_robot_controller/pothole_robot_controller.ino` in the **Arduino IDE**.
2. Select **Board:** `Arduino Nano` (Processor: `ATmega328P` or `ATmega328P (Old Bootloader)`).
3. Upload the sketch, prop the wheels off the ground, and verify `F`, `B`, `L`, `R`, `S`, and `P` in the Serial Monitor at `9600` baud.

### 2. Configure Jetson Nano
Ensure JetPack (with CUDA, TensorRT, and L4T OpenCV) is installed, then set up UART and Python dependencies:

```bash
# Configure /dev/ttyTHS1 for GPS and add user to dialout group
bash scripts/setup_jetson_uart.sh
sudo reboot

# After reboot, install Jetson Python dependencies
pip3 install -r jetson/requirements.txt
```

---

## Model Export & TensorRT Engine Build

1. **Export YOLOv8 `.pt` to `.onnx`** (on your training PC):
   ```bash
   pip install ultralytics onnx onnxsim
   python3 scripts/export_onnx.py --weights models/best.pt --imgsz 640 --opset 12
   ```
2. **Copy `models/best.onnx` to the Jetson Nano** and compile the FP16 TensorRT engine:
   ```bash
   bash scripts/build_trt_engine.sh
   ```

---

## Running the Robot

> The `keyboard` library reads `/dev/input` on Linux and requires root privileges. Run with `sudo -E` (and `xhost +local:root` if displaying OpenCV windows on a connected monitor).

### Full Dual-Mode Supervisor (Recommended)
```bash
xhost +local:root
sudo -E python3 jetson/robot_main.py
```

For headless SSH operation (no monitor attached):
```bash
sudo -E python3 jetson/robot_main.py --headless
```

### Keyboard Controls (Manual Mode)
| Key | Action |
|---|---|
| Hold `F` | Drive Forward |
| Hold `B` | Drive Backward |
| Hold `L` | Slight Left Turn |
| Hold `R` | Slight Right Turn |
| Release | Stop Motors |
| Press `P` | Trigger Pothole Filling Action |
| Press `T` | Run Demo Sequence |
| Press `A` | Switch to **Autonomous Mode** |
| Press `Q` | Stop Motors & Exit |

### Running Subsystems Individually
```bash
# Manual control only
sudo -E python3 jetson/manual_control.py

# Autonomous detection, alignment & GPS logging only
sudo -E python3 jetson/autonomous_align_fill.py
```

---

## RealSense 3D Volume Estimation Module

Run on a workstation/laptop equipped with an **Intel RealSense** camera:

```bash
pip install -r volume_estimation/requirements.txt
python3 volume_estimation/realsense_volume.py --model models/best.pt --save-csv recordings/volume_log.csv
```

### Methodology
1. **RGB-D Alignment & Detection:** Aligns depth frames to `640×480` RGB frames (`rs.align(rs.stream.color)`) and detects potholes using YOLOv8.
2. **GrabCut Segmentation:** Extracts the exact pothole contour inside each ROI with morphological open/close filtering (`area >= 500 px`).
3. **Reference Road Depth ($Z_{\text{ref}}$):** Takes the median depth of a 15-pixel collar surrounding the bounding box.
4. **Area & Volume Integration:** Using depth camera intrinsics ($f_x, f_y$), sums pixel surface area $dA = Z^2 / (f_x \cdot f_y)$ and depression volume $dV = \max(0, Z - Z_{\text{ref}}) \cdot dA$ across all contour pixels.

---

## Serial Communication Protocol

**Interface:** USB Serial (`/dev/ttyUSB0`), `9600` baud, 8N1 (single ASCII characters, case-insensitive).

| Command | Arduino Behavior |
|---|---|
| `F` | Drive forward (`LEFT_RPWM = 220`, `RIGHT_RPWM = 220`) |
| `B` | Drive reverse (`LEFT_LPWM = 220`, `RIGHT_LPWM = 220`) |
| `L` | Slight left turn (`LEFT_RPWM = 160`, `RIGHT_RPWM = 220`) |
| `R` | Slight right turn (`LEFT_RPWM = 220`, `RIGHT_RPWM = 160`) |
| `S` | Stop all motors (`0` PWM) |
| `P` | Stop, settle, crawl forward (`ALIGN_CRAWL_MS`), open servo (`0° → 180°` for 3 s), return to `0°` |
| `T` | Execute bench demonstration sequence |

---

## Configuration & Tuning Parameters

Edit `config/robot_config.yaml` to match your hardware setup:

| Parameter | Default | Description |
|---|---:|---|
| `serial.arduino_port` | `/dev/ttyUSB0` | Arduino Nano USB serial device |
| `serial.gps_port` | `/dev/ttyTHS1` | Jetson Nano J41 UART GPS device |
| `control.center_band_px` | `70` | Horizontal alignment deadband from frame center |
| `control.stop_y_px` | `360` | Vertical trigger row (in 480 px frame) |
| `control.fill_cooldown_sec` | `8.0` | Wait window while Arduino finishes align + fill |
| `model.conf_thresh` | `0.40` | Minimum YOLOv8 detection confidence |
| `model.nms_iou_thresh` | `0.45` | Non-Maximum Suppression IoU threshold |

---

## Data Outputs (Video & GPS Logs)

Every autonomous run creates timestamped, non-overwriting files in `recordings/`:

- **Annotated Video:** `recordings/pothole_YYYYMMDD_HHMMSS.avi` (`XVID` codec with automatic `MJPG` fallback).
- **GPS Fill Log:** `recordings/pothole_log_YYYYMMDD_HHMMSS.csv` with columns:
  `timestamp,latitude,lat_dir,longitude,lon_dir,altitude_m,satellites,hdop`

---

## Troubleshooting

- **Motors do not spin:** Verify `R_EN` and `L_EN` on both BTS7960 modules are tied to `5V` and logic `GND` is shared with Arduino `GND`.
- **Robot turns opposite to expected direction:** Confirm left/right motor polarity on `F` first (swap `Motor+`/`Motor-` on any wheel spinning backward).
- **No GPS data on `/dev/ttyTHS1`:** Confirm `scripts/setup_jetson_uart.sh` ran + rebooted, `TX`↔`RX` are crossed, baud rate matches your GPS module, and test outdoors.
- **`cv2.imshow` error under `sudo`:** Run `xhost +local:root` and launch with `sudo -E`, or pass `--headless`.
- **Arduino resets when servo moves:** Power the servo from the external `XL4016` 5V rail with a 470 µF–1000 µF decoupling capacitor across `5V`/`GND`.

---

## Future Improvements

- **Volume-Proportional Dispensing:** Send estimated pothole volume from RealSense directly to Arduino to scale `FILL_OPEN_MS` dynamically.
- **RANSAC Road Plane Fitting:** Replace collar median depth with 3D plane fitting for sloped or cambered roads.
- **Non-Blocking Arduino Firmware:** Convert `delay()` routines to a `millis()` state machine with a serial watchdog so emergency `'S'` stops are instantaneous.
- **ROS 2 Stack:** Package perception, GPS, and motor control into ROS 2 nodes for Nav2 waypoint patrolling.
