from fastapi import WebSocket
from typing import Any

class ConnectionManager:
    def __init__(self):
        # Maps organization_id (string representation of UUID) -> list of active WebSockets
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, org_id: str):
        await websocket.accept()
        if org_id not in self.active_connections:
            self.active_connections[org_id] = []
        self.active_connections[org_id].append(websocket)

    def disconnect(self, websocket: WebSocket, org_id: str):
        if org_id in self.active_connections:
            if websocket in self.active_connections[org_id]:
                self.active_connections[org_id].remove(websocket)
            if not self.active_connections[org_id]:
                del self.active_connections[org_id]

    async def broadcast_to_org(self, org_id: str, message: dict[str, Any]):
        """
        Broadcast a message to all active WebSocket connections of a specific organization.
        """
        if org_id in self.active_connections:
            # We iterate over a copy of the list to allow safe removal if a connection is dead
            for connection in list(self.active_connections[org_id]):
                try:
                    await connection.send_json(message)
                except Exception:
                    # If sending fails, connection might be broken: clean it up
                    self.disconnect(connection, org_id)

# Global connection manager instance
manager = ConnectionManager()
