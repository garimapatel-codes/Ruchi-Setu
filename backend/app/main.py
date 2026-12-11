"""FastAPI entry point. Owner: WhatsApp & backend.

Run from backend/:  uvicorn app.main:app --reload
"""

import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from app.api import auth, fssai, orders, products, public, stock
from app.api.sellers import router as sellers_router
from app.db import init_db

load_dotenv()

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Ruchi-Setu")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sellers_router)
app.include_router(auth.router)
# Website API (products, stock, orders, FSSAI) and the public QR batch page
for _module in (products, stock, orders, fssai, public):
    app.include_router(_module.router)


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
