import React, { useEffect, useState } from "react";
import { Cpu, Radio, Gauge } from "lucide-react";

export default function SystemStatus({ apiBase, connected }) {
  const [status, setStatus] = useState(null);

  useEffect(() => {
    let mounted = true;
    async function poll() {
      try {
        const res = await fetch(`${apiBase}/api/system/status`);
        const data = await res.json();
        if (mounted) setStatus(data);
      } catch { /* backend offline — show last known / placeholder */ }
    }
    poll();
    const id = setInterval(poll, 5000);
    return () => { mounted = false; clearInterval(id); };
  }, [apiBase]);

  return (
    <div className="bg-panel border border-line rounded-lg p-3">
      <div className="flex items-center gap-2 mb-2 font-mono text-[11px] tracking-widest text-slate-400 uppercase">
        <Cpu size={14} className="text-amber" /> Edge Device Status
      </div>
      <div className="space-y-1.5 text-xs">
        <div className="flex justify-between"><span className="text-slate-400">Device</span><span className="font-mono">{status?.edge_device || "—"}</span></div>
        <div className="flex justify-between"><span className="text-slate-400">Inference Backend</span><span className="font-mono">{status?.inference_backend || "—"}</span></div>
        <div className="flex justify-between"><span className="text-slate-400">Model</span><span className="font-mono">{status?.model_version || "—"}</span></div>
        <div className="flex justify-between"><span className="text-slate-400">FPS</span><span className="font-mono">{status?.fps ?? "—"}</span></div>
        <div className="flex justify-between"><span className="text-slate-400">CPU Load</span><span className="font-mono">{status?.cpu_load_pct ?? "—"}%</span></div>
        <div className="flex justify-between"><span className="text-slate-400">Latency</span><span className="font-mono">{status?.inference_latency_ms ?? "—"} ms</span></div>
        <div className="flex justify-between"><span className="text-slate-400">Dashboard clients</span><span className="font-mono">{status?.websocket_clients ?? 0}</span></div>
        <div className="flex justify-between items-center pt-1 border-t border-line">
          <span className="text-slate-400 flex items-center gap-1"><Radio size={11} /> Uplink</span>
          <span className={`font-mono ${connected ? "text-safe" : "text-hazard"}`}>{connected ? "CONNECTED" : "OFFLINE"}</span>
        </div>
      </div>
    </div>
  );
}
