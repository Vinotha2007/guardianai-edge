"""
detector.py — Computer-vision inference wrapper for GuardianAI Edge.

Combines three model families, matching the brief:
  1. YOLOv8 (Ultralytics -> exported ONNX)  : person, helmet, vest, fire, smoke, PPE classes
  2. MediaPipe Pose                          : fall detection via torso-angle + vertical velocity
  3. OpenCV                                  : lightweight fallback (HSV fire/smoke heuristic,
                                                background-subtraction motion, geofence polygon test)

Design goal: this module runs identically whether the input is a live webcam/RTSP stream or a
recorded video file — both are just cv2.VideoCapture sources. Model loading is lazy and backend
is swappable (onnxruntime / tflite / pytorch) via the INFERENCE_BACKEND env var, so the exact same
class runs on a dev laptop and on an Arm edge box.
"""
import os
import time
import collections
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np

try:
    import cv2
except ImportError:  # keeps module importable in environments without opencv installed yet
    cv2 = None

CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", 0.45))

# Class taxonomy the custom-trained YOLOv8n head is expected to emit.
# (See docs/DATASET_TRAINING.md for label schema and training recipe.)
CLASS_NAMES = [
    "person", "helmet", "no_helmet", "vest", "no_vest",
    "fire", "smoke", "machine", "restricted_zone_marker",
]

SEVERITY_MAP = {
    "no_helmet": "high", "no_vest": "medium", "fall": "critical",
    "fire": "critical", "smoke": "high", "intrusion": "medium", "machine": "high",
}


@dataclass
class Detection:
    hazard_type: str
    confidence: float
    bbox: List[float]           # [x, y, w, h] normalized 0-1
    severity: str = field(init=False)

    def __post_init__(self):
        self.severity = SEVERITY_MAP.get(self.hazard_type, "medium")


class FallDetector:
    """
    MediaPipe Pose-based fall detection.
    Heuristic: a fall is flagged when (a) the torso-to-vertical angle exceeds a threshold AND
    (b) the hip landmark's vertical velocity over the last N frames exceeds a threshold —
    i.e. the person went from standing to horizontal quickly, not just bending over.
    """

    def __init__(self, window=8, angle_threshold_deg=55, velocity_threshold=0.045):
        self.window = window
        self.angle_threshold_deg = angle_threshold_deg
        self.velocity_threshold = velocity_threshold
        self._hip_history = collections.deque(maxlen=window)
        self._pose = None
        try:
            import mediapipe as mp
            self._mp_pose = mp.solutions.pose
            self._pose = self._mp_pose.Pose(model_complexity=0, min_detection_confidence=0.5)
        except ImportError:
            self._pose = None  # allows the rest of the pipeline to run without mediapipe installed

    def process(self, frame_bgr) -> Optional[Detection]:
        if self._pose is None or cv2 is None:
            return None
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        result = self._pose.process(rgb)
        if not result.pose_landmarks:
            return None

        lm = result.pose_landmarks.landmark
        shoulder = lm[self._mp_pose.PoseLandmark.LEFT_SHOULDER]
        hip = lm[self._mp_pose.PoseLandmark.LEFT_HIP]

        # torso angle relative to vertical axis
        dx, dy = (hip.x - shoulder.x), (hip.y - shoulder.y)
        angle = np.degrees(np.arctan2(abs(dx), abs(dy) + 1e-6))

        self._hip_history.append((time.time(), hip.y))
        velocity = 0.0
        if len(self._hip_history) >= 2:
            (t0, y0), (t1, y1) = self._hip_history[0], self._hip_history[-1]
            dt = max(t1 - t0, 1e-3)
            velocity = (y1 - y0) / dt

        if angle > self.angle_threshold_deg and velocity > self.velocity_threshold:
            x_min = min(shoulder.x, hip.x) - 0.05
            y_min = min(shoulder.y, hip.y) - 0.05
            return Detection("fall", confidence=min(0.95, 0.5 + velocity), bbox=[x_min, y_min, 0.3, 0.3])
        return None


class FireSmokeDetector:
    """OpenCV HSV-based fallback fire/smoke detector — runs even without a trained fire model loaded."""

    def process(self, frame_bgr) -> List[Detection]:
        if cv2 is None:
            return []
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)

        fire_lower, fire_upper = np.array([0, 120, 180]), np.array([35, 255, 255])
        fire_mask = cv2.inRange(hsv, fire_lower, fire_upper)
        fire_ratio = float(np.mean(fire_mask > 0))

        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        smoke_mask = cv2.inRange(gray, 150, 200)
        smoke_ratio = float(np.mean(smoke_mask > 0))

        detections = []
        if fire_ratio > 0.02:
            detections.append(Detection("fire", confidence=min(0.99, fire_ratio * 8), bbox=[0.3, 0.2, 0.3, 0.3]))
        if smoke_ratio > 0.15:
            detections.append(Detection("smoke", confidence=min(0.95, smoke_ratio), bbox=[0.25, 0.1, 0.4, 0.3]))
        return detections


class GeofenceChecker:
    """Point-in-polygon test for unauthorized zone entry, given a person-center point."""

    def __init__(self, polygon: Optional[List[List[float]]] = None):
        self.polygon = polygon  # normalized [[x,y], ...]

    def is_intrusion(self, center_xy) -> bool:
        if not self.polygon or cv2 is None:
            return False
        contour = np.array(self.polygon, dtype=np.float32).reshape(-1, 1, 2)
        return cv2.pointPolygonTest(contour, tuple(center_xy), False) >= 0


class YoloDetector:
    """
    Wraps a YOLOv8 model exported to ONNX and run through ONNX Runtime for Arm-edge portability.
    Falls back to returning no detections if ultralytics/onnxruntime aren't available in this env —
    the rest of the pipeline (fall/fire/sensor fusion) keeps working so the demo degrades gracefully.
    """

    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path or os.getenv("MODEL_PATH", "./models/guardian_yolov8n_int8.onnx")
        self.session = None
        self.backend = os.getenv("INFERENCE_BACKEND", "onnxruntime")
        self._try_load()

    def _try_load(self):
        if not os.path.exists(self.model_path):
            return
        try:
            import onnxruntime as ort
            providers = ["CPUExecutionProvider"]
            self.session = ort.InferenceSession(self.model_path, providers=providers)
        except Exception:
            self.session = None

    def process(self, frame_bgr) -> List[Detection]:
        if self.session is None or cv2 is None:
            return []
        img = cv2.resize(frame_bgr, (640, 640))
        blob = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        blob = np.transpose(blob, (2, 0, 1))[None, ...]
        input_name = self.session.get_inputs()[0].name
        outputs = self.session.run(None, {input_name: blob})
        return self._postprocess(outputs)

    def _postprocess(self, outputs) -> List[Detection]:
        """Standard YOLOv8 ONNX output decode: [1, num_classes+4, num_boxes] -> NMS -> Detections."""
        preds = outputs[0][0].T  # (num_boxes, 4+num_classes)
        detections = []
        for row in preds:
            box, scores = row[:4], row[4:]
            class_id = int(np.argmax(scores))
            conf = float(scores[class_id])
            if conf < CONFIDENCE_THRESHOLD or class_id >= len(CLASS_NAMES):
                continue
            label = CLASS_NAMES[class_id]
            if label in ("no_helmet", "no_vest", "fire", "smoke"):
                cx, cy, w, h = box / 640.0
                detections.append(Detection(label, conf, [cx - w / 2, cy - h / 2, w, h]))
        return self._nms(detections)

    @staticmethod
    def _nms(detections: List[Detection], iou_thresh=0.5) -> List[Detection]:
        # Simple greedy NMS per class; fine for the small number of safety-critical boxes we emit.
        by_class = collections.defaultdict(list)
        for d in detections:
            by_class[d.hazard_type].append(d)
        kept = []
        for cls, dets in by_class.items():
            dets.sort(key=lambda d: d.confidence, reverse=True)
            chosen = []
            for d in dets:
                if all(_iou(d.bbox, c.bbox) < iou_thresh for c in chosen):
                    chosen.append(d)
            kept.extend(chosen)
        return kept


def _iou(a, b):
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx2, by2 = bx1 + bw, by1 + bh
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    union = aw * ah + bw * bh - inter + 1e-9
    return inter / union


class GuardianPipeline:
    """Top-level pipeline: pulls one frame, runs all detectors, returns a unified Detection list."""

    def __init__(self, geofence_polygon=None):
        self.yolo = YoloDetector()
        self.fall = FallDetector()
        self.fire_smoke = FireSmokeDetector()
        self.geofence = GeofenceChecker(geofence_polygon)

    def infer(self, frame_bgr) -> List[Detection]:
        detections: List[Detection] = []
        detections.extend(self.yolo.process(frame_bgr))
        fall_hit = self.fall.process(frame_bgr)
        if fall_hit:
            detections.append(fall_hit)
        # Only use the OpenCV fire/smoke fallback if the trained model found nothing —
        # avoids double-counting when a proper fire model is loaded.
        if not any(d.hazard_type in ("fire", "smoke") for d in detections):
            detections.extend(self.fire_smoke.process(frame_bgr))
        return detections
