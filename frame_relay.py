#!/usr/bin/env python3
"""
CAGE 로컬 프레임 릴레이 서버
AWS Elastic Beanstalk로 실시간 영상 스트리밍을 위한 프레임 전송
"""

import cv2
import base64
import requests
import time
import argparse
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FrameRelay:
    def __init__(self, cloud_url, camera_id=0, width=320, height=240, fps=5, quality=50):
        self.cloud_url = cloud_url.rstrip('/')
        self.camera_id = camera_id
        self.width = width
        self.height = height
        self.fps = fps
        self.quality = quality
        self.cap = None

    def initialize_camera(self):
        """카메라 초기화"""
        self.cap = cv2.VideoCapture(self.camera_id)
        if not self.cap.isOpened():
            raise RuntimeError(f"카메라 {self.camera_id}를 열 수 없습니다")

        # 해상도 설정
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self.cap.set(cv2.CAP_PROP_FPS, self.fps)

        logger.info(f"카메라 초기화 완료: {self.width}x{self.height}, {self.fps} FPS")

    def capture_and_encode_frame(self):
        """프레임을 캡처하고 Base64로 인코딩"""
        ret, frame = self.cap.read()
        if not ret:
            return None

        # JPEG 압축
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, self.quality])
        frame_b64 = base64.b64encode(buffer).decode('utf-8')

        return frame_b64

    def send_frame_to_cloud(self, frame_b64):
        """프레임을 클라우드 서버로 전송"""
        try:
            payload = {
                'frame': frame_b64,
                'timestamp': time.time(),
                'camera_id': self.camera_id
            }

            response = requests.post(
                f"{self.cloud_url}/receive_frame",
                json=payload,
                timeout=3
            )

            if response.status_code == 200:
                logger.debug("프레임 전송 성공")
                return True
            else:
                logger.warning(f"프레임 전송 실패: {response.status_code}")
                return False

        except requests.exceptions.Timeout:
            logger.warning("클라우드 서버 타임아웃")
            return False
        except requests.exceptions.ConnectionError:
            logger.error("클라우드 서버 연결 실패")
            return False
        except Exception as e:
            logger.error(f"프레임 전송 오류: {e}")
            return False

    def run(self):
        """메인 루프 실행"""
        logger.info("프레임 릴레이 시작")
        logger.info(f"클라우드 서버: {self.cloud_url}")
        logger.info(f"카메라: {self.camera_id}, 해상도: {self.width}x{self.height}")
        logger.info(f"FPS: {self.fps}, 품질: {self.quality}")

        frame_interval = 1.0 / self.fps
        frame_count = 0
        start_time = time.time()

        try:
            while True:
                frame_start = time.time()

                # 프레임 캡처 및 전송
                frame_b64 = self.capture_and_encode_frame()
                if frame_b64 and self.send_frame_to_cloud(frame_b64):
                    frame_count += 1

                    # FPS 계산 및 로깅
                    elapsed = time.time() - start_time
                    if elapsed >= 10:  # 10초마다 FPS 로깅
                        actual_fps = frame_count / elapsed
                        logger.info(f"실시간 FPS: {actual_fps:.1f}")
                        frame_count = 0
                        start_time = time.time()

                # 프레임 간격 유지
                processing_time = time.time() - frame_start
                sleep_time = max(0, frame_interval - processing_time)
                time.sleep(sleep_time)

        except KeyboardInterrupt:
            logger.info("프레임 릴레이 중지")
        except Exception as e:
            logger.error(f"릴레이 실행 오류: {e}")
        finally:
            if self.cap:
                self.cap.release()

def main():
    parser = argparse.ArgumentParser(description='CAGE 프레임 릴레이 서버')
    parser.add_argument('--cloud-url', required=True, help='클라우드 서버 URL')
    parser.add_argument('--camera-id', type=int, default=0, help='카메라 ID (기본값: 0)')
    parser.add_argument('--width', type=int, default=320, help='프레임 너비 (기본값: 320)')
    parser.add_argument('--height', type=int, default=240, help='프레임 높이 (기본값: 240)')
    parser.add_argument('--fps', type=int, default=5, help='프레임률 (기본값: 5)')
    parser.add_argument('--quality', type=int, default=50, help='JPEG 품질 (기본값: 50)')

    args = parser.parse_args()

    # 프레임 릴레이 실행
    relay = FrameRelay(
        cloud_url=args.cloud_url,
        camera_id=args.camera_id,
        width=args.width,
        height=args.height,
        fps=args.fps,
        quality=args.quality
    )

    try:
        relay.initialize_camera()
        relay.run()
    except Exception as e:
        logger.error(f"프레임 릴레이 초기화 실패: {e}")
        return 1

    return 0

if __name__ == "__main__":
    exit(main())
