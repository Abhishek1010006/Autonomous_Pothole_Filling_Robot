# Hardware – Autonomous Pothole Filling Robot

This directory contains the hardware components, wiring connections, power distribution and circuit references required to build the Autonomous Pothole Filling Robot.

## 1. Hardware Components

| No. | Component | Purpose |
|---|---|---|
| 1 | NVIDIA Jetson Nano | Main processing and computer vision |
| 2 | Arduino Nano | Low-level motor and actuator control |
| 3 | 3S LiPo Battery (11.1V, 5000mAh) | Main power supply |
| 4 | XL4016 Buck Converter | Regulated 5V power supply |
| 5 | BTS7960 Motor Driver × 2 | DC motor control |
| 6 | DC Geared Motors × 4 | Differential-drive mechanism |
| 7 | Servo Motor | Filling hopper control |
| 8 | USB Camera | Pothole detection and visual alignment |
| 9 | GPS Module | Position tracking and location logging |
| 10 | Intel RealSense Camera (Optional) | 3D depth and volume estimation |
| 11 | Main Power Switch | Main power control |
| 12 | Inline Fuse | Electrical protection |

## 2. Power Distribution

| Source | Connection | Destination |
|---|---|---|
| LiPo Battery (+) | Main switch and fuse | Main power distribution |
| Battery (+) | VM+ | Right BTS7960 |
| Battery (+) | VM+ | Left BTS7960 |
| Battery (+) | IN+ | XL4016 |
| Battery (-) | VM- | Both BTS7960 drivers |
| Battery (-) | IN- | XL4016 |
| XL4016 OUT+ | 5V | Arduino and servo supply |
| XL4016 OUT- | GND | Common ground |

Set and verify the XL4016 output voltage before connecting electronic components.

## 3. Arduino Nano – Motor Drivers

### Right BTS7960

| Arduino Pin | BTS7960 Pin | Function |
|---|---|---|
| D5 | R_PWM | Forward PWM |
| D6 | L_PWM | Reverse PWM |
| 5V | R_EN | Driver enable |
| 5V | L_EN | Driver enable |
| 5V | VCC | Logic supply |
| GND | GND | Ground |

### Left BTS7960

| Arduino Pin | BTS7960 Pin | Function |
|---|---|---|
| D11 | R_PWM | Forward PWM |
| D3 | L_PWM | Reverse PWM |
| 5V | R_EN | Driver enable |
| 5V | L_EN | Driver enable |
| 5V | VCC | Logic supply |
| GND | GND | Ground |

### Motor Connections

- Right BTS7960 → Two right-side DC motors connected in parallel.
- Left BTS7960 → Two left-side DC motors connected in parallel.

Motor polarity should be verified during initial testing.

## 4. Arduino Nano – Filling Servo

| Servo Wire | Connection |
|---|---|
| Signal | Arduino D9 |
| VCC | Regulated 5V |
| GND | Common GND |

Use an external regulated supply for the servo rather than powering it directly from the Arduino.

## 5. Jetson Nano – Arduino Nano

| Jetson Nano | Arduino Nano |
|---|---|
| USB Port | USB Port |

- Communication: USB Serial
- Baud Rate: 9600
- Serial Device: `/dev/ttyUSB0`

The Jetson handles high-level processing and sends movement and filling commands to the Arduino.

## 6. Jetson Nano – GPS Module

| GPS Pin | Jetson Nano J41 Pin |
|---|---|
| VCC | Pin 1 (3.3V) or Pin 2 (5V), according to module specifications |
| GND | Pin 6 |
| TX | Pin 10 (UART RX) |
| RX | Pin 8 (UART TX) |

- Communication: UART
- Device: `/dev/ttyTHS1`
- Protocol: NMEA

## 7. Jetson Nano – USB Camera

| Camera Connection | Jetson Nano |
|---|---|
| USB | USB Port |

Camera configuration:
- Resolution: 640 × 480
- Frame Rate: 30 FPS
- Interface: USB UVC

Used for pothole detection and visual alignment.

## 8. Intel RealSense Camera (Optional)

| Component | Connection |
|---|---|
| RealSense Camera | Host workstation USB 3.0 |
| RGB Stream | Volume estimation module |
| Depth Stream | Volume estimation module |

Supported models include D435, D435i and D455.

This camera is used by the separate 3D volume estimation pipeline.

## 9. Common Ground

The following components must share an appropriate common ground reference:

- Battery negative
- Both BTS7960 GND terminals
- Arduino Nano GND
- XL4016 output GND
- Servo GND

The Jetson Nano and Arduino share ground through their USB connection.

## 10. Hardware Reference Files

Refer to the following files for additional hardware information:

- `schematics/jetson_nano_pinout.png` – Jetson Nano pinout.
- `schematics/pothole_robot_bom.png` – Bill of Materials.
- `schematics/pothole_robot_diagram.pdf` – Circuit and wiring diagram.
- `docs/working_flowchart.png` – Overall system workflow.

## 11. Safety Precautions

1. Verify all power connections and polarity before switching on.
2. Check the buck converter output using a multimeter.
3. Ensure motor drivers are rated for the connected motors.
4. Avoid powering the servo directly from the Arduino.
5. Verify common ground connections.
6. Test motor direction with wheels elevated.
7. Use an appropriate fuse for battery protection.

**Note:** Pin assignments and connections must be cross-verified against the actual circuit diagram before physical assembly. Component voltage ratings and current requirements must also be checked.
