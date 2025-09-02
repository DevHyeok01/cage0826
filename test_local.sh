#!/bin/bash
# CAGE 로컬 테스트 스크립트

echo "=== CAGE 로컬 테스트 시작 ==="

# 환경변수 설정 (테스트용)
export FLASK_APP=application.py
export FLASK_ENV=development
export CLOUD_URL="http://localhost:5000"

# 로컬 서버 실행 (백그라운드)
echo "로컬 Flask 서버 시작..."
python3 application.py &
SERVER_PID=$!

# 잠시 대기
sleep 3

# 프레임 릴레이 실행 (테스트용 설정)
echo "프레임 릴레이 시작..."
./run_frame_relay.sh &
RELAY_PID=$!

# 테스트 실행
echo "테스트 중... (Ctrl+C로 중지)"
echo "서버 PID: $SERVER_PID"
echo "릴레이 PID: $RELAY_PID"

# 프로세스 모니터링
trap 'echo "테스트 중지..."; kill $RELAY_PID $SERVER_PID 2>/dev/null; exit' INT

# 대기
wait $RELAY_PID $SERVER_PID

echo "=== CAGE 로컬 테스트 완료 ==="
