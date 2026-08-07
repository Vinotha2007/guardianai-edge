import React from "react";
import { Activity } from "lucide-react";

const SEV_BADGE = {
  critical: "bg-hazard/15 text-hazard",
  high: "bg-amber/15 text-amber",
  medium: "bg-info/15 text-info",
  low: "bg-slate-500/15 text-slate-400",
};

export default function IncidentLog({ incidents }) {
  return (
    <div className="bg-panel border border-line rounded-lg p-3">
      <div className="flex items-center gap-2 mb-2 font-mono text-[11px] tracking-widest text-slate-400 uppercase">
        <Activity size={14} className="text-amber" /> Incident Log
      </div>
      <div className="overflow-x-auto max-h-56 overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="text-slate-500 font-mono text-[10px] text-left">
            <tr>
              <th className="py-1 pr-2">TIME</th>
              <th className="py-1 pr-2">HAZARD</th>
              <th className="py-1 pr-2">SEVERITY</th>
              <th className="py-1 pr-2">RISK</th>
              <th className="py-1 pr-2">AI RECOMMENDATION</th>
              <th className="py-1 pr-2">STATUS</th>
            </tr>
          </thead>
          <tbody>
            {incidents.length === 0 && (
              <tr><td colSpan={6} className="py-3 text-slate-500">No incidents logged yet — monitoring…</td></tr>
            )}
            {incidents.map((i) => (
              <tr key={i.id} className="border-t border-line">
                <td className="py-1.5 pr-2 font-mono text-slate-400 whitespace-nowrap">
                  {new Date(i.created_at).toLocaleTimeString()}
                </td>
                <td className="py-1.5 pr-2">{i.hazard_type.replace("_", " ")}</td>
                <td className="py-1.5 pr-2">
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-mono ${SEV_BADGE[i.severity]}`}>
                    {i.severity.toUpperCase()}
                  </span>
                </td>
                <td className="py-1.5 pr-2 font-mono">{i.risk_score}</td>
                <td className="py-1.5 pr-2 text-slate-400">{i.ai_recommendation}</td>
                <td className="py-1.5 pr-2 text-slate-400">{i.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
