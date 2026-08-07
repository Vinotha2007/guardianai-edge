import React from "react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { Gauge } from "lucide-react";

export default function AnalyticsCharts({ analytics }) {
  const data = analytics
    ? Object.entries(analytics.by_hazard_type).map(([name, count]) => ({ name: name.replace("_", " "), count }))
    : [];

  return (
    <div className="bg-panel border border-line rounded-lg p-3">
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2 font-mono text-[11px] tracking-widest text-slate-400 uppercase">
          <Gauge size={14} className="text-amber" /> Incidents by Hazard Type
        </div>
        {analytics && (
          <span className="font-mono text-[10px] text-slate-500">
            {analytics.total_incidents} total · {analytics.open_incidents} open · avg risk {analytics.avg_risk_score}
          </span>
        )}
      </div>
      {data.length > 0 ? (
        <ResponsiveContainer width="100%" height={160}>
          <BarChart data={data}>
            <CartesianGrid stroke="#232B32" strokeDasharray="3 3" />
            <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#8A97A3" }} axisLine={{ stroke: "#232B32" }} />
            <YAxis tick={{ fontSize: 10, fill: "#8A97A3" }} axisLine={{ stroke: "#232B32" }} allowDecimals={false} />
            <Tooltip contentStyle={{ background: "#171D23", border: "1px solid #232B32", fontSize: 12 }} />
            <Bar dataKey="count" fill="#F5A623" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      ) : (
        <div className="h-40 flex items-center justify-center text-slate-500 text-sm">
          No incident data yet — analytics populate as hazards are detected.
        </div>
      )}
    </div>
  );
}
