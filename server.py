# server.py
import os
import cv2
import base64
import json
import numpy as np
from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import logging

# Optional: configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("server")

# === OPTIONAL: auto-download model at startup (uncomment & set MODEL_URL) ===
# MODEL_PATH = "yolov4-tiny.weights"
# MODEL_URL = "https://your-storage.com/path/to/yolov4-tiny.weights"
# if not os.path.exists(MODEL_PATH):
#     logger.info("Downloading model...")
#     import requests
#     with requests.get(MODEL_URL, stream=True) as r:
#         r.raise_for_status()
#         with open(MODEL_PATH, "wb") as f:
#             for chunk in r.iter_content(chunk_size=8192):
#                 if chunk:
#                     f.write(chunk)
#     logger.info("Model downloaded.")

# === Replace this with your actual detection function ===
def detect_in_image(np_img):
    """
    Accepts: np_img (H x W x 3) in RGB uint8
    Returns: list of detections, e.g.
     [{'x': 10, 'y': 20, 'w': 50, 'h': 120, 'score': 0.92, 'label': 'person'}, ...]
    """
    # === PLACEHOLDER: no detections ===
    return []

# App setup
app = Flask(__name__, static_folder='.')
CORS(app)

# NOTE: do NOT set async_mode='eventlet' here if you deploy with gevent.
# Let SocketIO auto-detect or explicitly use 'gevent' if desired:
socketio = SocketIO(app, cors_allowed_origins="*")  # auto-detect async backend

PORT = int(os.environ.get("PORT", 5000))


@app.route('/')
def index():
    return jsonify({"ok": True, "msg": "Backend running"})


@app.route('/viewer')
def viewer_html():
    return send_from_directory('.', 'viewer.html')


@socketio.on('connect')
def client_connect():
    logger.info("Client connected")
    emit('connected', {'msg': 'ok'})


@socketio.on('disconnect')
def client_disconnect():
    logger.info("Client disconnected")


@socketio.on('frame')
def handle_frame(data):
    """
    Expected incoming `data`:
      { "image": "data:image/jpeg;base64,...." , "meta": {...} }
    Emits:
      - 'detections' (JSON list of detection dicts)
      - optionally 'frame' (forwarded original frame) to viewers
    """
    try:
        b64 = data.get('image', '')
        if not b64:
            return

        # Accept both data-uri (data:image/jpeg;base64,...) and raw base64
        if ',' in b64:
            b64 = b64.split(',', 1)[1]

        # decode base64 to bytes
        img_bytes = base64.b64decode(b64)
        arr = np.frombuffer(img_bytes, np.uint8)
        np_img = cv2.imdecode(arr, cv2.IMREAD_COLOR)  # BGR format
        if np_img is None:
            logger.warning("[server] failed to decode image")
            return

        # Convert BGR to RGB (your detector may expect RGB)
        np_img = cv2.cvtColor(np_img, cv2.COLOR_BGR2RGB)

        # Run detection (replace with real detector)
        detections = detect_in_image(np_img)

        result = {
            'detections': detections,
            # optionally include meta/frame id/timestamp
        }

        # Emit detection JSON to all connected viewers
        socketio.emit('detections', result)

        # Optionally forward the original frame back to viewers (data URI)
        socketio.emit('frame', {
            'image': 'data:image/jpeg;base64,' + base64.b64encode(img_bytes).decode('utf-8')
        })

    except Exception as e:
        logger.exception("Error processing frame: %s", e)


if __name__ == '__main__':
    # Dev: run with the built-in server (good for development)
    socketio.run(app, host='0.0.0.0', port=PORT)