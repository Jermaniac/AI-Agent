import logging
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.integrations.whatsapp_client import WhatsAppClient
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)

class WhatsAppService:

    def __init__(
        self,
        ai_service: AIService | None = None,
    ):
        self.client = WhatsAppClient()
        self.ai_service = ai_service or AIService()

    def process_webhook(self, body):

        message = self._get_message(body)
        if not message or message["type"] != "text":
            return

        phone_number_id = self._get_phone_number_id(body)
        if not phone_number_id:
            logger.warning("Phone number ID not found in webhook body")
            return

        client_phone = message["from"]
        text = message["text"]["body"]

        message_datetime = self._parse_timestamp(message)

        reply = self._generate_reply(phone_number_id, text, message_datetime)

        self._send_reply(phone_number_id, client_phone, reply)

    def _get_message(self, body):

            try:
                value = body["entry"][0]["changes"][0]["value"]

                if "messages" not in value:
                    return

                return value["messages"][0]

            except (KeyError, IndexError):
                return

    def _get_phone_number_id(self, body: dict) -> str | None:
        try:
            return (
                body["entry"][0]
                    ["changes"][0]
                    ["value"]["metadata"]["phone_number_id"]
            )
        except (KeyError, IndexError, TypeError):
            return None

    def _parse_timestamp(self, message):

        timestamp = message.get("timestamp")

        if not timestamp:
            return None

        try:
            return datetime.fromtimestamp(
                int(timestamp),
                tz=UTC,
            ).astimezone(ZoneInfo("Europe/Madrid"))

        except (ValueError, OSError):
            logger.exception("Invalid WhatsApp timestamp")
            return None

    def _generate_reply(self, phone_number_id, text, message_datetime):

        try:
            return self.ai_service.ask(phone_number_id, text, message_datetime)

        except Exception:
            logger.exception("AI reply failed for %s", phone_number_id)
            return "Lo siento, no pude procesar tu mensaje en este momento."

    def _send_reply(self, phone_number_id, client_phone, reply):

        # TODO: DEBUG ONLY
        print("Replying with: ", reply)

        try:
            self.client.send_message(phone_number_id, client_phone, reply)

        except Exception:
            logger.exception("WhatsApp send failed for phone id: %s", phone_number_id)
