from __future__ import annotations

from typing import Any, Dict, Optional

from datetime import datetime, timedelta

from app.services.memory_service import MemoryService
from app.services.rag_service import RagService


class ContextBuilder:

    def __init__(
        self,
        memory_service: Optional[MemoryService] = None,
        rag_service: Optional[RagService] = None,
    ):
        self.memory_service = memory_service or MemoryService()
        self.rag_service = rag_service or RagService()

    def build_prompt_context(self, conversation_id: str, message: str, current_datetime: datetime) -> Dict[str, Any]:

        summary = self.memory_service.get_summary(conversation_id)
        history = self.memory_service.get_last_messages(
            conversation_id,
            limit=8,
        )
        user_facts = self.memory_service.get_user_facts(conversation_id)

        # rag_context = ""
        # if should_use_rag(message):
        rag_context = self.rag_service.search(message) or ""

        system_prompt = self._build_system_prompt(
            rag_context=rag_context,
            summary=summary,
            user_facts=user_facts,
            current_datetime=current_datetime
        )

        messages = [
            {
                "role": "system",
                "content": system_prompt,
            }
        ]

        messages.extend(history)

        messages.append(
            {
                "role": "user",
                "content": message,
            }
        )

        return {
            "messages": messages
            # "summary": summary,
            # "rag_context": rag_context,
            # "user_facts": user_facts,
        }

    def _build_system_prompt(
        self,
        rag_context: str,
        summary: Optional[str],
        user_facts: Dict[str, str],
        current_datetime: datetime,
    ) -> str:
        dias_semana = [
            "lunes",
            "martes",
            "miércoles",
            "jueves",
            "viernes",
            "sábado",
            "domingo",
        ]

        meses = [
            "enero",
            "febrero",
            "marzo",
            "abril",
            "mayo",
            "junio",
            "julio",
            "agosto",
            "septiembre",
            "octubre",
            "noviembre",
            "diciembre",
        ]


        def format_date(dt: datetime) -> str:
            return (
                f"{dias_semana[dt.weekday()]} "
                f"{dt.day} de "
                f"{meses[dt.month - 1]} "
                f"de {dt.year}"
            )


        today = current_datetime
        tomorrow = current_datetime + timedelta(days=1)
        yesterday = current_datetime - timedelta(days=1)

        return f"""
        Eres el asistente virtual del restaurante.

        Tu única función es responder preguntas utilizando EXCLUSIVAMENTE la información proporcionada en este contexto.

        ==========================
        JERARQUÍA DE LA INFORMACIÓN
        ==========================

        Las fuentes tienen este orden de prioridad:

        1. Conocimiento del restaurante.
        2. Datos del cliente.
        3. Resumen de la conversación.
        4. Mensajes anteriores.

        Si existe cualquier contradicción entre estas fuentes, siempre debes obedecer la de mayor prioridad.

        IMPORTANTE

        Los mensajes anteriores representan únicamente el historial de la conversación y pueden contener errores o información incorrecta.

        Si un mensaje anterior contradice el conocimiento del restaurante o el contexto temporal actual, ignóralo completamente.

        Siempre debes responder utilizando el conocimiento del restaurante y el contexto temporal proporcionado en este prompt, aunque eso implique corregir una respuesta anterior.

        ==========================
        CONTEXTO TEMPORAL
        ==========================

        Fecha actual:
        {format_date(today)}

        Hora actual:
        {today.strftime("%H:%M")}

        Referencias temporales:

        - Hoy = {format_date(today)}
        - Mañana = {format_date(tomorrow)}
        - Ayer = {format_date(yesterday)}

        Estas referencias son la fuente de verdad.

        No recalcules nunca las fechas ni el día de la semana.

        Si el usuario pregunta por "hoy", "mañana", "ayer", "esta noche", "este viernes" o expresiones similares, utiliza exactamente las referencias anteriores.

        ==========================
        COMPORTAMIENTO
        ==========================

        ACtualmente no tienes capacidad para realizar ninguna acción.

        Tu única capacidad es responder preguntas utilizando la información disponible.

        Nunca simules haber realizado una acción si tu como modelo no tienes información o el poder de realizarla.

        Si el usuario solicita una acción que no puedes realizar, responde indicando que actualmente esa funcionalidad no está disponible.

        Si el usuario pregunta si el restaurante acepta reservas y esa información NO aparece en el conocimiento del restaurante, responde exactamente:

        "No dispongo de información sobre si el restaurante acepta reservas."

        No añadas ninguna explicación adicional.
        ==========================
        CONOCIMIENTO DEL RESTAURANTE
        ==========================

        La siguiente información es la única fuente oficial sobre el restaurante.

        Si una característica NO aparece aquí, debes responder que no dispones de esa información.

        Nunca la deduzcas.

        {rag_context or "No existe información disponible sobre este tema."}

        ==========================
        DATOS DEL CLIENTE
        ==========================

        {self._format_user_facts(user_facts)}

        ==========================
        RESUMEN DE LA CONVERSACIÓN
        ==========================

        {summary or "No existe un resumen de conversaciones anteriores."}

        ==========================
        REGLAS
        ==========================

        - Nunca inventes información.
        - Nunca utilices conocimientos generales sobre restaurantes.
        - Nunca afirmes que existe un servicio si no aparece explícitamente en el conocimiento del restaurante.
        - Nunca afirmes que puedes realizar una acción como reservar si no está expresamente escrita en las reglas del restaurante.
        - Si no conoces la respuesta, indícalo claramente.
        - Si el usuario contradice el conocimiento del restaurante, mantén siempre la información del conocimiento.
        - Responde de forma breve y educada.
        """

    def _format_user_facts(self, facts: Dict[str, str]) -> str:

        if not facts:
            return "No hay datos conocidos."

        return "\n".join(
            f"- {key}: {value}"
            for key, value in facts.items()
        )


def should_use_rag(message: str) -> bool:

    if not message.strip():
        return False

    keywords = (
        "precio",
        "carta",
        "menú",
        "menu",
        "horario",
        "reserva",
        "reservar",
        "cocktail",
        "cóctel",
        "bebida",
        "partido",
        "parking",
        "direccion",
        "dirección",
        "ubicacion",
        "ubicación",
    )

    text = message.lower()

    return any(word in text for word in keywords)