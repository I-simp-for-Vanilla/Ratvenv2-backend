
import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..services import terminal

router = APIRouter(prefix="/terminal", tags=["terminal"])

@router.websocket("")
async def executeTerminal(ws: WebSocket):
    await ws.accept()
    session = terminal.TerminalSession()
    session.start()

    # Sortie du shell -> navigateur
    async def pump_output() -> None:
        try:
            async for data in session.output():
                await ws.send_bytes(data)
            await ws.close()  # le shell s'est terminé
        except Exception:
            pass

    pump = asyncio.create_task(pump_output())

    try:
        # Entrées du navigateur -> shell
        while True:
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                msg = None
            if not isinstance(msg, dict):
                # Texte brut (ex. "l", "\r", "123") : touches envoyées telles quelles
                session.write(raw)
            elif msg.get("type") == "input":
                session.write(msg["data"])
            elif msg.get("type") == "resize":
                session.resize(msg["rows"], msg["cols"])
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        pump.cancel()
        session.close()