# Volume Estimation

This folder contains the Intel RealSense-based pothole measurement module.

- `realsense_volume.py` — uses RGB-D camera data and pothole segmentation to estimate surface area, depth profile, and fill volume.
- `requirements.txt` — Python dependencies for this module.

This is a separate analysis pipeline from the Jetson robot-control application and is intended to run on a computer connected to a compatible Intel RealSense camera. See the root README for installation and usage instructions.
