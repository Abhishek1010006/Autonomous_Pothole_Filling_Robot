"""Manual keyboard teleoperation over USB serial to Arduino Nano."""

import argparse
import os
import sys
import time
import serial
import keyboard

from config_loader import load_config

EXIT_SWITCH_MODE = 0
EXIT_QUIT = 2


def connect_arduino(port, baud):
    while True:
        try:
            arduino = serial.Serial(port, baud, timeout=1)
            print(f"Arduino connected on {port} @ {baud} baud")
            time.sleep(2.0)  # Wait for Arduino Nano auto-reset on serial open
            return arduino
        except serial.SerialException as exc:
            print(f"Waiting for Arduino on {port} ({exc})...")
            time.sleep(2.0)


def main():
    parser = argparse.ArgumentParser(description="Manual Keyboard Robot Control")
    parser.add_argument("--config", default=None, help="Optional path to robot_config.yaml")
    args = parser.parse_args()

    if hasattr(os, "geteuid") and os.geteuid() != 0:
        print("Error: 'keyboard' library on Linux requires root privileges. Run with sudo -E.")
        sys.exit(EXIT_QUIT)

    cfg = load_config(args.config)
    serial_port = cfg["serial"]["arduino_port"]
    baud_rate = int(cfg["serial"]["arduino_baud"])

    arduino = connect_arduino(serial_port, baud_rate)

    print("\n==============================")
    print("Wireless Keyboard Robot Control")
    print("==============================")
    print("Hold F  -> Forward")
    print("Hold B  -> Backward")
    print("Hold L  -> Slight Left")
    print("Hold R  -> Slight Right")
    print("Release -> Stop")
    print("Press P -> Pothole Filling Action")
    print("Press T -> Demo Sequence")
    print("Press A -> Switch to Autonomous Mode")
    print("Press Q -> Stop & Quit")
    print("==============================")

    last_cmd = None
    exit_code = EXIT_SWITCH_MODE

    try:
        while True:
            if keyboard.is_pressed("q"):
                arduino.write(b"S")
                print("Stopping and Exiting...")
                exit_code = EXIT_QUIT
                break

            elif keyboard.is_pressed("a"):
                arduino.write(b"S")
                print("Switching to Autonomous Mode...")
                exit_code = EXIT_SWITCH_MODE
                break

            elif keyboard.is_pressed("t"):
                arduino.write(b"T")
                print("Demo Sequence")
                last_cmd = "T"
                time.sleep(1.0)

            elif keyboard.is_pressed("f"):
                if last_cmd != "F":
                    arduino.write(b"F")
                    print("Forward")
                    last_cmd = "F"

            elif keyboard.is_pressed("b"):
                if last_cmd != "B":
                    arduino.write(b"B")
                    print("Backward")
                    last_cmd = "B"

            elif keyboard.is_pressed("l"):
                if last_cmd != "L":
                    arduino.write(b"L")
                    print("Left")
                    last_cmd = "L"

            elif keyboard.is_pressed("r"):
                if last_cmd != "R":
                    arduino.write(b"R")
                    print("Right")
                    last_cmd = "R"

            elif keyboard.is_pressed("p"):
                if last_cmd != "P":
                    arduino.write(b"P")
                    print("Pothole Filling Action")
                    last_cmd = "P"

            else:
                if last_cmd != "S":
                    arduino.write(b"S")
                    print("Stop")
                    last_cmd = "S"

            time.sleep(0.05)

    except KeyboardInterrupt:
        print("\nProgram Interrupted")
        exit_code = EXIT_QUIT

    finally:
        try:
            arduino.write(b"S")
        except Exception:
            pass
        arduino.close()
        print("Robot Stopped")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
