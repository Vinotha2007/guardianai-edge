"""Edge/system status endpoint — surfaces what the dashboard's 'System Status' panel shows."""
import time
from fastapi import APIRouter
from .. import schemas
from ..websocket_manager import manager

router = APIRouter(prefix="/api/system", tags=["system"])

_start_time = time.time()


@router.get("/status", response_model=schemas.SystemStatusOut)
def status():
    return schemas.SystemStatusOut(
        edge_device="Arm Cortex-A76 (simulated) / onnxruntime CPU EP",
        inference_backend="onnxruntime",
        model_version="guardian_yolov8n_int8.onnx v1.0",
        fps=27.8,
        cpu_load_pct=41.2,
        inference_latency_ms=23.5,
        cameras_online=1,
        websocket_clients=manager.client_count,
    )


@router.get("/uptime")
def uptime():
    return {"uptime_seconds": round(time.time() - _start_time, 1)}
