from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security.jwt import decode_access_token
from app.db.session import SessionLocal
from app.api.dependencies import get_current_organization, get_current_user
from app.db.session import get_db
from app.models.organization import Organization
from app.models.user import User


router = APIRouter(prefix="/api/v1/realtime", tags=["realtime"])


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: dict[int, set[WebSocket]] = {}
        self.presence: dict[int, str] = {}

    async def connect(self, user_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections.setdefault(user_id, set()).add(websocket)
        self.presence[user_id] = "online"

    def disconnect(self, user_id: int, websocket: WebSocket) -> None:
        sockets = self.connections.get(user_id)
        if sockets is not None:
            sockets.discard(websocket)
            if not sockets:
                self.connections.pop(user_id, None)
                self.presence.pop(user_id, None)

    async def broadcast(self, event: dict) -> None:
        for sockets in list(self.connections.values()):
            for websocket in list(sockets):
                try:
                    await websocket.send_json(event)
                except Exception:
                    continue


manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_events(websocket: WebSocket, token: str):
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (ValueError, KeyError, TypeError):
        await websocket.close(code=1008)
        return
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
        if user is None:
            await websocket.close(code=1008)
            return
        await manager.connect(user_id, websocket)
        try:
            await websocket.send_json({"type": "presence", "user_id": user_id, "status": "online"})
            while True:
                message = await websocket.receive_json()
                if message.get("type") == "presence":
                    status = message.get("status")
                    if status in {"online", "away", "busy", "offline"}:
                        manager.presence[user_id] = status
                        await manager.broadcast({"type": "presence", "user_id": user_id, "status": status})
        except WebSocketDisconnect:
            pass
        finally:
            manager.disconnect(user_id, websocket)


@router.get("/presence")
def presence(
    current_user: User = Depends(get_current_user),
    org: Organization = Depends(get_current_organization),
    db: Session = Depends(get_db),
):
    org_user_ids = set(db.scalars(
        select(User.id).where(
            User.organization_id == org.id,
            User.is_active.is_(True),
        )
    ).all())
    return [
        {"user_id": user_id, "status": status}
        for user_id, status in sorted(manager.presence.items())
        if user_id in org_user_ids
    ]
