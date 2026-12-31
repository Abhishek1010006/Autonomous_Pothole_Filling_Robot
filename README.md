# Autonomous Pothole Detection, Alignment & Filling Robot

An end-to-end autonomous road-maintenance robotic system powered by an **NVIDIA Jetson Nano** and **Arduino Nano**.

The robot uses a camera and a TensorRT-accelerated YOLOv8 model to detect potholes on road surfaces. Once a pothole is detected, it approaches the target, visually aligns its filling mechanism, and activates a servo-controlled hopper to dispense filling material.

The system also records annotated video footage and GPS coordinates of detected and filled potholes. An additional Intel RealSense RGB-D module provides pothole area, depth and volume estimation.

---

## 1. Project Overview

Road maintenance and pothole identification are traditionally dependent on manual inspection. This project aims to automate pothole detection and filling using computer vision, embedded systems and robotic actuation.

### How the Robot Works

1. The front-facing camera continuously captures road images.
2. The YOLOv8 model processes the images and detects potholes.
3. The robot identifies the pothole's position relative to the camera frame.
4. It adjusts its movement to align the filling mechanism with the detected pothole.
5. Once the pothole reaches the configured filling position, the Jetson sends a command to the Arduino.
6. The Arduino stops the robot, performs the hopper alignment movement and activates the servo.
7. The filling operation is completed, and the robot resumes its detection process.
8. GPS coordinates and annotated video footage are saved for documentation.

### Main Features

- Real-time pothole detection using YOLOv8.
- GPU-accelerated inference using NVIDIA TensorRT.
- Autonomous visual alignment and approach.
- Manual keyboard-based robot control.
- Arduino-based motor and servo control.
- GPS-based location logging.
- Automatic video recording with detection annotations.
- Optional RGB-D pothole area and volume estimation using Intel RealSense.
- Centralized configuration through YAML.

---

## 2. System Architecture

The project is divided into three major subsystems.

| Subsystem | Hardware | Responsibility |
|---|---|---|
| Perception and Navigation | NVIDIA Jetson Nano | Image processing, pothole detection, visual alignment, GPS and video logging |
| Motion and Actuation | Arduino Nano | Motor control, PWM generation and hopper servo operation |
| Volumetric Estimation | Host PC and Intel RealSense | Pothole segmentation, depth analysis and volume estimation |

### Communication Between Components

**Jetson Nano → Arduino Nano**

The Jetson communicates with the Arduino through USB serial communication at 9600 baud.

It sends single-character commands for movement and filling operations.

**Camera → Jetson Nano**

The USB camera provides live video frames for pothole detection and visual alignment.

**GPS → Jetson Nano**

The GPS module communicates through the Jetson's UART interface and provides NMEA location data.

**Intel RealSense → Host PC**

The RealSense camera provides RGB and depth frames for the separate volumetric estimation module.

---

## 3. Hardware Requirements

Before starting the project, arrange the following components.

### Main Components

| Component | Specification | Quantity |
|---|---|---:|
| NVIDIA Jetson Nano | Developer Kit, 4GB recommended | 1 |
| Arduino Nano | ATmega328P | 1 |
| Motor Driver | BTS7960 / IBT-2 | 2 |
| DC Geared Motors | 3V–12V | 4 |
| Servo Motor | High-torque standard servo | 1 |
| Battery | 3S LiPo, 11.1V, 5000mAh | 1 |
| Buck Converter | XL4016 | 1 |
| USB Camera | 640 × 480, 30 FPS | 1 |
| GPS Module | UART NMEA GPS | 1 |
| Intel RealSense | D435 / D435i / D455 | 1 (Optional) |

Additional requirements:

- Robot chassis and mounting hardware.
- Filling hopper and mechanical dispensing arrangement.
- Power distribution wiring.
- Main power switch.
- Inline fuse.
- Jumper wires and connectors.
- Suitable battery charger.

The Intel RealSense is optional and is not required for the main Jetson-based detection and filling workflow.

---

## 4. Hardware Assembly and Wiring

Before powering the system, assemble the chassis, install the motors and mount the electronic components securely.

### 4.1 Chassis and Mechanical Assembly

The robot uses a four-wheel differential-drive arrangement.

- Install four geared DC motors on the chassis.
- Connect the two motors on the right side to one motor driver.
- Connect the two motors on the left side to the other motor driver.
- Mount the filling hopper and servo mechanism.
- Position the USB camera at the front of the robot with a clear view of the road.
- Secure the Jetson Nano, Arduino, battery and motor drivers.
- Mount the GPS module where it has a suitable view of the sky.

Ensure that the hopper mechanism can operate without obstructing the camera or wheels.

### 4.2 Power Distribution

The 3S LiPo battery provides the main power source.

The battery is connected through a main switch and inline fuse to:

- Both BTS7960 motor drivers.
- The XL4016 buck converter.

The buck converter supplies the regulated voltage required by the electronics.

**Important:** Set and verify the buck converter output with a multimeter before connecting any electronics. Confirm the required input voltage and current for each device. Do not connect the Jetson directly to the battery.

Use a common ground for the Arduino, motor-driver logic and servo supply.

### 4.3 Arduino to BTS7960 Connections

#### Right Motor Driver

| BTS7960 Pin | Arduino Nano Pin |
|---|---|
| R_PWM | D5 |
| L_PWM | D6 |
| R_EN | 5V |
| L_EN | 5V |
| VCC | 5V |
| GND | GND |

#### Left Motor Driver

| BTS7960 Pin | Arduino Nano Pin |
|---|---|
| R_PWM | D11 |
| L_PWM | D3 |
| R_EN | 5V |
| L_EN | 5V |
| VCC | 5V |
| GND | GND |

Connect the two right-side motors in parallel to the right driver and the two left-side motors in parallel to the left driver.

Verify motor polarity before operating the robot.

### 4.4 Servo Connections

| Servo Wire | Connection |
|---|---|
| Signal | Arduino D9 |
| VCC | Regulated 5V supply |
| GND | Common GND |

Power the servo from an appropriately rated external supply rather than relying on the Arduino's 5V pin.

### 4.5 Arduino to Jetson Communication

Connect the Arduino Nano to the Jetson Nano using a USB cable.

The expected serial configuration is:

| Parameter | Value |
|---|---|
| Interface | USB Serial |
| Device | `/dev/ttyUSB0` |
| Baud Rate | 9600 |
| Format | 8N1 |

The actual serial device may differ depending on the connected hardware.

### 4.6 GPS to Jetson Nano

The GPS module connects to the Jetson Nano J41 40-pin header.

| GPS Pin | Jetson J41 Pin | Function |
|---|---|---|
| VCC | Pin 1 (3.3V) or Pin 2 (5V) | Module power |
| GND | Pin 6 | Ground |
| TX | Pin 10 | UART RX |
| RX | Pin 8 | UART TX |

Check the GPS module datasheet before choosing its supply voltage.

Expected UART device:

`/dev/ttyTHS1`

The GPS baud rate must match the actual module configuration. The project configuration should be checked before operation.

### 4.7 Camera Connection

Connect the USB camera to a USB port on the Jetson Nano.

The configured camera resolution is:

- Resolution: 640 × 480
- Frame Rate: 30 FPS
- Interface: USB UVC

### Complete Wiring Diagram

Refer to the following files for the visual wiring information:

- `hardware/schematics/pothole_robot_diagram.pdf`
- `hardware/schematics/jetson_nano_pinout.png`
- `hardware/schematics/pothole_robot_bom.png`

---

## 5. Repository Structure

```text
autonomous-pothole-filling-robot/
├── README.md                               # Full end-to-end docs with embedded hardware images & Mermaid diagram
├── LICENSE                                 # MIT License
├── .gitignore                              # Excludes weights (*.pt/*.onnx/*.engine), recordings, caches, venvs
├── config/
│   └── robot_config.yaml                   # Centralized ports, baud rates, camera, thresholds & paths
├── firmware/
│   └── pothole_robot_controller/
│       └── pothole_robot_controller.ino    # Fixed L/R steering, align-crawl + settle + fill timing, serial flush
├── jetson/
│   ├── requirements.txt
│   ├── config_loader.py                    # Loads robot_config.yaml with safe built-in defaults
│   ├── robot_main.py                       # Clean Manual <-> Autonomous switching with proper Q exit handling
│   ├── manual_control.py                   # Fixed P label, config-driven serial, clean exit codes
│   └── autonomous_align_fill.py            # TensorRT + OpenCV NMS + safe 'S' on exit + --headless + GPS/AVI
├── volume_estimation/
│   ├── requirements.txt
│   └── realsense_volume.py                 # CLI --model & --save-csv support + small-ROI GrabCut guard
├── scripts/
│   ├── export_onnx.py                      # YOLOv8 best.pt -> best.onnx export script
│   ├── build_trt_engine.sh                 # Builds FP16 best.engine on Jetson Nano via trtexec
│   └── setup_jetson_uart.sh                # Disables nvgetty for /dev/ttyTHS1 & adds user to dialout
├── models/
│   └── README.md                           # Placement & TensorRT build instructions
├── hardware/
│   ├── schematics/
│   │   ├── pothole_robot_diagram.pdf       # Original Fritzing schematic
│   │   ├── pothole_robot_bom.png           # Original BOM / components list
│   │   └── jetson_nano_pinout.png          # Original Jetson Nano J41 pinout
│   └── docs/
│       └── working_flowchart.png           # Original working flowchart
└── recordings/
    └── .gitkeep
```

### Folder Description

| Folder | Purpose |
|---|---|
| `config/` | Central configuration for serial ports, detection thresholds and control parameters |
| `firmware/` | Arduino firmware for motor and servo control |
| `jetson/` | Main Python application running on the Jetson Nano |
| `volume_estimation/` | RealSense-based pothole volume estimation |
| `scripts/` | Model conversion and Jetson UART setup scripts |
| `models/` | YOLOv8 weights, ONNX model and TensorRT engine |
| `hardware/` | Wiring diagrams, component information and workflow diagrams |
| `recordings/` | Generated video footage and GPS logs |

---

## 6. Software Requirements

### Hardware Development

- NVIDIA Jetson Nano Developer Kit.
- Compatible NVIDIA JetPack installation.
- CUDA and TensorRT support.
- Arduino Nano.
- USB camera.
- GPS module.

### Development Computer

A separate computer is useful for:

- Training or obtaining YOLOv8 weights.
- Exporting the trained model to ONNX.
- Editing and uploading Arduino firmware.
- Developing and testing the RealSense volume estimation module.

### Software

| Software | Purpose |
|---|---|
| Ubuntu | Development and Jetson operating environment |
| NVIDIA JetPack | Jetson platform and GPU support |
| CUDA | GPU computing |
| TensorRT | Optimized model inference |
| Python 3 | Jetson application |
| Arduino IDE | Arduino firmware development |
| OpenCV | Image processing and video handling |
| Ultralytics YOLOv8 | Object detection and model export |
| Intel RealSense SDK | RGB-D camera processing |

Use versions compatible with the JetPack release installed on your Jetson Nano. Do not assume that packages installed on a normal desktop Ubuntu system will work directly on the Jetson.

---

## 7. Getting Started: Clone the Repository

Open a terminal on your development computer or Jetson Nano.

Install Git if it is not already available:

```bash
sudo apt update
sudo apt install git -y
```

Clone the repository:

```bash
git clone https://github.com/Abhishek1010006/Autonomous_Pothole_Filling_Robot.git
```

Enter the project directory:

```bash
cd Autonomous_Pothole_Filling_Robot
```

You now have the project source code and documentation.

Before proceeding, understand the purpose of each folder using the repository structure described above.

---

## 8. Arduino Firmware Setup

The Arduino Nano handles the low-level motor and filling mechanism control.

### Step 1: Install Arduino IDE

Install the Arduino IDE on your development computer.

### Step 2: Open the Firmware

Open:

```text
firmware/pothole_robot_controller/pothole_robot_controller.ino
```

### Step 3: Select the Board

In Arduino IDE, select:

- Board: Arduino Nano
- Processor: ATmega328P

If uploading fails, try:

`ATmega328P (Old Bootloader)`

Select the correct COM port or serial device.

### Step 4: Upload the Firmware

Connect the Arduino Nano through USB and upload the sketch.

### Step 5: Test the Arduino

Before mounting the robot on the ground:

1. Keep the wheels elevated.
2. Open the Arduino Serial Monitor.
3. Set the baud rate to 9600.
4. Send the supported test commands.
5. Verify motor direction and servo operation.

The Arduino receives the following commands:

| Command | Action |
|---|---|
| F | Move forward |
| B | Move backward |
| L | Turn left |
| R | Turn right |
| S | Stop |
| P | Execute filling sequence |
| T | Execute demonstration sequence |

Do not proceed to autonomous operation until the motor and servo functions have been tested.

---

## 9. NVIDIA Jetson Nano Setup

The Jetson Nano handles pothole detection, visual alignment, GPS parsing and high-level robot control.

### Step 1: Prepare the Jetson

Flash a JetPack-compatible operating system image onto the Jetson Nano using the appropriate NVIDIA-supported installation process.

Complete the initial system setup and connect the Jetson to the network.

Verify the installed platform:

```bash
cat /etc/nv_tegra_release
```

Check GPU and TensorRT availability:

```bash
nvcc --version
```

```bash
dpkg -l | grep nvinfer
```

The exact availability of these utilities depends on the installed JetPack release.

### Step 2: Install Basic Dependencies

```bash
sudo apt update

sudo apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    git \
    python3-opencv
```

### Step 3: Navigate to the Project

If you have not already cloned the repository:

```bash
git clone https://github.com/Abhishek1010006/Autonomous_Pothole_Filling_Robot.git
```

```bash
cd Autonomous_Pothole_Filling_Robot
```

### Step 4: Configure UART

The GPS module communicates through the Jetson UART interface.

Run:

```bash
bash scripts/setup_jetson_uart.sh
```

Restart the Jetson if required by the script:

```bash
sudo reboot
```

After reboot, verify that the expected UART device is available:

```bash
ls -l /dev/ttyTHS1
```

The user running the application must also have the necessary serial-device permissions.

### Step 5: Create a Python Environment

From the repository root:

```bash
python3 -m venv --system-site-packages venv
```

Activate it:

```bash
source venv/bin/activate
```

Install the Jetson application dependencies:

```bash
pip install -r jetson/requirements.txt
```

**Important:** Some AI and GPU-related Python packages require JetPack-specific versions. If installation fails, use versions compatible with your JetPack, CUDA and TensorRT installation rather than installing arbitrary desktop packages.

---

## 10. YOLOv8 Model Setup

The robot uses a trained YOLOv8 model for pothole detection.

The trained model weights must be available before the inference pipeline can run.

### Step 1: Obtain Trained Weights

Place your trained YOLOv8 weights inside the `models/` directory.

For example:

```text
models/
└── best.pt
```

The `best.pt` file represents the trained model weights.

The repository does not generate trained weights automatically. You must supply the appropriate trained model.

### Step 2: Install Export Dependencies

Perform the ONNX export on a compatible development computer:

```bash
pip install ultralytics onnx onnxsim
```

### Step 3: Export to ONNX

Run the following command from the repository root:

```bash
python3 scripts/export_onnx.py \
    --weights models/best.pt \
    --imgsz 640 \
    --opset 12
```

This converts the trained PyTorch model into ONNX format.

Expected output:

```text
models/best.onnx
```

### Step 4: Transfer the ONNX Model to Jetson

If model export was performed on another computer, transfer:

```text
models/best.onnx
```

to the `models/` directory on your Jetson Nano.

### Step 5: Build TensorRT Engine

TensorRT optimizes the ONNX model for NVIDIA GPU inference.

On the Jetson Nano, run:

```bash
bash scripts/build_trt_engine.sh
```

The expected output is a TensorRT engine file:

```text
models/best.engine
```

The engine must be built for the target Jetson platform and its installed TensorRT environment.

### Model Directory

After completing the conversion process, the directory should contain:

```text
models/
├── README.md
├── best.pt
├── best.onnx
└── best.engine
```

---

## 11. Configuration

The project uses a centralized YAML configuration file.

Location:

```text
config/robot_config.yaml
```

This file contains serial communication settings, detection thresholds, control parameters and other application settings.

Before running the robot, verify that the configuration matches your hardware.

### Important Parameters

| Parameter | Default | Description |
|---|---:|---|
| `serial.arduino_port` | `/dev/ttyUSB0` | Arduino serial device |
| `serial.gps_port` | `/dev/ttyTHS1` | GPS UART device |
| `control.center_band_px` | 70 | Horizontal alignment tolerance |
| `control.stop_y_px` | 360 | Vertical filling trigger position |
| `control.fill_cooldown_sec` | 8.0 | Waiting period after filling |
| `model.conf_thresh` | 0.40 | Minimum detection confidence |
| `model.nms_iou_thresh` | 0.45 | Non-Maximum Suppression threshold |

### Understanding the Alignment Parameters

**Horizontal Alignment**

The robot compares the detected pothole's horizontal centre with the centre of the camera frame.

If the pothole is outside the configured alignment tolerance, the robot adjusts its direction.

**Vertical Trigger**

The `stop_y_px` parameter defines the vertical position at which the robot triggers the filling sequence after horizontal alignment.

**Detection Confidence**

The confidence threshold determines the minimum detection confidence required for a pothole to be considered valid.

Adjust these values through testing rather than changing them randomly.

---

## 12. Running the Robot

Before starting:

- Confirm that the Arduino firmware is uploaded.
- Connect the Arduino to the Jetson through USB.
- Connect the camera.
- Connect the GPS module.
- Confirm that the model engine exists.
- Verify the battery and power connections.
- Ensure the robot is on a safe testing surface.

### Step 1: Activate the Python Environment

```bash
cd Autonomous_Pothole_Filling_Robot
source venv/bin/activate
```

### Step 2: Start the Main Application

The main supervisor supports both manual and autonomous operation.

For a Jetson connected to a monitor:

```bash
xhost +local:root
sudo -E python3 jetson/robot_main.py
```

For headless operation:

```bash
sudo -E python3 jetson/robot_main.py --headless
```

The application starts the operating interface and allows switching between the available modes.

### Step 3: Manual Mode

Manual mode allows the operator to control the robot using keyboard commands.

| Key | Action |
|---|---|
| F | Forward |
| B | Backward |
| L | Left |
| R | Right |
| Release | Stop motors |
| P | Trigger filling |
| T | Run demonstration sequence |
| A | Switch to autonomous mode |
| Q | Stop and exit |

### Step 4: Autonomous Mode

Press `A` to enter autonomous operation.

The robot will:

1. Capture camera frames.
2. Run YOLOv8 pothole detection.
3. Identify the pothole position.
4. Adjust its movement to align with the target.
5. Approach the pothole.
6. Trigger the Arduino filling sequence.
7. Log GPS data and record video.
8. Resume detection after the configured cooldown.

### Running Individual Modules

You can also execute individual modules for testing.

**Manual control:**

```bash
sudo -E python3 jetson/manual_control.py
```

**Autonomous detection and filling:**

```bash
sudo -E python3 jetson/autonomous_align_fill.py
```

Use the main supervisor for normal dual-mode operation.

---

## 13. Serial Communication Protocol

The Jetson and Arduino communicate through USB serial.

| Parameter | Value |
|---|---|
| Interface | USB Serial |
| Port | `/dev/ttyUSB0` |
| Baud Rate | 9600 |
| Format | 8N1 |
| Command Format | Single ASCII character |

### Command Behaviour

| Command | Arduino Behaviour |
|---|---|
| F | Drives the robot forward |
| B | Drives the robot backward |
| L | Performs a left turn |
| R | Performs a right turn |
| S | Stops all motors |
| P | Stops, performs hopper alignment and activates the filling servo |
| T | Runs the demonstration sequence |

The filling command includes a stop, settling period, alignment crawl and servo operation.

The current filling sequence is time-based. It does not automatically calculate the required filling material volume.

---

## 14. RealSense Pothole Volume Estimation

This is an additional module that runs independently on a compatible host computer or laptop equipped with an Intel RealSense camera.

It uses RGB and depth information to estimate:

- Pothole surface area.
- Pothole depth profile.
- Approximate filling volume.

### Step 1: Connect the RealSense Camera

Connect a compatible Intel RealSense camera to a USB 3.0 port.

Install the appropriate RealSense SDK and Python bindings for your operating system.

### Step 2: Install Python Dependencies

From the repository root:

```bash
pip install -r volume_estimation/requirements.txt
```

### Step 3: Run Volume Estimation

```bash
python3 volume_estimation/realsense_volume.py \
    --model models/best.pt \
    --save-csv recordings/volume_log.csv
```

### How It Works

1. Captures RGB and depth frames.
2. Aligns the depth frames with the RGB image.
3. Detects potholes using YOLOv8.
4. Uses GrabCut segmentation to identify the pothole region.
5. Estimates the surrounding road-surface depth.
6. Calculates surface area and depression volume using depth-camera intrinsics.

The estimated volume is calculated by integrating the depth difference between the surrounding road surface and the pothole region.

This module is currently separate from the main filling control pipeline.

---

## 15. Data Logging and Outputs

The robot automatically saves data during autonomous operation.

All generated files are stored in:

```text
recordings/
```

### Annotated Video

Example:

```text
pothole_YYYYMMDD_HHMMSS.avi
```

The video contains the camera footage with detection annotations.

### GPS Log

Example:

```text
pothole_log_YYYYMMDD_HHMMSS.csv
```

The CSV contains:

| Column | Description |
|---|---|
| timestamp | Recording timestamp |
| latitude | GPS latitude |
| lat_dir | Latitude direction |
| longitude | GPS longitude |
| lon_dir | Longitude direction |
| altitude_m | Altitude |
| satellites | Number of satellites |
| hdop | Horizontal dilution of precision |

These files can be used for reviewing robot operation and locating recorded potholes.

---

## 16. Troubleshooting

### Motors Are Not Moving

- Check battery voltage.
- Verify motor-driver power connections.
- Check that `R_EN` and `L_EN` are connected correctly.
- Confirm common ground between Arduino and motor drivers.
- Verify that the Arduino is receiving serial commands.
- Test motors with the wheels elevated.

### Robot Moves in the Wrong Direction

Check the polarity of the motor connections.

Swap the motor output wires where required and test the direction again.

### Arduino Is Not Detected by Jetson

Check the USB cable and connection.

Run:

```bash
ls /dev/ttyUSB*
```

Verify the configured serial port and user permissions.

### GPS Is Not Working

- Verify GPS power supply.
- Check TX and RX connections.
- Confirm that UART is enabled.
- Check the configured GPS baud rate.
- Verify that the application is using `/dev/ttyTHS1`.
- Test the module outdoors with a clear sky view.

### Camera Is Not Detected

Check the USB connection and available video devices:

```bash
ls /dev/video*
```

Verify that the configured camera index is correct.

### TensorRT Engine Is Not Loading

- Verify that the ONNX model exists.
- Check the installed TensorRT version.
- Ensure the engine was built on the target Jetson.
- Check that the engine file path matches the configuration.
- Verify available GPU memory.

### OpenCV Display Error

If running with elevated permissions on a desktop session, try:

```bash
xhost +local:root
```

Then launch the application with:

```bash
sudo -E python3 jetson/robot_main.py
```

For headless operation, use the `--headless` option.

### Arduino Resets When Servo Moves

Check the servo power supply and wiring.

Use a suitable external 5V supply and verify that the supply can handle the servo's current requirements.

---

## 17. Safety Precautions

**Electrical Safety**

- Check all wiring before connecting the battery.
- Verify the buck converter output using a multimeter.
- Ensure correct battery polarity.
- Use an appropriately rated fuse.
- Do not overload motor drivers or power supplies.

**Mechanical Safety**

- Keep wheels elevated during initial motor testing.
- Secure the filling mechanism and all moving components.
- Keep hands away from rotating wheels and the hopper mechanism.

**Software and Operational Safety**

- Test manual control before autonomous operation.
- Verify the emergency stop command and motor stopping behaviour.
- Conduct initial autonomous tests in a controlled environment.
- Do not operate the robot near traffic or pedestrians during development.

---

## 18. Future Improvements

Potential improvements to the current system include:

- Integration of RealSense volume estimation with the filling mechanism.
- Volume-proportional material dispensing.
- Improved road-surface and pothole segmentation.
- More accurate depth estimation using 3D plane fitting.
- Non-blocking Arduino firmware with serial watchdog functionality.
- ROS 2 integration for autonomous navigation.
- GPS-based waypoint navigation.
- Improved obstacle detection and avoidance.

---

## 19. Project Workflow Summary

For anyone recreating the project, the recommended development order is:

| Stage | Task |
|---|---|
| 1 | Arrange all hardware components |
| 2 | Assemble the robot chassis and filling mechanism |
| 3 | Complete power distribution and wiring |
| 4 | Upload and test Arduino firmware |
| 5 | Prepare the Jetson Nano and install JetPack |
| 6 | Configure GPS UART and serial communication |
| 7 | Install Jetson Python dependencies |
| 8 | Obtain trained YOLOv8 weights |
| 9 | Export the model to ONNX |
| 10 | Build the TensorRT engine on Jetson |
| 11 | Configure `robot_config.yaml` |
| 12 | Test camera, GPS and Arduino communication |
| 13 | Test manual movement and filling |
| 14 | Run autonomous pothole detection and alignment |
| 15 | Verify GPS logs and recorded videos |
| 16 | Set up the optional RealSense volume estimation module |

---

## 20. Contributing

Contributions, improvements and suggestions are welcome.

If you want to contribute:

1. Fork this repository.
2. Create a new branch for your changes.
3. Make and test your modifications.
4. Submit a pull request with a clear description.

Please document hardware changes, updated wiring and software dependencies whenever applicable.

---

## License

Refer to the `LICENSE` file in this repository for licensing information.
