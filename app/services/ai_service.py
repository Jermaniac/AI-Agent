import logging
import os
from datetime import datetime

import requests

from app.services.context_builder import ContextBuilder, should_use_rag
from app.services.memory_service import MemoryService

logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 60

SUMMARY_SYSTEM_PROMPT = """
Eres el sistema de memoria de un asistente virtual.

Dispones de:

1. Un resumen de la conversación hasta este momento.
2. Los nuevos mensajes.

Tu tarea es producir un nuevo resumen completo que sustituya al anterior.

No expliques qué ha cambiado.
No menciones que existe un resumen anterior.
No escribas frases como:
- "El resumen actualizado es..."
- "La información anterior sigue siendo válida..."
- "Se ha añadido..."
- "Nuevo resumen..."

Simplemente devuelve el estado actual de la conversación.

Sé breve y conciso.

Incluye únicamente información útil para futuras respuestas.

Ignora saludos, despedidas y conversación irrelevante.

Máximo 120 palabras.
"""


class AIService:

    def __init__(
        self,
        memory_service: MemoryService | None = None,
        context_builder: ContextBuilder | None = None,
    ):
        self.memory_service = memory_service or MemoryService()
        self.context_builder = context_builder or ContextBuilder(
            memory_service=self.memory_service,
        )

        self.url = os.getenv("AI_URL")
        self.model = os.getenv("AI_MODEL")

    def ask(
        self,
        phone_number_id: str,
        message: str,
        current_datetime: datetime,
    ) -> str:

        conversation_id = self.memory_service.get_or_create_conversation(
            phone_number_id,
        )

        context = self.context_builder.build_prompt_context(
            conversation_id,
            message,
            current_datetime,
        )

        reply = self._generate_reply(
            conversation_id,
            context["messages"],
        )

        self._store_messages(
            conversation_id,
            message,
            reply,
        )

        self._maybe_refresh_summary(conversation_id)

        self._update_user_facts(
            conversation_id,
            message,
            reply,
        )

        return reply

    def _generate_reply(
        self,
        conversation_id: str,
        messages: list[dict],
    ) -> str:

        try:
            reply = self._chat(messages)

            logger.info(
                "Successfully generated AI response for conversation %s",
                conversation_id,
            )

            return reply

        except Exception:
            logger.exception(
                "Failed to generate AI response for conversation %s",
                conversation_id,
            )
            raise

    def _chat(self, messages: list[dict]) -> str:

        response = requests.post(
            self.url,
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
            },
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        return response.json()["message"]["content"].strip()

    def _store_messages(
        self,
        conversation_id: str,
        user_message: str,
        assistant_reply: str,
    ) -> None:

        self.memory_service.add_message(
            conversation_id,
            "incoming",
            user_message,
        )

        self.memory_service.add_message(
            conversation_id,
            "outgoing",
            assistant_reply,
        )

    def _maybe_refresh_summary(self, conversation_id: str) -> None:

        if self.memory_service.should_summarize(conversation_id):
            self._refresh_summary(conversation_id)

        # TODO: Remove this when testing is finished
        self._refresh_summary(conversation_id)

    def _refresh_summary(self, conversation_id: str) -> None:

        try:
            updated_summary = self._summarize(
                previous_summary=self.memory_service.get_summary(conversation_id),
                new_messages=self.memory_service.get_last_messages(
                    conversation_id,
                    limit=20,
                ),
            )

            self.memory_service.set_summary(
                conversation_id,
                updated_summary,
            )

            logger.info(
                "Successfully refreshed summary for conversation %s",
                conversation_id,
            )

        except Exception:
            logger.exception(
                "Failed to refresh summary for conversation %s",
                conversation_id,
            )
            raise

    def _summarize(
        self,
        previous_summary: str | None,
        new_messages: list[dict],
    ) -> str:

        messages = [
            {
                "role": "system",
                "content": SUMMARY_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": self._build_summary_prompt(
                    previous_summary,
                    new_messages,
                ),
            },
        ]

        try:
            summary = self._chat(messages)

            logger.info("Successfully generated summary")

            return summary

        except Exception:
            logger.exception("Failed to summarize conversation")
            raise

    @staticmethod
    def _build_summary_prompt(
        previous_summary: str | None,
        new_messages: list[dict],
    ) -> str:

        return f"""
RESUMEN ACTUAL

{previous_summary or "No existe un resumen todavía."}

NUEVOS MENSAJES

{new_messages}
"""

    def _update_user_facts(
        self,
        conversation_id: str,
        message: str,
        reply: str,
    ) -> None:

        if not should_use_rag(message):
            return

        try:
            self.memory_service.upsert_user_fact(
                conversation_id,
                "last_question",
                message,
            )

            self.memory_service.upsert_user_fact(
                conversation_id,
                "last_answer",
                reply,
            )

            logger.info(
                "Successfully updated user facts for conversation %s",
                conversation_id,
            )

        except Exception:
            logger.exception(
                "Failed to update user facts for conversation %s",
                conversation_id,
            )
            raise
