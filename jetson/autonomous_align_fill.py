"""Autonomous YOLOv8 TensorRT pothole detection, visual alignment, filling & GPS logging."""

import argparse
import csv
import ctypes
import ctypes.util
import datetime
import os
import sys
import time

import cv2
import keyboard
import numpy as np
import serial
import tensorrt as trt

from config_loader import load_config, resolve_repo_path

EXIT_SWITCH_MODE = 0
EXIT_QUIT = 2

CUDA_MEMCPY_HOST_TO_DEVICE = 1
CUDA_MEMCPY_DEVICE_TO_HOST = 2


# ============================================================
# CUDA RUNTIME BINDINGS (via ctypes, no PyCUDA required)
# ============================================================
def load_cudart():
    lib = ctypes.util.find_library("cudart")
    if lib is None:
        raise RuntimeError("Could not find libcudart on system")
    cudart = ctypes.CDLL(lib)
    cudart.cudaMalloc.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_size_t]
    cudart.cudaFree.argtypes = [ctypes.c_void_p]
    cudart.cudaMemcpy.argtypes = [
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.c_int,
    ]
    return cudart


def cuda_malloc(cudart, size):
    ptr = ctypes.c_void_p()
    cudart.cudaMalloc(ctypes.byref(ptr), size)
    return ptr


def cuda_free(cudart, ptr):
    if ptr is not None:
        cudart.cudaFree(ptr)


def cuda_h2d(cudart, dst, src):
    cudart.cudaMemcpy(
        dst,
        ctypes.c_void_p(src.ctypes.data),
        src.nbytes,
        CUDA_MEMCPY_HOST_TO_DEVICE,
    )


def cuda_d2h(cudart, dst, src):
    cudart.cudaMemcpy(
        ctypes.c_void_p(dst.ctypes.data),
        src,
        dst.nbytes,
        CUDA_MEMCPY_DEVICE_TO_HOST,
    )


# ============================================================
# PREPROCESS & YOLOv8 DECODE WITH NMS
# ============================================================
def preprocess(frame, input_size=640):
    img = cv2.resize(frame, (input_size, input_size))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    img = img.astype(np.float32) / 255.0
    img = np.transpose(img, (2, 0, 1))
    img = np.expand_dims(img, axis=0)
    return np.ascontiguousarray(img, dtype=np.float32)


def decode(output, frame_w, frame_h, input_size=640, conf_thres=0.40, iou_thres=0.45):
    preds = output[0]  # Expected shape: (5, 8400) for single-class YOLOv8
    boxes_xywh = preds[:4].T
    scores = preds[4]

    keep = scores >= conf_thres
    if not np.any(keep):
        return []

    filtered_boxes = boxes_xywh[keep]
    filtered_scores = scores[keep]

    nms_boxes = []
    nms_scores = []
    xyxy_candidates = []

    scale_x = frame_w / float(input_size)
    scale_y = frame_h / float(input_size)

    for (cx, cy, w, h), score in zip(filtered_boxes, filtered_scores):
        x1 = int(max(0, (cx - w / 2.0) * scale_x))
        y1 = int(max(0, (cy - h / 2.0) * scale_y))
        x2 = int(min(frame_w - 1, (cx + w / 2.0) * scale_x))
        y2 = int(min(frame_h - 1, (cy + h / 2.0) * scale_y))
        bw = max(1, x2 - x1)
        bh = max(1, y2 - y1)

        nms_boxes.append([x1, y1, bw, bh])
        nms_scores.append(float(score))
        xyxy_candidates.append((x1, y1, x2, y2, float(score)))

    indices = cv2.dnn.NMSBoxes(nms_boxes, nms_scores, conf_thres, iou_thres)
    if len(indices) == 0:
        return []

    return [xyxy_candidates[int(idx)] for idx in np.array(indices).flatten()]


# ============================================================
# GPS NMEA PARSER (NON-BLOCKING)
# ============================================================
def read_latest_gps(gps_serial, current_gps):
    if gps_serial is None:
        return current_gps

    latest = current_gps
    while gps_serial.in_waiting > 0:
        line = gps_serial.readline().decode("ascii", errors="ignore").strip()
        if line.startswith("$GNGGA") or line.startswith("$GPGGA"):
            data = line.split(",")
            if len(data) < 10:
                continue
            if data[6] != "0":  # 0 = no fix
                latest = {
                    "time": data[1],
                    "lat": data[2],
                    "ns": data[3],
                    "lon": data[4],
                    "ew": data[5],
                    "fix": data[6],
                    "sat": data[7],
                    "hdop": data[8],
                    "alt": data[9],
                }
    return latest


def show_gps_popup(gps_data):
    popup = np.zeros((300, 650, 3), dtype=np.uint8)
    cv2.putText(
        popup,
        "POTHOLE FILLING STARTED",
        (90, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2,
    )

    if gps_data is not None:
        cv2.putText(popup, f"Latitude  : {gps_data['lat']} {gps_data['ns']}", (40, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.putText(popup, f"Longitude : {gps_data['lon']} {gps_data['ew']}", (40, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.putText(popup, f"Altitude  : {gps_data['alt']} m", (40, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.putText(popup, f"Satellites: {gps_data['sat']}", (40, 195), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        has_fix = gps_data["fix"] in ("1", "2")
        status = "GPS FIX" if has_fix else "NO GPS FIX"
        color = (0, 255, 0) if has_fix else (0, 0, 255)
        cv2.putText(popup, f"Status    : {status}", (40, 235), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    else:
        cv2.putText(
            popup,
            "GPS DATA NOT AVAILABLE",
            (80, 150),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2,
        )

    cv2.imshow("Pothole GPS Tag", popup)
    cv2.waitKey(1500)
    cv2.destroyWindow("Pothole GPS Tag")


def main():
    parser = argparse.ArgumentParser(description="Autonomous Pothole Detection, Alignment & Filling")
    parser.add_argument("--config", default=None, help="Optional path to robot_config.yaml")
    parser.add_argument("--headless", action="store_true", help="Disable OpenCV GUI windows")
    args = parser.parse_args()

    cfg = load_config(args.config)

    engine_path = resolve_repo_path(cfg["model"]["trt_engine"])
    recordings_dir = resolve_repo_path(cfg["output"]["recordings_dir"])
    os.makedirs(recordings_dir, exist_ok=True)

    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    video_path = str(recordings_dir / f"pothole_{ts}.avi")
    csv_path = str(recordings_dir / f"pothole_log_{ts}.csv")

    arduino_port = cfg["serial"]["arduino_port"]
    arduino_baud = int(cfg["serial"]["arduino_baud"])
    gps_port = cfg["serial"]["gps_port"]
    gps_baud = int(cfg["serial"]["gps_baud"])

    cam_device = cfg["camera"]["device"]
    cam_w = int(cfg["camera"]["width"])
    cam_h = int(cfg["camera"]["height"])
    cam_fps = int(cfg["camera"]["fps"])
    record_fps = float(cfg["camera"]["record_fps"])

    input_size = int(cfg["model"]["input_size"])
    conf_thresh = float(cfg["model"]["conf_thresh"])
    iou_thresh = float(cfg["model"]["nms_iou_thresh"])

    center_band = int(cfg["control"]["center_band_px"])
    stop_y = int(cfg["control"]["stop_y_px"])
    fill_cooldown = float(cfg["control"]["fill_cooldown_sec"])
    display_gui = bool(cfg["output"]["display_gui"]) and not args.headless

    if not engine_path.exists():
        raise FileNotFoundError(
            f"TensorRT engine not found at {engine_path}. "
            "Build it on the Jetson Nano using scripts/build_trt_engine.sh."
        )

    cudart = load_cudart()
    trt_logger = trt.Logger(trt.Logger.WARNING)

    with open(engine_path, "rb") as f:
        runtime = trt.Runtime(trt_logger)
        engine = runtime.deserialize_cuda_engine(f.read())

    context = engine.create_execution_context()
    print(f"TensorRT engine loaded: {engine_path}")

    input_idx = None
    output_idx = None
    for i in range(engine.num_bindings):
        if engine.binding_is_input(i):
            input_idx = i
        else:
            output_idx = i

    if input_idx is None or output_idx is None:
        raise RuntimeError("Could not locate TensorRT input/output bindings")

    input_shape = tuple(engine.get_binding_shape(input_idx))
    output_shape = tuple(engine.get_binding_shape(output_idx))
    print(f"Bindings -> Input: {input_shape} | Output: {output_shape}")

    input_bytes = trt.volume(input_shape) * np.float32().nbytes
    output_bytes = trt.volume(output_shape) * np.float32().nbytes

    d_input = cuda_malloc(cudart, input_bytes)
    d_output = cuda_malloc(cudart, output_bytes)
    host_output = np.empty(output_shape, dtype=np.float32)

    cap = cv2.VideoCapture(cam_device)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open camera device: {cam_device}")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cam_w)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cam_h)
    cap.set(cv2.CAP_PROP_FPS, cam_fps)
    try:
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    except Exception:
        pass
    try:
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    except Exception:
        pass
    print("Camera opened")

    # Video writer (XVID + .avi with MJPG fallback for Jetson L4T OpenCV)
    out = None
    for codec in ("XVID", "MJPG"):
        writer = cv2.VideoWriter(
            video_path,
            cv2.VideoWriter_fourcc(*codec),
            record_fps,
            (cam_w, cam_h),
        )
        if writer.isOpened():
            out = writer
            print(f"Recording to: {video_path} (codec: {codec})")
            break
        writer.release()

    if out is None:
        raise RuntimeError(f"Could not initialize VideoWriter for {video_path}")

    csv_file = open(csv_path, "w", newline="", encoding="utf-8")
    csv_writer = csv.writer(csv_file)
    csv_writer.writerow([
        "timestamp", "latitude", "lat_dir",
        "longitude", "lon_dir", "altitude_m",
        "satellites", "hdop",
    ])
    print(f"CSV log: {csv_path}")

    ser = serial.Serial(arduino_port, arduino_baud, timeout=1)
    time.sleep(2.0)
    print(f"Arduino connected on {arduino_port}")

    gps = None
    try:
        gps = serial.Serial(gps_port, gps_baud, timeout=0.2)
        print(f"GPS connected on {gps_port}")
    except serial.SerialException as exc:
        print(f"[WARN] Could not open GPS port {gps_port} ({exc}). Continuing without GPS.")

    current_cmd = None
    fill_until = 0.0
    latest_gps = None
    exit_code = EXIT_SWITCH_MODE

    def send_cmd(cmd):
        nonlocal current_cmd
        if cmd is None or cmd == current_cmd:
            return
        ser.write(cmd.encode("ascii"))
        current_cmd = cmd
        print("Sent:", cmd)

        if cmd == "P":
            if latest_gps is not None:
                csv_writer.writerow([
                    datetime.datetime.now().isoformat(),
                    latest_gps["lat"], latest_gps["ns"],
                    latest_gps["lon"], latest_gps["ew"],
                    latest_gps["alt"], latest_gps["sat"], latest_gps["hdop"],
                ])
            else:
                csv_writer.writerow([
                    datetime.datetime.now().isoformat(),
                    "N/A", "N/A", "N/A", "N/A", "N/A", "N/A", "N/A",
                ])
            csv_file.flush()

            if display_gui:
                show_gps_popup(latest_gps)

    prev_t = time.time()

    try:
        while True:
            if keyboard.is_pressed("m"):
                print("Switching to Manual Mode...")
                exit_code = EXIT_SWITCH_MODE
                break

            ret, frame = cap.read()
            if not ret:
                continue

            latest_gps = read_latest_gps(gps, latest_gps)

            inp = preprocess(frame, input_size=input_size)
            cuda_h2d(cudart, d_input, inp)

            bindings = [0] * engine.num_bindings
            bindings[input_idx] = int(d_input.value)
            bindings[output_idx] = int(d_output.value)

            if not context.execute_v2(bindings):
                print("Inference failed")
                continue

            cuda_d2h(cudart, host_output, d_output)

            frame_h, frame_w = frame.shape[:2]
            detections = decode(
                host_output,
                frame_w,
                frame_h,
                input_size=input_size,
                conf_thres=conf_thresh,
                iou_thres=iou_thresh,
            )

            display = frame
            state = "SEARCHING"
            command = "F"
            now = time.time()

            if now < fill_until:
                state = "FILLING"
                command = None
            elif detections:
                best = max(detections, key=lambda d: d[4])
                x1, y1, x2, y2, conf = best
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                error_x = cx - (frame_w // 2)

                cv2.circle(display, (cx, cy), 4, (0, 0, 255), -1)

                if cy >= stop_y and abs(error_x) <= center_band:
                    state = "STOP_AND_FILL"
                    command = "P"
                    fill_until = now + fill_cooldown
                elif error_x < -center_band:
                    state = "ALIGN_LEFT"
                    command = "L"
                elif error_x > center_band:
                    state = "ALIGN_RIGHT"
                    command = "R"
                else:
                    state = "APPROACH"
                    command = "F"
            else:
                state = "SEARCHING"
                command = "F"

            if command is not None:
                send_cmd(command)

            # Draw alignment guides and detections
            cv2.line(display, (0, stop_y), (frame_w, stop_y), (0, 165, 255), 1)
            cv2.line(display, (frame_w // 2 - center_band, 0), (frame_w // 2 - center_band, frame_h), (255, 255, 0), 1)
            cv2.line(display, (frame_w // 2 + center_band, 0), (frame_w // 2 + center_band, frame_h), (255, 255, 0), 1)

            for x1, y1, x2, y2, conf in detections:
                cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(
                    display,
                    f"Pothole {conf:.2f}",
                    (x1, max(20, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    2,
                )

            now2 = time.time()
            fps = 1.0 / max(now2 - prev_t, 1e-6)
            prev_t = now2

            cv2.putText(display, f"FPS: {fps:.1f}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
            cv2.putText(display, f"STATE: {state}", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

            out.write(display)

            if display_gui:
                cv2.imshow("TensorRT Pothole Detection + Alignment", display)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    exit_code = EXIT_QUIT
                    break

    except KeyboardInterrupt:
        print("\nAutonomous mode interrupted")
        exit_code = EXIT_QUIT

    finally:
        # Always send STOP to Arduino before closing serial
        try:
            ser.write(b"S")
        except Exception:
            pass
        cap.release()
        out.release()
        csv_file.close()
        if display_gui:
            cv2.destroyAllWindows()
        cuda_free(cudart, d_input)
        cuda_free(cudart, d_output)
        ser.close()
        if gps is not None:
            gps.close()
        print("Autonomous mode closed cleanly (motors stopped).")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
