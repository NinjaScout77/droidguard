"""WebSocket endpoints for real-time scan updates and decision events."""

import asyncio
from typing import Dict, Set
from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db
from ..core.events import EventEmitter


router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""

    def __init__(self):
        """Initialize connection manager."""
        self.active_connections: Dict[UUID, Set[WebSocket]] = {}
        self.event_emitter: EventEmitter = None

    def set_event_emitter(self, emitter: EventEmitter):
        """Set event emitter for broadcasting.

        Args:
            emitter: Event emitter instance
        """
        self.event_emitter = emitter

    async def connect(self, websocket: WebSocket, scan_id: UUID):
        """Accept WebSocket connection and subscribe to scan events.

        Args:
            websocket: WebSocket connection
            scan_id: Scan to subscribe to
        """
        await websocket.accept()

        if scan_id not in self.active_connections:
            self.active_connections[scan_id] = set()

        self.active_connections[scan_id].add(websocket)

        # Send connection confirmation
        await websocket.send_json({
            "type": "connected",
            "scan_id": str(scan_id),
            "message": f"✅ Connected to scan {scan_id}"
        })

    def disconnect(self, websocket: WebSocket, scan_id: UUID):
        """Remove WebSocket connection.

        Args:
            websocket: WebSocket connection
            scan_id: Scan identifier
        """
        if scan_id in self.active_connections:
            self.active_connections[scan_id].discard(websocket)

            if not self.active_connections[scan_id]:
                del self.active_connections[scan_id]

    async def broadcast_to_scan(self, scan_id: UUID, message: dict):
        """Broadcast message to all connections for a scan.

        Args:
            scan_id: Scan identifier
            message: Message to broadcast
        """
        if scan_id not in self.active_connections:
            return

        # Send to all active connections for this scan
        dead_connections = set()

        for connection in self.active_connections[scan_id]:
            try:
                await connection.send_json(message)
            except Exception:
                dead_connections.add(connection)

        # Remove dead connections
        for connection in dead_connections:
            self.disconnect(connection, scan_id)

    async def broadcast_event(self, event_name: str, data: dict):
        """Broadcast event to relevant scan connections.

        Args:
            event_name: Event name
            data: Event data
        """
        # Extract scan_id from event data
        scan_id_str = data.get("scan_id")
        if not scan_id_str:
            return

        try:
            scan_id = UUID(scan_id_str)
        except ValueError:
            return

        # Broadcast to scan
        await self.broadcast_to_scan(scan_id, {
            "type": event_name,
            "data": data
        })


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/scans/{scan_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    scan_id: UUID
):
    """WebSocket endpoint for real-time scan updates.

    Provides real-time updates for:
    - Agent progress
    - Finding discoveries
    - Decision requests
    - Scan status changes

    Args:
        websocket: WebSocket connection
        scan_id: Scan identifier to subscribe to
    """
    await manager.connect(websocket, scan_id)

    try:
        # Keep connection alive and handle incoming messages
        while True:
            # Receive message from client
            data = await websocket.receive_json()

            message_type = data.get("type")

            if message_type == "ping":
                # Respond to ping
                await websocket.send_json({
                    "type": "pong",
                    "timestamp": data.get("timestamp")
                })

            elif message_type == "subscribe_events":
                # Subscribe to specific event types
                # (Could implement filtered subscriptions)
                await websocket.send_json({
                    "type": "subscribed",
                    "events": data.get("events", ["all"])
                })

            else:
                # Unknown message type
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown message type: {message_type}"
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket, scan_id)


@router.on_event("startup")
async def setup_event_broadcasting():
    """Set up event broadcasting on startup."""
    # This will be called when router is included in app
    pass


def initialize_websocket_events(event_emitter: EventEmitter):
    """Initialize WebSocket event broadcasting.

    Args:
        event_emitter: Event emitter instance
    """
    manager.set_event_emitter(event_emitter)

    # Register event listeners
    async def on_agent_progress(data: dict):
        """Broadcast agent progress events."""
        await manager.broadcast_event("agent_progress", data)

    async def on_finding_discovered(data: dict):
        """Broadcast finding discovery events with FULL DETAILS.

        This event is emitted immediately when a finding is discovered during testing.
        Contains complete finding details including evidence, exploitation info, and remediation.
        """
        await manager.broadcast_event("finding.discovered", data)

    async def on_user_decision_required(data: dict):
        """Broadcast decision request events."""
        await manager.broadcast_event("user_decision_required", data)

    async def on_decisions_submitted(data: dict):
        """Broadcast decision submission events."""
        await manager.broadcast_event("decisions_submitted", data)

    async def on_decision_timeout(data: dict):
        """Broadcast decision timeout events."""
        await manager.broadcast_event("decision_timeout", data)

    async def on_scan_completed(data: dict):
        """Broadcast scan completion events."""
        await manager.broadcast_event("scan_completed", data)

    async def on_agent_failed(data: dict):
        """Broadcast agent failure events."""
        await manager.broadcast_event("agent_failed", data)

    # Register all event listeners
    event_emitter.on("agent_progress", on_agent_progress)
    event_emitter.on("finding.discovered", on_finding_discovered)
    event_emitter.on("user_decision_required", on_user_decision_required)
    event_emitter.on("decisions_submitted", on_decisions_submitted)
    event_emitter.on("decision_timeout", on_decision_timeout)
    event_emitter.on("scan_completed", on_scan_completed)
    event_emitter.on("agent_failed", on_agent_failed)


def get_connection_manager() -> ConnectionManager:
    """Get global connection manager.

    Returns:
        ConnectionManager instance
    """
    return manager
