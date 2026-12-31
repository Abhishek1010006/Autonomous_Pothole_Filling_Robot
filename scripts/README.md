# Utility Scripts

This folder contains setup and model-conversion scripts used during deployment.

- `export_onnx.py` — exports trained YOLOv8 weights to ONNX format.
- `build_trt_engine.sh` — builds a TensorRT engine from the exported model on the Jetson.
- `setup_jetson_uart.sh` — configures the Jetson UART used by the GPS connection.

Run scripts from the repository root unless their instructions specify otherwise. Check the root README for required arguments, dependencies, and platform-specific setup steps.
