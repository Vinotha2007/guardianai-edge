import React from "react";
import { Radio } from "lucide-react";

/**
 * Displays the MJPEG/streamed inference feed from the backend, or falls back to a placeholder
 * while the backend camera isn't attached. In production, point `src` at a backend endpoint that
 * streams annotated frames (e.g. an MJPEG generator wrapping GuardianPipeline output).
 */
export default function LiveVideoFeed({ apiBase, riskLevel }) {
  const border =
    riskLevel === "critical" ? "border-hazard" : riskLevel === "elevated" ? "border-amber" : "border-line";

  return (
    <div className={`bg-panel border ${border} rounded-lg p-3 transition-colors`}>
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 font-mono text-[11px] tracking-widest text-slate-400 uppercase">
          <Radio size={14} className="text-amber" /> Camera 01 · Live Inference Feed
        </div>
        <span className="font-mono text-[10px] text-slate-500">YOLOv8n-INT8 · ONNX Runtime</span>
      </div>
      <div className="relative aspect-video rounded overflow-hidden bg-black flex items-center justify-center">
        {/* Replace with: <img src={`${apiBase}/api/stream/annotated`} className="w-full h-full object-cover" /> */}
        <img
          src={`${apiBase}/api/stream/annotated`}
          alt="live annotated feed"
          className="w-full h-full object-cover"
          onError={(e) => { e.target.style.display = "none"; }}
        />
        <div className="absolute inset-0 flex items-center justify-center text-slate-600 font-mono text-xs pointer-events-none">
          Waiting for camera stream — connect a webcam/RTSP source or run in demo mode
        </div>
      </div>
    </div>
  );
}
