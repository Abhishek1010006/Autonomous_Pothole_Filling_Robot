"""Top-level supervisor toggling between Manual Teleop and Autonomous Mode."""

import argparse
import subprocess
import sys
import time
from pathlib import Path

JETSON_DIR = Path(__file__).resolve().parent
MANUAL_SCRIPT = JETSON_DIR / "manual_control.py"
AUTO_SCRIPT = JETSON_DIR / "autonomous_align_fill.py"

EXIT_QUIT = 2


def main():
    parser = argparse.ArgumentParser(description="Pothole Robot Main Controller")
    parser.add_argument(
        "--start-mode",
        choices=["MANUAL", "AUTO"],
        default="MANUAL",
        help="Initial operating mode (default: MANUAL)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run autonomous mode without OpenCV GUI windows (for SSH sessions)",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Optional path to custom robot_config.yaml",
    )
    args = parser.parse_args()

    print("Robot Main Controller Started")
    mode = args.start_mode

    try:
        while True:
            if mode == "MANUAL":
                print("\n========================")
                print("MANUAL MODE")
                print("Press A for Autonomous | Press Q to Quit")
                print("========================")

                cmd = [sys.executable, str(MANUAL_SCRIPT)]
                if args.config:
                    cmd.extend(["--config", args.config])

                result = subprocess.run(cmd)
                if result.returncode == EXIT_QUIT:
                    print("Quit signal received. Exiting Robot Main Controller.")
                    break
                mode = "AUTO"

            elif mode == "AUTO":
                print("\n========================")
                print("AUTONOMOUS MODE")
                print("Press M for Manual | Press Q in window to Quit")
                print("========================")

                cmd = [sys.executable, str(AUTO_SCRIPT)]
                if args.headless:
                    cmd.append("--headless")
                if args.config:
                    cmd.extend(["--config", args.config])

                result = subprocess.run(cmd)
                if result.returncode == EXIT_QUIT:
                    print("Quit signal received. Exiting Robot Main Controller.")
                    break
                mode = "MANUAL"

            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nRobot Main Controller interrupted. Shutting down.")


if __name__ == "__main__":
    main()
