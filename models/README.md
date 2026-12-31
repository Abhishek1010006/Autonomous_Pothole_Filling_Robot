# Model Weights & TensorRT Engine

Large model binaries (`*.pt`, `*.onnx`, `*.engine`) are intentionally excluded via `.gitignore`.
TensorRT `.engine` files are hardware- and JetPack-specific and must always be compiled directly on your Jetson Nano.

## Setup Steps

1. Place your trained YOLOv8 pothole detection weights here as `models/best.pt`.
2. Export to ONNX on your training machine:
   ```bash
   python3 scripts/export_onnx.py --weights models/best.pt --imgsz 640 --opset 12
   ```
3. Copy `models/best.onnx` to the Jetson Nano and build the FP16 TensorRT engine:
   ```bash
   bash scripts/build_trt_engine.sh
   ```
   This produces `models/best.engine`, which `jetson/autonomous_align_fill.py` loads automatically.
