#!/bin/bash
# CAGE 프레임 릴레이 실행 스크립트

# 환경변수 설정
CLOUD_URL="${CLOUD_URL:-http://localhost:5000}"
CAMERA_ID="${CAMERA_ID:-0}"
FRAME_WIDTH="${FRAME_WIDTH:-320}"
FRAME_HEIGHT="${FRAME_HEIGHT:-240}"
FRAME_FPS="${FRAME_FPS:-5}"
FRAME_QUALITY="${FRAME_QUALITY:-50}"

echo "=== CAGE 프레임 릴레이 시작 ==="
echo "클라우드 URL: $CLOUD_URL"
echo "카메라 ID: $CAMERA_ID"
echo "해상도: ${FRAME_WIDTH}x${FRAME_HEIGHT}"
echo "FPS: $FRAME_FPS"
echo "품질: $FRAME_QUALITY"
echo "================================"

# Python 실행
python3 frame_relay.py \
    --cloud-url "$CLOUD_URL" \
    --camera-id "$CAMERA_ID" \
    --width "$FRAME_WIDTH" \
    --height "$FRAME_HEIGHT" \
    --fps "$FRAME_FPS" \
    --quality "$FRAME_QUALITY"

echo "프레임 릴레이 종료"
