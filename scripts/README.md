# Utility Scripts

This folder contains scripts for model conversion and Jetson hardware configuration.

## File Structure

| File | Purpose |
|---|---|
| `export_onnx.py` | Converts trained YOLOv8 weights into ONNX format. |
| `build_trt_engine.sh` | Generates a TensorRT engine from the ONNX model on Jetson. |
| `setup_jetson_uart.sh` | Configures the Jetson UART interface for GPS communication. |

## Setup & Usage

Run these commands from the **repository root**.

### 1. Export YOLOv8 Model to ONNX

Ensure the required Python dependencies and trained YOLOv8 weights are available.

```bash
python3 scripts/export_onnx.py
```

### 2. Build TensorRT Engine

Run this on the Jetson Nano with a compatible JetPack and TensorRT installation.

```bash
chmod +x scripts/build_trt_engine.sh
./scripts/build_trt_engine.sh
```

### 3. Configure GPS UART

Run the UART setup script on the Jetson:

```bash
chmod +x scripts/setup_jetson_uart.sh
sudo ./scripts/setup_jetson_uart.sh
```

## Notes

- Check each script for required arguments and input/output paths before running.
- ONNX export can be performed on a compatible development system.
- TensorRT engine generation should be performed on the target Jetson device.
- UART configuration may require a reboot.
- Ensure the GPS is connected to the correct UART pins before testing.
