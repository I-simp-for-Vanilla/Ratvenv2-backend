import json
import os

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Literal

from ..database import get_connection

from ..LLM.assistant import create_payload
from ..LLM.skills import loadSkill, getSkills

router = APIRouter(prefix="/assistant", tags=["assistant"])

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatIn(BaseModel):
    messages: list[Message]
    skill: list[str] = []
    sources: list[str] = []  # "table:ecole.clients", "file:nettoyage.sql"


def line(**data) -> str:
    return json.dumps(data, ensure_ascii=False) + "\n"

@router.get("/skill/{skillName}")
def testLoadSkill(skillName: str):
    return loadSkill(skillName)

@router.get("/skill")
def tesGetSkills(conn=Depends(get_connection)):
    return getSkills(conn)

@router.post("/payload")
def getPayload(body: ChatIn):
    return create_payload(body)

@router.post("/test")
async def chat(body: ChatIn):
    #print(body)
    payload = create_payload(body)
    print(payload)
    return payload

@router.post("/chat")
async def chat(body: ChatIn):
    print("Body :\n")
    print(body)
    payload = create_payload(body)
    print("\n\n\n")
    print("Payload :\n")
    print(payload)

    async def stream():
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(None, connect=5)) as client:
                async with client.stream("POST", f"{OLLAMA_URL}/api/chat", json=payload) as r:
                    if r.status_code != 200:
                        yield line(error=f"Ollama a répondu {r.status_code} : {(await r.aread()).decode()[:200]}")
                        return
                    async for raw in r.aiter_lines():
                        if not raw:
                            continue
                        data = json.loads(raw)
                        if data.get("error"):
                            yield line(error=data["error"])
                            return
                        if chunk := data.get("message", {}).get("content"):
                            yield line(delta=chunk)
                        if data.get("done"):
                            return
        except httpx.ConnectError:
            yield line(error="Ollama est injoignable (« ollama serve » est-il lancé ?).")

    # Les erreurs en cours de flux ne peuvent plus changer le code HTTP : elles passent dans le flux.
    return StreamingResponse(stream(), media_type="application/x-ndjson", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})