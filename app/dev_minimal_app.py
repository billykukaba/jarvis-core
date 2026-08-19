"""Serveur Jarvis minimal pour tests locaux (UI FUNET).

Ne remplace pas le cerveau complet — uniquement santé + tour basique.
Lancer :
  uvicorn app.dev_minimal_app:app --host 0.0.0.0 --port 8000 --reload
"""

from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="JARVIS Core — minimal local", version="0.0-dev")


class TurnRequest(BaseModel):
    text: str = ""
    user_id: str | None = None
    locale: str | None = "fr"


class TurnResponse(BaseModel):
    success: bool = True
    message: str
    action: str = "conversation"
    payload: dict = Field(default_factory=dict)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "mode": "minimal"}


@app.get("/")
def root() -> dict:
    return {"service": "jarvis_core", "mode": "minimal"}


@app.post("/v1/jarvis/turn")
def turn(body: TurnRequest) -> TurnResponse:
    text = body.text.strip()
    if not text:
        return TurnResponse(
            message="Bonjour, je suis Jarvis. Comment puis-je vous aider ?",
        )
    return TurnResponse(
        message=f"Jarvis (mode local minimal) : j’ai bien reçu « {text} ».",
        payload={"mode": "minimal"},
    )


@app.get("/v1/jarvis/contract")
def contract() -> dict:
    return {
        "version": "minimal",
        "endpoints": ["/health", "/v1/jarvis/turn"],
    }
