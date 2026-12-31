"""Export trained YOLOv8 .pt weights to ONNX for TensorRT compilation on Jetson Nano."""

import argparse
from pathlib import Path
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser(description="Export YOLOv8 weights to ONNX")
    parser.add_argument("--weights", default="models/best.pt", help="Path to YOLOv8 .pt weights")
    parser.add_argument("--imgsz", type=int, default=640, help="Square input resolution (default: 640)")
    parser.add_argument("--opset", type=int, default=12, help="ONNX opset version (default: 12 for Jetson Nano TRT)")
    args = parser.parse_args()

    weights_path = Path(args.weights)
    if not weights_path.exists():
        raise FileNotFoundError(f"Weights not found: {weights_path}")

    model = YOLO(str(weights_path))
    exported = model.export(format="onnx", imgsz=args.imgsz, opset=args.opset, simplify=True)
    print(f"Exported ONNX model to: {exported}")


if __name__ == "__main__":
    main()
