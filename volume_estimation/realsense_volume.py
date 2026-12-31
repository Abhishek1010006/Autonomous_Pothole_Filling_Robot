"""Intel RealSense RGB-D Pothole Detection, GrabCut Segmentation & 3D Volume Estimation."""

import argparse
import csv
import datetime
from pathlib import Path
import sys

import cv2
import numpy as np
import pyrealsense2 as rs
from ultralytics import YOLO

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "jetson"))
from config_loader import load_config, resolve_repo_path  # noqa: E402


KERNEL = np.ones((5, 5), np.uint8)


def segment_pothole(roi):
    """Isolate the pothole surface inside the YOLO ROI using GrabCut + morphology."""
    h, w = roi.shape[:2]
    if h < 12 or w < 12:
        return None, None

    mask = np.zeros((h, w), np.uint8)
    bg_model = np.zeros((1, 65), np.float64)
    fg_model = np.zeros((1, 65), np.float64)
    rect = (5, 5, w - 10, h - 10)

    cv2.grabCut(roi, mask, rect, bg_model, fg_model, 5, cv2.GC_INIT_WITH_RECT)

    binary_mask = np.where((mask == 2) | (mask == 0), 0, 1).astype("uint8")
    binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_OPEN, KERNEL)
    binary_mask = cv2.morphologyEx(binary_mask, cv2.MORPH_CLOSE, KERNEL)
    segmented = roi * binary_mask[:, :, np.newaxis]
    return binary_mask, segmented


def estimate_reference_depth(depth_frame, x1, y1, x2, y2, frame_w, frame_h, margin=15, step=2):
    """Estimate surrounding undamaged road-surface depth using a collar outside the ROI."""
    ring_depths = []

    ex1 = max(0, x1 - margin)
    ey1 = max(0, y1 - margin)
    ex2 = min(frame_w - 1, x2 + margin)
    ey2 = min(frame_h - 1, y2 + margin)

    for gx in range(ex1, ex2, step):
        for gy in range(ey1, ey2, step):
            if x1 <= gx <= x2 and y1 <= gy <= y2:
                continue
            d = depth_frame.get_distance(int(gx), int(gy))
            if d > 0:
                ring_depths.append(d)

    if not ring_depths:
        return None
    return float(np.median(ring_depths))


def main():
    parser = argparse.ArgumentParser(description="RealSense RGB-D Pothole Volume Estimator")
    parser.add_argument("--model", default=None, help="Path to YOLOv8 .pt weights (overrides config)")
    parser.add_argument("--config", default=None, help="Optional path to robot_config.yaml")
    parser.add_argument("--save-csv", default=None, help="Optional CSV path to log volume measurements")
    args = parser.parse_args()

    cfg = load_config(args.config)
    model_path = Path(args.model) if args.model else resolve_repo_path(cfg["model"]["yolo_weights"])
    if not model_path.exists():
        raise FileNotFoundError(
            f"YOLOv8 weights not found at {model_path}. "
            "Place best.pt in models/ or pass --model /path/to/best.pt."
        )

    frame_w = int(cfg["camera"]["width"])
    frame_h = int(cfg["camera"]["height"])
    fps = int(cfg["camera"]["fps"])
    conf_thresh = float(cfg["volume_estimation"]["conf_thresh"])
    min_contour_area = float(cfg["volume_estimation"]["min_contour_area_px"])
    collar_margin = int(cfg["volume_estimation"]["collar_margin_px"])
    collar_step = int(cfg["volume_estimation"]["collar_step_px"])

    model = YOLO(str(model_path))

    pipeline = rs.pipeline()
    rs_config = rs.config()
    rs_config.enable_stream(rs.stream.depth, frame_w, frame_h, rs.format.z16, fps)
    rs_config.enable_stream(rs.stream.color, frame_w, frame_h, rs.format.bgr8, fps)

    profile = pipeline.start(rs_config)
    align = rs.align(rs.stream.color)

    depth_profile = rs.video_stream_profile(profile.get_stream(rs.stream.depth))
    intrinsics = depth_profile.get_intrinsics()
    fx, fy = intrinsics.fx, intrinsics.fy

    print("--------------------------------")
    print("RealSense Camera Started")
    print(f"fx: {fx:.2f} | fy: {fy:.2f}")
    print("--------------------------------")

    csv_file = None
    csv_writer = None
    if args.save_csv:
        csv_file = open(args.save_csv, "w", newline="", encoding="utf-8")
        csv_writer = csv.writer(csv_file)
        csv_writer.writerow([
            "timestamp", "confidence", "area_cm2", "volume_cm3",
            "avg_depth_cm", "max_depth_cm", "ref_road_depth_m", "median_depth_m",
        ])

    try:
        while True:
            frames = pipeline.wait_for_frames()
            aligned = align.process(frames)

            depth_frame = aligned.get_depth_frame()
            color_frame = aligned.get_color_frame()
            if not depth_frame or not color_frame:
                continue

            color_image = np.asanyarray(color_frame.get_data())
            display = color_image.copy()

            results = model(color_image, verbose=False)
            for result in results:
                boxes = result.boxes
                if boxes is None:
                    continue

                for box in boxes:
                    conf = float(box.conf[0])
                    if conf < conf_thresh:
                        continue

                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    x1 = max(0, x1)
                    y1 = max(0, y1)
                    x2 = min(frame_w - 1, x2)
                    y2 = min(frame_h - 1, y2)

                    roi = color_image[y1:y2, x1:x2]
                    if roi.size == 0:
                        continue

                    mask, segmented = segment_pothole(roi)
                    if mask is None:
                        continue

                    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    if not contours:
                        continue

                    largest = max(contours, key=cv2.contourArea)
                    if cv2.contourArea(largest) < min_contour_area:
                        continue

                    reference_depth = estimate_reference_depth(
                        depth_frame, x1, y1, x2, y2, frame_w, frame_h,
                        margin=collar_margin, step=collar_step,
                    )

                    contour_mask = np.zeros(mask.shape, dtype=np.uint8)
                    cv2.drawContours(contour_mask, [largest], -1, 255, thickness=-1)
                    ys, xs = np.where(contour_mask == 255)

                    area_m2 = 0.0
                    volume_m3 = 0.0
                    depth_list = []
                    depth_diff_list = []

                    for py, px in zip(ys, xs):
                        depth = depth_frame.get_distance(int(x1 + px), int(y1 + py))
                        if depth <= 0:
                            continue
                        depth_list.append(depth)

                        # Real-world area represented by one pixel at depth Z: dA = Z^2 / (fx * fy)
                        pixel_area = (depth * depth) / (fx * fy)
                        area_m2 += pixel_area

                        if reference_depth is not None:
                            depth_diff = depth - reference_depth
                            if depth_diff > 0:
                                volume_m3 += depth_diff * pixel_area
                                depth_diff_list.append(depth_diff)

                    if not depth_list:
                        continue

                    depth_arr = np.array(depth_list)
                    median_depth = float(np.median(depth_arr))
                    min_depth = float(np.min(depth_arr))
                    max_depth = float(np.max(depth_arr))

                    area_cm2 = area_m2 * 10_000.0
                    volume_cm3 = volume_m3 * 1_000_000.0
                    avg_pothole_depth_cm = float(np.mean(depth_diff_list)) * 100.0 if depth_diff_list else 0.0
                    max_pothole_depth_cm = float(np.max(depth_diff_list)) * 100.0 if depth_diff_list else 0.0

                    print(
                        f"Area: {area_cm2:.1f} cm2 | Volume: {volume_cm3:.1f} cm3 | "
                        f"Depth(avg/max): {avg_pothole_depth_cm:.2f}/{max_pothole_depth_cm:.2f} cm"
                    )

                    if csv_writer is not None:
                        csv_writer.writerow([
                            datetime.datetime.now().isoformat(),
                            f"{conf:.3f}",
                            f"{area_cm2:.2f}",
                            f"{volume_cm3:.2f}",
                            f"{avg_pothole_depth_cm:.2f}",
                            f"{max_pothole_depth_cm:.2f}",
                            f"{reference_depth:.4f}" if reference_depth is not None else "N/A",
                            f"{median_depth:.4f}",
                        ])
                        csv_file.flush()

                    # Draw overlays
                    cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    shifted = largest.copy()
                    shifted[:, 0, 0] += x1
                    shifted[:, 0, 1] += y1
                    cv2.drawContours(display, [shifted], -1, (0, 0, 255), 2)

                    cv2.putText(display, f"Pothole: {conf:.2f}", (x1, max(20, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    cv2.putText(display, f"Area: {area_cm2:.2f} cm2", (x1, y2 + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2)
                    cv2.putText(display, f"Median: {median_depth:.2f} m", (x1, y2 + 45), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
                    cv2.putText(display, f"Min/Max: {min_depth:.2f}/{max_depth:.2f} m", (x1, y2 + 65), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 100, 100), 2)
                    cv2.putText(display, f"Volume: {volume_cm3:.2f} cm3", (x1, y2 + 85), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 200, 255), 2)
                    cv2.putText(display, f"Depth(avg/max): {avg_pothole_depth_cm:.2f}/{max_pothole_depth_cm:.2f} cm", (x1, y2 + 105), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 0), 2)

                    cv2.imshow("Segmented Pothole", segmented)
                    cv2.imshow("Binary Mask", mask * 255)

            cv2.imshow("YOLOv8 + RealSense Volume Estimation", display)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        pipeline.stop()
        if csv_file is not None:
            csv_file.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
