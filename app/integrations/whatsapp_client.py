import os
import logging

import requests

logger = logging.getLogger(__name__)

class WhatsAppClient:

    def __init__(self):

        self.base_url = os.getenv("WHATSAPP_BASE_URL")
        if not self.base_url:
            raise ValueError("WHATSAPP_BASE_URL is not configured")

        self.token = os.getenv("WHATSAPP_TOKEN")
        if not self.token:
            raise ValueError("WHATSAPP_TOKEN is not configured")

    def send_message(self, phone_number_id: str, client_phone: str, message: str) -> dict:

        try:
            url = f"{self.base_url}/{phone_number_id}/messages"
            
            headers = {
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "messaging_product": "whatsapp",
                "to": client_phone,
                "type": "text",
                "text": {
                    "body": message
                    }
            }
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=15
            )
            response.raise_for_status()
            return response.json()

        except requests.RequestException:
            logger.exception("Failed to send WhatsApp message to %s", phone_number_id)
            raise
