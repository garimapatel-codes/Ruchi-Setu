"""FastAPI entry point. Owner: WhatsApp & backend.

Run from backend/:  uvicorn app.main:app --reload
"""

import logging
import os

from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app.db import init_db

from app.api.sellers import router as sellers_router

from app.api import auth


logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Ruchi-Setu")

app.include_router(sellers_router)

app.include_router(auth.router)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/webhook", response_class=PlainTextResponse)
def verify_webhook(
    mode: str = Query(alias="hub.mode"),
    token: str = Query(alias="hub.verify_token"),
    challenge: str = Query(alias="hub.challenge"),
) -> str:
    """Meta calls this once when you register the webhook URL."""
    if mode == "subscribe" and token == os.getenv("WHATSAPP_VERIFY_TOKEN"):
        return challenge
    raise HTTPException(status_code=403)


@app.post("/webhook")
async def receive_webhook(request: Request) -> dict:
    """Meta posts every incoming message here. Always return 200 quickly."""
    from app.orchestrator import handle_message
    from app.whatsapp import parse_webhook, send

    payload = await request.json()
    for msg in parse_webhook(payload):
        for out in handle_message(msg):
            send(out)
    return {"ok": True}
