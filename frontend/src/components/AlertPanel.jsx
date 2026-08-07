import React from "react";
import { Siren } from "lucide-react";

const SEV_COLOR = { critical: "bg-hazard", high: "bg-amber", medium: "bg-info", low: "bg-slate-500" };

export default function AlertPanel({ alerts }) {
  return (
    <div className="bg-panel border border-line rounded-lg p-3">
      <div className="flex items-center gap-2 mb-2 font-mono text-[11px] tracking-widest text-slate-400 uppercase">
        <Siren size={14} className="text-amber" /> Live Alerts
      </div>
      <div className="flex flex-col gap-2 max-h-48 overflow-y-auto">
        {alerts.length === 0 && <div className="text-slate-500 text-sm">No active alerts.</div>}
        {alerts.map((a) => (
          <div key={a.id} className="flex items-start gap-2 bg-panel2 border border-line rounded p-2">
            <span className={`w-2 h-2 mt-1.5 rounded-full ${SEV_COLOR[a.severity] || "bg-info"} animate-pulse-soft`} />
            <div className="min-w-0">
              <div className="text-sm truncate">{a.message}</div>
              <div className="font-mono text-[10px] text-slate-500">{new Date(a.timestamp).toLocaleTimeString()}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
