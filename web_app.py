from flask import Flask, render_template, request, jsonify, Response
import cv2
import pandas as pd
from datetime import datetime
import os
import numpy as np
from werkzeug.utils import secure_filename
import threading
import time
import torch
from ultralytics import YOLO

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
app.config['OUTPUT_FOLDER'] = 'C:/face_detect_output'

# Ensure output folder exists
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# -----------------------------------------------------------------------------
# Model + face detector
# -----------------------------------------------------------------------------

MODEL_PATH     = "face.pt"
IMGSZ          = 224
CONF_THRESHOLD = 0.4
IOU_THRESHOLD  = 0.45
FACE_PAD       = 0.15

FONT            = cv2.FONT_HERSHEY_DUPLEX
FONT_SCALE      = 1.3
FONT_THICKNESS  = 2
BOX_THICKNESS   = 3
LABEL_PADDING   = 12

PALETTE = [
    (255,  99,  71),
    ( 50, 205,  50),
    ( 30, 144, 255),
    (255, 215,   0),
    (186,  85, 211),
    (255, 165,   0),
    (  0, 206, 209),
    (220,  20,  60),
]

# Lazy load YOLO model
model = None
face_detector = None


def get_model():
    global model
    if model is None:
        # Patch torch.load to use weights_only=False for trusted local .pt files
        original_load = torch.load

        def patched_load(*args, **kwargs):
            kwargs.setdefault('weights_only', False)
            return original_load(*args, **kwargs)

        torch.load = patched_load
        model = YOLO(MODEL_PATH)
        torch.load = original_load  # Restore original after loading
    return model


def load_face_detector():
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(cascade_path)
    if detector.empty():
        raise RuntimeError("Could not load Haar cascade. Check your OpenCV install.")
    print("[OK] Face detector loaded (Haar cascade)")
    return detector


def get_face_detector():
    global face_detector
    if face_detector is None:
        face_detector = load_face_detector()
    return face_detector


def detect_faces(detector, frame_gray: np.ndarray, frame_h: int, frame_w: int) -> list[list[int]]:
    faces_raw = detector.detectMultiScale(
        frame_gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(40, 40),
    )

    boxes = []
    if len(faces_raw) == 0:
        return boxes

    for (fx, fy, fw, fh) in faces_raw:
        pad_x = int(fw * FACE_PAD)
        pad_y = int(fh * FACE_PAD)
        x1 = max(0, fx - pad_x)
        y1 = max(0, fy - pad_y)
        x2 = min(frame_w, fx + fw + pad_x)
        y2 = min(frame_h, fy + fh + pad_y)
        boxes.append([x1, y1, x2, y2])

    return boxes


def classify_emotion(model_obj, face_crop: np.ndarray) -> tuple[str, float] | None:
    results = model_obj.predict(
        source=face_crop,
        conf=CONF_THRESHOLD,
        iou=IOU_THRESHOLD,
        imgsz=IMGSZ,
        device="cuda" if torch.cuda.is_available() else "cpu",
        verbose=False,
    )
    boxes = results[0].boxes
    if boxes is None or len(boxes) == 0:
        return None

    idx = int(boxes.conf.argmax())
    emotion = model_obj.names[int(boxes.cls[idx])]
    conf_v = float(boxes.conf[idx])
    return emotion, round(conf_v, 4)


def draw_detections(frame: np.ndarray, detections: list[dict]) -> np.ndarray:
    for i, det in enumerate(detections):
        x1, y1, x2, y2 = det["bbox"]
        emotion = det["emotion"].upper()
        conf = det["confidence"]
        color = PALETTE[i % len(PALETTE)]
        label = f"{emotion}  {conf:.0%}"

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, BOX_THICKNESS)

        (tw, th), baseline = cv2.getTextSize(label, FONT, FONT_SCALE, FONT_THICKNESS)
        pad = LABEL_PADDING
        label_h = th + baseline + pad * 2
        label_w = tw + pad * 2

        ly1 = max(0, y1 - label_h)
        ly2 = ly1 + label_h

        overlay = frame.copy()
        cv2.rectangle(overlay, (x1, ly1), (x1 + label_w, ly2), color, -1)
        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

        text_y = ly2 - baseline - pad // 2
        cv2.putText(frame, label, (x1 + pad, text_y),
                    FONT, FONT_SCALE, (255, 255, 255), FONT_THICKNESS, cv2.LINE_AA)

    return frame


# -----------------------------------------------------------------------------
# Web app state
# -----------------------------------------------------------------------------

# Global variable for webcam stream
camera = None
camera_active = False

# Live session detection data
live_detection_data = []
live_frame_count = 0
live_session_start = None
live_data_lock = threading.Lock()

ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def process_video_file(video_path, output_folder):
    """Process video file and return results"""
    model_obj = get_model()
    detector = get_face_detector()

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        return None, "Error: Could not open video source"

    # Get video properties
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    detection_data = []
    frame_count = 0

    # Setup output video
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_video_path = os.path.join(output_folder, f'processed_{timestamp}.mp4')
    output_excel_path = os.path.join(output_folder, f'results_{timestamp}.xlsx')

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    video_writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        timestamp_sec = frame_count / fps if fps > 0 else frame_count

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face_boxes = detect_faces(detector, gray, height, width)

        detections = []
        for idx, (x1, y1, x2, y2) in enumerate(face_boxes):
            crop = frame[y1:y2, x1:x2]
            result = classify_emotion(model_obj, crop)
            if not result:
                continue

            emotion, confidence = result
            detections.append({
                'bbox': [x1, y1, x2, y2],
                'emotion': emotion,
                'confidence': confidence,
            })

            detection_data.append({
                'Frame': frame_count,
                'Timestamp (seconds)': round(timestamp_sec, 2),
                'Detection ID': idx + 1,
                'Emotion': emotion,
                'Confidence': round(confidence, 4),
                'BBox_X1': int(x1),
                'BBox_Y1': int(y1),
                'BBox_X2': int(x2),
                'BBox_Y2': int(y2)
            })

        annotated_frame = draw_detections(frame, detections)
        video_writer.write(annotated_frame)

    cap.release()
    video_writer.release()

    # Save to Excel
    if detection_data:
        df = pd.DataFrame(detection_data)

        summary_data = df.groupby('Emotion').agg({
            'Confidence': ['mean', 'max', 'min'],
            'Frame': 'count'
        }).round(4)
        summary_data.columns = ['Avg_Confidence', 'Max_Confidence', 'Min_Confidence', 'Total_Detections']
        summary_data = summary_data.reset_index()

        with pd.ExcelWriter(output_excel_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Detailed Results', index=False)
            summary_data.to_excel(writer, sheet_name='Summary', index=False)

            metadata = pd.DataFrame({
                'Property': ['Video Source', 'Total Frames', 'Total Detections', 'Processing Date'],
                'Value': [
                    os.path.basename(video_path),
                    frame_count,
                    len(detection_data),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ]
            })
            metadata.to_excel(writer, sheet_name='Metadata', index=False)
    else:
        df = pd.DataFrame()

    results_info = {
        'total_frames': frame_count,
        'total_detections': len(detection_data),
        'unique_emotions': df['Emotion'].nunique() if not df.empty else 0,
        'output_video': output_video_path,
        'output_excel': output_excel_path,
        'emotions_detected': df['Emotion'].value_counts().to_dict() if not df.empty else {}
    }

    return results_info, None


def generate_frames():
    """Generator function for live webcam stream"""
    global camera, camera_active, live_detection_data, live_frame_count, live_session_start

    try:
        model_obj = get_model()
        detector = get_face_detector()
        camera = cv2.VideoCapture(0)

        if not camera.isOpened():
            print("Error: Could not open webcam")
            return

        camera_active = True
        fps = camera.get(cv2.CAP_PROP_FPS) or 30

        # Reset session data
        with live_data_lock:
            live_detection_data = []
            live_frame_count = 0
            live_session_start = datetime.now()

        while camera_active:
            success, frame = camera.read()
            if not success:
                break

            try:
                with live_data_lock:
                    live_frame_count += 1
                    current_frame = live_frame_count

                timestamp_sec = round(current_frame / fps, 2)

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                face_boxes = detect_faces(detector, gray, frame.shape[0], frame.shape[1])

                frame_detections = []
                detections = []
                for idx, (x1, y1, x2, y2) in enumerate(face_boxes):
                    crop = frame[y1:y2, x1:x2]
                    result = classify_emotion(model_obj, crop)
                    if not result:
                        continue

                    emotion, confidence = result
                    detections.append({
                        'bbox': [x1, y1, x2, y2],
                        'emotion': emotion,
                        'confidence': confidence,
                    })

                    frame_detections.append({
                        'Frame': current_frame,
                        'Timestamp (seconds)': timestamp_sec,
                        'Person ID': idx + 1,
                        'Emotion': emotion,
                        'Confidence': round(confidence, 4),
                        'BBox_X1': int(x1),
                        'BBox_Y1': int(y1),
                        'BBox_X2': int(x2),
                        'BBox_Y2': int(y2)
                    })

                if frame_detections:
                    with live_data_lock:
                        live_detection_data.extend(frame_detections)

                annotated_frame = draw_detections(frame, detections)

                ret, buffer = cv2.imencode('.jpg', annotated_frame)
                frame_bytes = buffer.tobytes()

                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            except Exception as e:
                print(f"Frame processing error: {e}")
                continue

    except Exception as e:
        print(f"Camera initialization error: {e}")
    finally:
        if camera is not None:
            camera.release()
            camera_active = False


# -----------------------------------------------------------------------------
# Routes
# -----------------------------------------------------------------------------

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/detect')
def detect():
    return render_template('detect.html')


@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/start_live_detection', methods=['POST'])
def start_live_detection():
    global camera_active
    camera_active = True
    return jsonify({'status': 'started'})


@app.route('/stop_live_detection', methods=['POST'])
def stop_live_detection():
    global camera, camera_active, live_detection_data, live_frame_count, live_session_start
    camera_active = False
    time.sleep(0.3)  # Allow generator to finish
    if camera is not None:
        camera.release()
        camera = None

    # Build emotion summary from session data
    with live_data_lock:
        data_snapshot = list(live_detection_data)
        frame_count = live_frame_count
        session_start = live_session_start

    emotions_detected = {}
    person_emotion_counts = {}

    for row in data_snapshot:
        emotion = row['Emotion']
        person_id = row['Person ID']
        emotions_detected[emotion] = emotions_detected.get(emotion, 0) + 1

        key = f"Person {person_id}"
        if key not in person_emotion_counts:
            person_emotion_counts[key] = {}
        person_emotion_counts[key][emotion] = person_emotion_counts[key].get(emotion, 0) + 1

    session_info = {
        'status': 'stopped',
        'total_frames': frame_count,
        'total_detections': len(data_snapshot),
        'unique_emotions': len(emotions_detected),
        'emotions_detected': emotions_detected,
        'person_emotion_counts': person_emotion_counts,
        'has_data': len(data_snapshot) > 0,
        'session_start': session_start.strftime('%Y-%m-%d %H:%M:%S') if session_start else ''
    }

    return jsonify(session_info)


@app.route('/save_live_results', methods=['POST'])
def save_live_results():
    global live_detection_data, live_frame_count, live_session_start

    with live_data_lock:
        data_snapshot = list(live_detection_data)
        frame_count = live_frame_count
        session_start = live_session_start

    if not data_snapshot:
        return jsonify({'error': 'No detection data to save'}), 400

    try:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_excel_path = os.path.join(app.config['OUTPUT_FOLDER'], f'live_results_{timestamp}.xlsx')

        df = pd.DataFrame(data_snapshot)

        # Emotion Summary sheet
        emotion_summary = df.groupby('Emotion').agg(
            Count=('Emotion', 'count'),
            Avg_Confidence=('Confidence', 'mean'),
            Max_Confidence=('Confidence', 'max'),
            Min_Confidence=('Confidence', 'min')
        ).round(4).reset_index()
        total = emotion_summary['Count'].sum()
        emotion_summary['Percentage (%)'] = (emotion_summary['Count'] / total * 100).round(2)

        # Per-Person Emotion Counts sheet
        person_emotions = df.groupby(['Person ID', 'Emotion']).size().reset_index(name='Count')
        person_pivot = person_emotions.pivot_table(
            index='Person ID', columns='Emotion', values='Count', fill_value=0
        ).reset_index()
        person_pivot.columns.name = None
        person_pivot.insert(0, 'Person Label', ['Person ' + str(i) for i in person_pivot['Person ID']])

        # Metadata sheet
        metadata = pd.DataFrame({
            'Property': ['Source', 'Session Start', 'Total Frames', 'Total Detections', 'Save Date'],
            'Value': [
                'Live Webcam',
                session_start.strftime('%Y-%m-%d %H:%M:%S') if session_start else '',
                frame_count,
                len(data_snapshot),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ]
        })

        with pd.ExcelWriter(output_excel_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Detailed Results', index=False)
            emotion_summary.to_excel(writer, sheet_name='Emotion Summary', index=False)
            person_pivot.to_excel(writer, sheet_name='Per-Person Emotions', index=False)
            metadata.to_excel(writer, sheet_name='Metadata', index=False)

        print(f"\nOK Live session results saved to: {output_excel_path}")

        return jsonify({
            'status': 'saved',
            'output_excel': output_excel_path,
            'total_frames': frame_count,
            'total_detections': len(data_snapshot)
        })

    except Exception as e:
        print(f"Save error: {e}")
        return jsonify({'error': f'Failed to save: {str(e)}'}), 500


@app.route('/upload_video', methods=['POST'])
def upload_video():
    try:
        if 'video' not in request.files:
            return jsonify({'error': 'No video file provided'}), 400

        file = request.files['video']

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

            print(f"Saving uploaded file to: {filepath}")
            file.save(filepath)

            try:
                print(f"Processing video: {filepath}")
                results_info, error = process_video_file(filepath, app.config['OUTPUT_FOLDER'])

                if error:
                    print(f"Processing error: {error}")
                    return jsonify({'error': error}), 500

                # Clean up uploaded file
                if os.path.exists(filepath):
                    os.remove(filepath)
                    print(f"Cleaned up temporary file: {filepath}")

                return jsonify({
                    'status': 'success',
                    'results': results_info
                })
            except Exception as e:
                print(f"Video processing exception: {str(e)}")
                if os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({'error': f'Processing failed: {str(e)}'}), 500

        return jsonify({'error': 'Invalid file type. Supported: MP4, AVI, MOV, MKV, FLV, WMV'}), 400
    except Exception as e:
        print(f"Upload endpoint exception: {str(e)}")
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@app.route('/get_output_folder', methods=['GET'])
def get_output_folder():
    return jsonify({'folder': app.config['OUTPUT_FOLDER']})


if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("Face Emotion Detection Web App")
    print("=" * 60)
    print(f"\nOutput folder: {app.config['OUTPUT_FOLDER']}")
    print("All results will be saved here automatically!\n")
    print("Starting server...")
    print("Open your browser and go to: http://localhost:5001")
    print("Press CTRL+C to stop the server\n")
    print("=" * 60 + "\n")

    try:
        app.run(host='127.0.0.1', port=5001, debug=False, use_reloader=False, threaded=True)
    except KeyboardInterrupt:
        print("\n\nServer stopped by user")
    except Exception as e:
        print(f"\n\nServer error: {e}")
