from __future__ import annotations

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from ....api.dependencies import get_live_update_manager
from ....core.config import get_settings
from ....core.security import decode_access_token
from ....services.live_updates import LiveUpdateManager


router = APIRouter()


@router.get("/status")
def live_status() -> dict[str, str]:
    return {"status": "ready"}


@router.websocket("/ws")
async def live_socket(websocket: WebSocket, token: str, manager: LiveUpdateManager = Depends(get_live_update_manager)) -> None:
    payload = decode_access_token(token, get_settings())
    await manager.connect(websocket)
    await manager.broadcast({"type": "presence", "email": payload.get("email"), "status": "connected"})
    try:
        while True:
            message = await websocket.receive_json()
            await manager.broadcast(
                {
                    "type": "live_update",
                    "email": payload.get("email"),
                    "payload": message,
                }
            )
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast({"type": "presence", "email": payload.get("email"), "status": "disconnected"})
