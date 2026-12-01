#!/bin/bash
# Prepare a fresh environment to run the pipeline. Usage: bash setup.sh <repo_dir> <work_dir>
set -e
REPO=${1:-/home/claude/money-machine-pipeline}; WORK=${2:-/home/claude/video_work}
pip install --break-system-packages -q kokoro-onnx soundfile pillow numpy 2>&1 | tail -1
mkdir -p /home/claude/video/models /mnt/user-data/uploads /home/claude/channel "$WORK"
cp -n "$REPO"/assets/* /mnt/user-data/uploads/
cp -n "$REPO"/channel/avatar.png /home/claude/channel/
cd /home/claude/video/models
[ -f kokoro-v1.0.onnx ] || curl -sL -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f voices-v1.0.bin ] || curl -sL -O https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
cp -n "$REPO"/*.py "$REPO"/*.json "$REPO"/*.jpg "$WORK"/
ls -la /home/claude/video/models
