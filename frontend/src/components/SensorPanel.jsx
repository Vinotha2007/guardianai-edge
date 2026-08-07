import React from "react";
import { Thermometer, Wind, Waves, Activity, MapPin, ShieldAlert } from "lucide-react";

function Row({ icon: Icon, label, value, unit, danger }) {
  return (
    <div className="flex items-center justify-between py-1.5 border-b border-dashed border-line last:border-0">
      <div className="flex items-center gap-2 text-slate-400 text-xs">
        <Icon size={13} /> {label}
      </div>
      <div className={`font-mono text-sm font-semibold ${danger ? "text-hazard" : "text-white"}`}>
        {value ?? "—"}{value !== undefined ? unit : ""}
      </div>
    </div>
  );
}

export default function SensorPanel({ sensors, risk, actuators }) {
  const level = risk?.level || "nominal";
  const color = level === "critical" ? "text-hazard" : level === "elevated" ? "text-amber" : "text-safe";

  return (
    <div className="bg-panel border border-line rounded-lg p-3">
      <div className="flex items-center gap-2 mb-2 font-mono text-[11px] tracking-widest text-slate-400 uppercase">
        <ShieldAlert size={14} className="text-amber" /> Risk &amp; Sensors
      </div>
      <div className="text-center mb-3">
        <div className={`font-display font-bold text-4xl ${color}`}>{Math.round(risk?.score || 0)}</div>
        <div className="font-mono text-[10px] text-slate-500 tracking-widest">{level.toUpperCase()} RISK</div>
      </div>
      <Row icon={Thermometer} label="Zone Temp" value={sensors.temperature} unit="°C" danger={sensors.temperature > 60} />
      <Row icon={Wind} label="Gas (CO)" value={sensors.gas} unit=" ppm" danger={sensors.gas > 150} />
      <Row icon={Waves} label="Machine Vibration" value={sensors.vibration} unit=" g" danger={sensors.vibration > 3} />
      <Row icon={Activity} label="Worker IMU Tilt" value={sensors.imu_tilt} unit="°" danger={sensors.imu_tilt > 12} />
      <Row icon={MapPin} label="GPS Drift" value={sensors.gps_drift} unit=" m" danger={false} />

      <div className="mt-3 pt-2 border-t border-line grid grid-cols-3 gap-2 text-center">
        {[
          ["alarm", "Alarm"],
          ["machine_shutdown", "E-Stop"],
          ["evacuation_broadcast", "Evac"],
        ].map(([key, label]) => (
          <div key={key} className={`rounded p-2 font-mono text-[10px] ${actuators[key] ? "bg-hazard/20 text-hazard" : "bg-panel2 text-slate-500"}`}>
            {label}<br />{actuators[key] ? "ACTIVE" : "STANDBY"}
          </div>
        ))}
      </div>
    </div>
  );
}
