from __future__ import annotations

import json
from functools import lru_cache
from typing import Any, Dict, Optional

from openai import AsyncOpenAI, OpenAIError  # type: ignore[import-not-found]

from app.core.config import settings


class LLMUnavailable(Exception):
    """Raised when no LLM provider is configured."""


class LLMClient:
    def __init__(self) -> None:
        self.provider = (settings.AI_PROVIDER or "none").lower()
        self.model = settings.AI_MODEL
        self.api_key = settings.AI_API_KEY

        if self.provider == "openai":
            if not self.api_key:
                raise LLMUnavailable("AI_API_KEY no está configurado.")
            self.client = AsyncOpenAI(api_key=self.api_key)
        elif self.provider in ("none", "", None):
            raise LLMUnavailable("No hay proveedor de IA configurado.")
        else:
            raise LLMUnavailable(f"Proveedor de IA '{self.provider}' no soportado todavía.")

    async def extract_invoice(self, text: str) -> Optional[Dict[str, Any]]:
        messages = [
            {
                "role": "system",
                "content": (
                    "Eres un asistente experto en finanzas. Extrae información de facturas o cotizaciones "
                    "y responde estrictamente en JSON válido. No incluya comentarios."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Analiza el siguiente texto de una factura/cotización y devuelve un JSON con la siguiente estructura:\n"
                    "{\n"
                    '  "supplier_name": str,\n'
                    '  "tax_id": str | null,\n'
                    '  "invoice_number": str | null,\n'
                    '  "issue_date": "YYYY-MM-DD" | null,\n'
                    '  "due_date": "YYYY-MM-DD" | null,\n'
                    '  "currency": str | null,\n'
                    '  "subtotal": number | null,\n'
                    '  "tax": number | null,\n'
                    '  "total": number | null,\n'
                    '  "items": [\n'
                    '    {"description": str, "quantity": number | null, "unit_price": number | null, "total": number | null}\n'
                    "  ]\n"
                    "}\n"
                    "Si algún dato no está claro, usa null. Texto:\n"
                    f"{text}"
                ),
            },
        ]
        try:  # pragma: no cover - depende de proveedor externo
            completion = await self.client.responses.create(
                model=self.model,
                input=messages,
                response_format={"type": "json_object"},
            )
            content = completion.output[0].content[0].text  # type: ignore[attr-defined]
            return json.loads(content)
        except OpenAIError as exc:  # pragma: no cover
            raise RuntimeError(f"Error al invocar OpenAI: {exc}") from exc
        except (ValueError, KeyError) as exc:
            raise RuntimeError(f"Respuesta de IA inválida: {exc}") from exc


@lru_cache
def llm_client() -> LLMClient:
    return LLMClient()

