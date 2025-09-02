# CAGE Unitree Robot Cloud System

AWS Elastic Beanstalk를 위한 Unitree Go2 로봇 제어 시스템입니다.

## 🚀 배포 방법

### 1. EB CLI 설치 및 초기화
```bash
pip install awsebcli
eb init --platform python-3.9 --region ap-northeast-2
```

### 2. 환경 생성
```bash
eb create cage-aws-prod --instance_type t2.micro
```

### 3. 환경변수 설정
```bash
eb setenv DISCORD_WEBHOOK=https://discord.com/api/webhooks/...
eb setenv ROBOT_SERVER_URL=http://your-local-server:5010
```

### 4. 배포
```bash
eb deploy
```

### 5. 배포 확인
```bash
eb open
```

## 🔧 로컬 서버 연동

### 프레임 릴레이 설정

로컬에서 AWS EB로 실시간 영상 스트리밍을 위해 프레임 릴레이를 실행하세요:

#### 1. 환경변수 설정
```bash
export CLOUD_URL="https://your-eb-app.amazonaws.com"
export CAMERA_ID=0
export FRAME_WIDTH=320
export FRAME_HEIGHT=240
export FRAME_FPS=5
export FRAME_QUALITY=50
```

#### 2. 프레임 릴레이 실행
```bash
# 자동 설정으로 실행
./run_frame_relay.sh

# 또는 수동 설정으로 실행
python3 frame_relay.py --cloud-url https://your-eb-app.amazonaws.com --fps 5 --quality 50
```

#### 3. 로컬 테스트
```bash
# 로컬에서 서버와 릴레이 동시 실행
./test_local.sh
```

### 프레임 릴레이 파일 설명
- `frame_relay.py`: 메인 프레임 릴레이 모듈
- `run_frame_relay.sh`: 실행 스크립트
- `test_local.sh`: 로컬 테스트 스크립트

## 📋 기능

- ✅ 실시간 영상 스트리밍 (프레임 릴레이)
- ✅ ArUco 마커 신원 확인
- ✅ YOLO 화재 감지
- ✅ Discord 알림
- ✅ 로봇 원격 제어
- ✅ WebSocket 실시간 통신

## ⚠️ 프리티어 한계

- t2.micro 인스턴스 사용
- 월 15GB 데이터 전송 제한
- 월 750시간 컴퓨팅 시간 제한

## 🔧 개발 환경

- Python 3.9+
- Flask + SocketIO
- OpenCV + Ultralytics YOLO
- AWS Elastic Beanstalk

---

# cage-unitree-project
Unitree-project

# 의존성 파일 설치 방법:

## 1. requirements.txt의 의존성 모두 설치.

## 2. 루트 디렉토리에 다음의 라이브러리 클론.
- https://github.com/legion1581/go2_webrtc_connect.git
- 해당 repo의 readme.md 파일에 안내되어 있는 installation 방법을 따를 것.