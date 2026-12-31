"""Centralized configuration loader with safe built-in defaults."""

from pathlib import Path
import copy

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = REPO_ROOT / "config" / "robot_config.yaml"

DEFAULTS = {
    "serial": {
        "arduino_port": "/dev/ttyUSB0",
        "arduino_baud": 9600,
        "gps_port": "/dev/ttyTHS1",
        "gps_baud": 115200,
    },
    "camera": {
        "device": 0,
        "width": 640,
        "height": 480,
        "fps": 30,
        "record_fps": 10.0,
    },
    "model": {
        "trt_engine": "models/best.engine",
        "yolo_weights": "models/best.pt",
        "input_size": 640,
        "conf_thresh": 0.40,
        "nms_iou_thresh": 0.45,
    },
    "control": {
        "center_band_px": 70,
        "stop_y_px": 360,
        "fill_cooldown_sec": 8.0,
    },
    "output": {
        "recordings_dir": "recordings",
        "display_gui": True,
    },
    "volume_estimation": {
        "conf_thresh": 0.50,
        "min_contour_area_px": 500,
        "collar_margin_px": 15,
        "collar_step_px": 2,
    },
}


def _deep_merge(base, override):
    result = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


def load_config(config_path=None):
    """Load YAML config and merge with defaults."""
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    if not path.exists():
        return copy.deepcopy(DEFAULTS)

    try:
        import yaml  # type: ignore

        with open(path, "r", encoding="utf-8") as f:
            user_cfg = yaml.safe_load(f) or {}
        return _deep_merge(DEFAULTS, user_cfg)
    except ImportError:
        print("[WARN] PyYAML not installed; using built-in default configuration.")
        return copy.deepcopy(DEFAULTS)


def resolve_repo_path(path_str):
    """Resolve relative paths against the repository root."""
    p = Path(path_str)
    if p.is_absolute():
        return p
    return (REPO_ROOT / p).resolve()
