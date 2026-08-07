# Dataset Preparation & Model Training

## 1. Class taxonomy

| Class | Source strategy |
|---|---|
| `person` | COCO pretrained (transfer learning base) |
| `helmet` / `no_helmet` | Public PPE datasets (e.g. "Hard Hat Workers" / "Safety Helmet Detection" on Roboflow/Kaggle) + site-specific images |
| `vest` / `no_vest` | Public "Safety Vest Detection" datasets + site-specific images |
| `fire` / `smoke` | Public fire/smoke detection datasets (e.g. "Fire and Smoke Dataset" on Roboflow/Kaggle) |
| `machine` | Manually annotated frames of the target facility's equipment (for anomaly-region cropping, not classification) |
| `restricted_zone_marker` | Site-specific: floor markings / cones used to auto-calibrate the geofence polygon |

## 2. Recommended dataset mix

- 70% public/open datasets (fast bootstrap, broad generalization)
- 30% site-specific footage (lighting, camera angle, PPE color/style specific to the target factory)
  — this 30% is what actually determines real-world accuracy; public datasets alone tend to
  overfit to stock-photo lighting and clean backgrounds.

## 3. Annotation format

YOLO format (`.txt` per image, `class_id x_center y_center width height`, normalized 0–1).
Use **Roboflow**, **CVAT**, or **LabelImg** for annotation; export directly to YOLOv8 format.

```
dataset/
├── images/
│   ├── train/  val/  test/
├── labels/
│   ├── train/  val/  test/
└── data.yaml
```

`data.yaml`:
```yaml
train: images/train
val: images/val
test: images/test
nc: 9
names: ["person","helmet","no_helmet","vest","no_vest","fire","smoke","machine","restricted_zone_marker"]
```

## 4. Training recipe (Ultralytics YOLOv8n)

```bash
pip install ultralytics
yolo detect train \
  model=yolov8n.pt \
  data=dataset/data.yaml \
  epochs=120 \
  imgsz=640 \
  batch=16 \
  patience=25 \
  device=0            # or "cpu" if no GPU available
```

Augmentations that matter most for this domain: mosaic (default on), HSV jitter (simulate varied
factory lighting), and synthetic motion blur (workers rarely stand still) — tune via
`hyp.yaml` (`hsv_h`, `hsv_s`, `hsv_v`, `blur`).

## 5. Fall detection (no training needed)

Fall detection uses **MediaPipe Pose** (pretrained, no custom training) with a rule-based heuristic
on torso angle + hip vertical velocity — see `backend/app/ai/detector.py::FallDetector`. This keeps
the hackathon scope realistic: pose estimation is already extremely robust off-the-shelf; the
domain-specific value-add is the *rule*, not a new pose model.

## 6. Evaluation

```bash
yolo detect val model=runs/detect/train/weights/best.pt data=dataset/data.yaml
```

Track **mAP@0.5**, **mAP@0.5:0.95**, and per-class recall — for a safety system, **recall on
`no_helmet`, `fall`, and `fire` matters more than precision**: a false alarm costs a supervisor 10
seconds; a missed fall or fire costs far more. Bias the confidence threshold (`CONFIDENCE_THRESHOLD`
in `.env`) accordingly — err toward more sensitive detection for critical classes.

| Metric (illustrative target) | Value |
|---|---|
| mAP@0.5 (all classes) | ≥ 0.80 |
| Recall — `no_helmet` | ≥ 0.92 |
| Recall — `fire` | ≥ 0.95 |
| Recall — `fall` (heuristic) | ≥ 0.88 |
| Inference latency (Arm Cortex-A76, INT8 ONNX) | ≤ 30 ms/frame |

## 7. Export for edge inference

```bash
# ONNX (primary target — used by backend/app/ai/detector.py)
yolo export model=best.pt format=onnx opset=12 simplify=True

# Quantize to INT8 for Arm edge deployment
python -m onnxruntime.quantization.quantize \
  --input best.onnx --output guardian_yolov8n_int8.onnx --quant_format QDQ

# Alternate export targets
yolo export model=best.pt format=tflite int8=True     # TensorFlow Lite
# ExecuTorch: torch.export + executorch AOT compiler (see PyTorch ExecuTorch docs for the
# current export API — useful for ultra-low-power microcontroller-class targets)
```

Place the resulting file at `backend/models/guardian_yolov8n_int8.onnx` (or update `MODEL_PATH`
in `.env`).
