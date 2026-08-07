import React, { useEffect, useRef, useState, useCallback } from "react";
import LiveVideoFeed from "./components/LiveVideoFeed.jsx";
import AlertPanel from "./components/AlertPanel.jsx";
import IncidentLog from "./components/IncidentLog.jsx";
import AnalyticsCharts from "./components/AnalyticsCharts.jsx";
import SensorPanel from "./components/SensorPanel.jsx";
import SystemStatus from "./components/SystemStatus.jsx";
import { ShieldAlert, Bell, BellOff } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";
const WS_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000/ws";

export default function App() {
  const [connected, setConnected] = useState(false);
  const [muted, setMuted] = useState(false);
  const [sensors, setSensors] = useState({});
  const [risk, setRisk] = useState({ score: 0, level: "nominal" });
  const [actuators, setActuators] = useState({ alarm: false, machine_shutdown: false, evacuation_broadcast: false });
  const [alerts, setAlerts] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const wsRef = useRef(null);

  const speak = useCallback((text) => {
    if (muted || !("speechSynthesis" in window)) return;
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = 1.02;
    window.speechSynthesis.speak(utter);
  }, [muted]);

  // WebSocket: live telemetry + alerts pushed from the FastAPI backend
  useEffect(() => {
    function connect() {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;
      ws.onopen = () => setConnected(true);
      ws.onclose = () => { setConnected(false); setTimeout(connect, 2000); };
      ws.onerror = () => ws.close();
      ws.onmessage = (evt) => {
        const msg = JSON.parse(evt.data);
        if (msg.type === "telemetry") {
          setSensors(msg.sensors || {});
          setRisk({ score: msg.risk_score, level: msg.risk_level });
          setActuators(msg.actuators || {});
        } else if (msg.type === "alert") {
          setAlerts((prev) => [{ ...msg, id: Date.now() + Math.random() }, ...prev].slice(0, 30));
          speak(msg.message);
          fetchIncidents();
        } else if (msg.type === "actuator_update") {
          setActuators(msg.state);
        }
      };
    }
    connect();
    return () => wsRef.current?.close();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const fetchIncidents = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/incidents/?limit=50`);
      setIncidents(await res.json());
    } catch { /* backend not up yet — dashboard still renders */ }
  }, []);

  const fetchAnalytics = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/api/analytics/summary`);
      setAnalytics(await res.json());
    } catch { /* noop */ }
  }, []);

  useEffect(() => {
    fetchIncidents();
    fetchAnalytics();
    const id = setInterval(fetchAnalytics, 8000);
    return () => clearInterval(id);
  }, [fetchIncidents, fetchAnalytics]);

  return (
    <div className="min-h-screen bg-bg text-[15px]">
      <header className="flex items-center justify-between px-5 py-3 border-b border-line">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-amber to-orange-700 flex items-center justify-center">
            <ShieldAlert size={19} className="text-bg" />
          </div>
          <div>
            <div className="font-display font-bold text-xl tracking-wide">
              GUARDIAN<span className="text-amber">AI</span> EDGE
            </div>
            <div className="font-mono text-[10px] text-slate-400 tracking-widest">
              AUTONOMOUS INDUSTRIAL SAFETY &amp; EMERGENCY RESPONSE
            </div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 bg-panel border border-line rounded-full px-3 py-1.5 font-mono text-xs">
            <span className={`w-2 h-2 rounded-full ${connected ? "bg-safe animate-pulse-soft" : "bg-hazard"}`} />
            {connected ? "LIVE — CONNECTED TO EDGE NODE" : "RECONNECTING…"}
          </div>
          <button
            onClick={() => setMuted((m) => !m)}
            className="bg-panel border border-line rounded-full p-2"
            title="Toggle voice alerts"
          >
            {muted ? <BellOff size={14} /> : <Bell size={14} />}
          </button>
        </div>
      </header>

      <main className="grid grid-cols-1 lg:grid-cols-3 gap-4 p-4">
        <section className="lg:col-span-2 flex flex-col gap-4">
          <LiveVideoFeed apiBase={API_BASE} riskLevel={risk.level} />
          <AnalyticsCharts analytics={analytics} />
          <IncidentLog incidents={incidents} />
        </section>
        <section className="flex flex-col gap-4">
          <SensorPanel sensors={sensors} risk={risk} actuators={actuators} />
          <AlertPanel alerts={alerts} />
          <SystemStatus apiBase={API_BASE} connected={connected} />
        </section>
      </main>
    </div>
  );
}
