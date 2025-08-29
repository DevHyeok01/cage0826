import threading
import time
from typing import Callable, Optional

import cv2
import numpy as np


class OpticalFlowNavigator:
    """
    카메라 프레임만으로 광류 기반 반응형 주행을 수행하는 경량 내비게이터.
    get_frame: 최신 프레임을 반환하는 콜백 (np.ndarray BGR 또는 None)
    move(vx, yaw): 속도 명령 콜백. vx(+앞), yaw(+좌회전)
    """

    def __init__(
        self,
        get_frame: Callable[[], Optional[np.ndarray]],
        move: Callable[[float, float], None],
        fps: float = 10.0,
        base_speed: float = 0.12,   # 안전 시작 속도
        max_speed: float = 0.3,
        yaw_kp: float = 1.0,        # 좌/우 광류 차이 → 회전 비례 게인
        front_slow_k: float = 1.2,  # 정면 위험 감속 계수
        stop_thresh: float = 2.5,   # 정면 광류 평균 정지 임계
        slow_thresh: float = 1.0,   # 정면 광류 평균 감속 임계
        dead_flow: float = 0.02,    # 노이즈 하한
    ):
        self.get_frame = get_frame
        self.move = move
        self.dt = max(0.05, 1.0 / max(1e-6, fps))

        self.base_speed = base_speed
        self.max_speed = max_speed
        self.yaw_kp = yaw_kp
        self.front_slow_k = front_slow_k
        self.stop_thresh = stop_thresh
        self.slow_thresh = slow_thresh
        self.dead_flow = dead_flow

        self._stop = threading.Event()
        self._thr = threading.Thread(target=self._loop, daemon=True)
        self._prev_gray = None

    def start(self):
        self._stop.clear()
        if not self._thr.is_alive():
            self._thr = threading.Thread(target=self._loop, daemon=True)
            self._thr.start()

    def stop(self):
        self._stop.set()
        try:
            self.move(0.0, 0.0)  # 정지 보장
        except Exception:
            pass

    def is_running(self) -> bool:
        return self._thr.is_alive() and not self._stop.is_set()

    @staticmethod
    def _mean_mag(region_flow):
        fx = region_flow[..., 0]
        fy = region_flow[..., 1]
        mag = np.sqrt(fx * fx + fy * fy)
        return float(np.mean(mag))

    def _loop(self):
        while not self._stop.is_set():
            t0 = time.time()
            frame = self.get_frame()
            if frame is None:
                # 프레임 없으면 정지 유지 후 대기
                try:
                    self.move(0.0, 0.0)
                except Exception:
                    pass
                time.sleep(0.05)
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            vx_cmd = 0.0
            yaw_cmd = 0.0

            if self._prev_gray is not None:
                # 광류 계산
                flow = cv2.calcOpticalFlowFarneback(
                    self._prev_gray, gray, None,
                    pyr_scale=0.5, levels=2, winsize=21,
                    iterations=3, poly_n=5, poly_sigma=1.2, flags=0
                )

                h, w = gray.shape
                left = flow[:, : w // 2]
                right = flow[:, w // 2 :]
                cx0, cx1 = int(w * 0.4), int(w * 0.6)
                center = flow[:, cx0:cx1]

                m_left = self._mean_mag(left)
                m_right = self._mean_mag(right)
                m_center = self._mean_mag(center)

                # 노이즈 하한
                m_left = 0.0 if m_left < self.dead_flow else m_left
                m_right = 0.0 if m_right < self.dead_flow else m_right
                m_center = 0.0 if m_center < self.dead_flow else m_center

                # 회전: 장애물 쪽(광류↑) 반대 방향으로 회전
                yaw_cmd = float(self.yaw_kp * (m_right - m_left))  # right>left → +yaw(좌회전)

                # 전진: 정면 위험도 기반 감속/정지
                if m_center > self.stop_thresh:
                    vx_cmd = 0.0
                else:
                    vx = self.base_speed
                    if m_center > self.slow_thresh:
                        ratio = (m_center - self.slow_thresh) / max(1e-6, (self.stop_thresh - self.slow_thresh))
                        vx = max(0.05, self.base_speed * (1.0 - self.front_slow_k * ratio))
                    vx_cmd = float(np.clip(vx, 0.0, self.max_speed))

            # 명령 전송
            try:
                self.move(vx_cmd, yaw_cmd)
            except Exception:
                pass

            self._prev_gray = gray

            # 주기 유지
            dt = time.time() - t0
            time.sleep(max(0.0, self.dt - dt))
