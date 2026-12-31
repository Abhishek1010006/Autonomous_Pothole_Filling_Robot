#!/usr/bin/env bash
set -euo pipefail

# Run directly on the NVIDIA Jetson Nano to compile models/best.onnx -> models/best.engine (FP16)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

ONNX_PATH="${1:-${REPO_ROOT}/models/best.onnx}"
ENGINE_PATH="${2:-${REPO_ROOT}/models/best.engine}"
TRTEXEC="${TRTEXEC:-/usr/src/tensorrt/bin/trtexec}"

if [[ ! -f "${ONNX_PATH}" ]]; then
    echo "Error: ONNX model not found at ${ONNX_PATH}"
    echo "Export best.pt to best.onnx on your PC using scripts/export_onnx.py first."
    exit 1
fi

if [[ ! -x "${TRTEXEC}" ]]; then
    echo "Error: trtexec not found at ${TRTEXEC}"
    exit 1
fi

echo "Building FP16 TensorRT engine..."
echo "  ONNX  : ${ONNX_PATH}"
echo "  Engine: ${ENGINE_PATH}"

"${TRTEXEC}" \
    --onnx="${ONNX_PATH}" \
    --saveEngine="${ENGINE_PATH}" \
    --fp16

echo "Done! TensorRT engine saved to ${ENGINE_PATH}"
