import os
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import cv2
import numpy as np
import base64
import time
from ultralytics import YOLO

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# 모델 경로
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, 'models', 'yolo11n.pt')

# YOLO 모델 로드 (경량화)
try:
    yolo_model = YOLO(MODEL_PATH)
except Exception as e:
    yolo_model = None
    print(f"YOLO 모델 로드 실패: {e}")

# ArUco 시스템 로드
try:
    import cv2.aruco as aruco
    aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_4X4_50)
    aruco_params = aruco.DetectorParameters()
    aruco_detector = aruco.ArucoDetector(aruco_dict, aruco_params)
    ARUCO_AVAILABLE = True
except Exception:
    ARUCO_AVAILABLE = False

# 프레임 저장소 (실시간 영상 릴레이용)
latest_frame = None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'yolo_loaded': yolo_model is not None, 'aruco_loaded': ARUCO_AVAILABLE})

# ArUco 신원 확인
@app.route('/aruco/upload', methods=['POST'])
def aruco_upload():
    if 'image' not in request.files:
        return jsonify({'error': 'No image'}), 400
    file = request.files['image']
    image = cv2.imdecode(np.frombuffer(file.read(), np.uint8), cv2.IMREAD_COLOR)
    if not ARUCO_AVAILABLE:
        return jsonify({'error': 'ArUco not available'}), 500
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    corners, ids, _ = aruco_detector.detectMarkers(gray)
    markers = []
    if ids is not None:
        for i, marker_id in enumerate(ids.flatten()):
            markers.append({'id': int(marker_id), 'center': np.mean(corners[i][0], axis=0).tolist()})
    return jsonify({'markers': markers})

# YOLO 화재 감지 (경량화)
@app.route('/fire/detect', methods=['POST'])
def fire_detect():
    if 'image' not in request.files:
        return jsonify({'error': 'No image'}), 400
    file = request.files['image']
    image = cv2.imdecode(np.frombuffer(file.read(), np.uint8), cv2.IMREAD_COLOR)
    # 해상도 축소 (성능 최적화)
    image = cv2.resize(image, (320, 240))
    if yolo_model is None:
        return jsonify({'error': 'YOLO not available'}), 500
    results = yolo_model(image, verbose=False)
    fire_detected = False
    confidence = 0
    for result in results:
        if result.boxes is not None:
            for box in result.boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                # 예시: 클래스 0이 화재라면
                if cls == 0 and conf > 0.5:
                    fire_detected = True
                    confidence = max(confidence, conf)
    return jsonify({'fire_detected': fire_detected, 'confidence': confidence})

# 실시간 프레임 릴레이 (로컬 서버에서 POST로 프레임 전송)
@app.route('/receive_frame', methods=['POST'])
def receive_frame():
    global latest_frame
    data = request.get_json()
    frame_b64 = data['frame']
    frame_bytes = base64.b64decode(frame_b64)
    frame_array = np.frombuffer(frame_bytes, dtype=np.uint8)
    frame = cv2.imdecode(frame_array, cv2.IMREAD_COLOR)
    latest_frame = frame
    # WebSocket으로 브라우저에 실시간 전송
    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 50])
    socketio.emit('new_frame', {'frame': base64.b64encode(buffer).decode('utf-8')}, broadcast=True)
    return jsonify({'status': 'ok'})

# HTTP MJPEG 스트림 (백업용)
@app.route('/video_feed')
def video_feed():
    def generate():
        while True:
            if latest_frame is not None:
                _, buffer = cv2.imencode('.jpg', latest_frame, [cv2.IMWRITE_JPEG_QUALITY, 50])
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            time.sleep(0.2)  # 5 FPS
    return app.response_class(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

# Discord 알림 (환경변수로 토큰/채널ID 관리)
import requests as pyrequests
@app.route('/alert/send', methods=['POST'])
def send_alert():
    DISCORD_WEBHOOK = os.environ.get('DISCORD_WEBHOOK')
    if not DISCORD_WEBHOOK:
        return jsonify({'error': 'No webhook'}), 500
    data = request.get_json()
    message = data.get('message', 'Alert from CAGE system')
    pyrequests.post(DISCORD_WEBHOOK, json={'content': message})
    return jsonify({'status': 'sent'})

# 로봇 제어 (로컬 서버로 명령 릴레이)
@app.route('/robot/command/<cmd>', methods=['POST'])
def robot_command(cmd):
    ROBOT_SERVER_URL = os.environ.get('ROBOT_SERVER_URL')
    if not ROBOT_SERVER_URL:
        return jsonify({'error': 'No robot server url'}), 500
    try:
        resp = pyrequests.post(f"{ROBOT_SERVER_URL}/robot/command/{cmd}", json=request.get_json(), timeout=5)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# EB WSGI 호환
application = app

if __name__ == "__main__":
    socketio.run(app, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
