"""
websocket_manager.py — Hub for real-time push to the dashboard: video-derived detection events,
sensor readings, actuator state changes, and incident/alert notifications all flow through here.

One connection per dashboard client; broadcast() fans out to all of them. This is intentionally a
thin in-memory hub (fine for a single edge node); for a multi-site deployment, back it with Redis
pub/sub instead (see docs/DEPLOYMENT.md).
"""
import json
import asyncio
from typing import List
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []
        self.lock = asyncio.Lock()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        async with self.lock:
            self.active.append(ws)

    async def disconnect(self, ws: WebSocket):
        async with self.lock:
            if ws in self.active:
                self.active.remove(ws)

    async def broadcast(self, payload: dict):
        message = json.dumps(payload, default=str)
        dead = []
        for ws in list(self.active):
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            await self.disconnect(ws)

    @property
    def client_count(self) -> int:
        return len(self.active)


manager = ConnectionManager()


def sync_broadcast(payload: dict):
    """Bridge for sync code (e.g. ActuatorController) to push onto the async broadcast loop."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(manager.broadcast(payload))
        else:
            loop.run_until_complete(manager.broadcast(payload))
    except RuntimeError:
        pass
