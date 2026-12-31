# Jetson Application

This directory contains the Python application running on the NVIDIA Jetson Nano. It handles pothole detection, visual alignment, autonomous navigation decisions, GPS logging and communication with the Arduino Nano.

## 1. Project Structure

| File | Purpose |
|---|---|
| `robot_main.py` | Main entry point; selects manual or autonomous mode |
| `manual_control.py` | Keyboard-based robot control |
| `autonomous_align_fill.py` | Pothole detection, alignment and filling operations |
| `config_loader.py` | Loads robot configuration |
| `requirements.txt` | Python dependencies |

## 2. Fresh Jetson Setup

Start with a fresh NVIDIA Jetson Nano installation.

**Step 1: Update the system**

```bash
sudo apt update && sudo apt upgrade -y
```

**Step 2: Install required packages**

```bash
sudo apt install python3-pip python3-venv git python3-opencv -y
```

**Step 3: Clone the repository**

```bash
git clone https://github.com/Abhishek1010006/Autonomous_Pothole_Filling_Robot.git
cd Autonomous_Pothole_Filling_Robot/jetson
```

**Step 4: Create a virtual environment**

```bash
python3 -m venv --system-site-packages venv
source venv/bin/activate
```

**Step 5: Install dependencies**

```bash
pip install -r requirements.txt
```

## 3. Configuration

Before running the application:

- Check `config/robot_config.yaml`.
- Verify Arduino serial port and baud rate.
- Configure camera settings.
- Verify GPS UART configuration.
- Check detection and alignment parameters.

## 4. Running the Application

Start the main application:

```bash
python3 robot_main.py
```

The main program provides access to manual and autonomous operation.

## 5. Hardware Interfaces

| Hardware | Interface | Purpose |
|---|---|---|
| Arduino Nano | USB Serial | Motor and filling control |
| USB Camera | USB | Pothole detection |
| GPS Module | UART | Position tracking |

## 6. Important Notes

- Connect the Arduino before starting the application.
- Verify camera and GPS device availability.
- Ensure the correct serial port is configured.
- Test manual movement before enabling autonomous operation.
- Keep the robot's wheels elevated during initial motor testing.

**Note:** Jetson Nano dependencies, particularly OpenCV and AI inference libraries, may require platform-specific installation. Verify compatibility with the installed JetPack version before installing packages.
