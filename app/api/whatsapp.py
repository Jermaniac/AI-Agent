import os
import logging

from fastapi import APIRouter, HTTPException, Request

from app.services.whatsapp_service import WhatsAppService

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/webhook",
    tags=["WhatsApp"],
)

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

service = WhatsAppService()


@router.get("")
def verify(request: Request):

    params = request.query_params

    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if (
        mode == "subscribe"
        and token == VERIFY_TOKEN
        and challenge
    ):
        return int(challenge)

    raise HTTPException(status_code=403, detail="Invalid verification token")


@router.post("")
async def webhook(request: Request):

    body = await request.json()

    try:
        service.process_webhook(body)
    except Exception:
        logger.exception("Error processing webhook")

    return {"ok": True}
