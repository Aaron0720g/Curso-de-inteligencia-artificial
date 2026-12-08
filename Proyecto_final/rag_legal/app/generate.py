from __future__ import annotations

import re
import time

from google import genai


ABSTENTION = "No tengo evidencia suficiente en los documentos indexados para responder."


class ModelUnavailableError(RuntimeError):
    pass


class GroundedGenerator:

    def __init__(self, api_key: str, model: str, fallback_model: str = ""):
        if not api_key:
            raise RuntimeError("Falta GOOGLE_API_KEY. Configúrala en el archivo .env.")
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.fallback_model = fallback_model.strip()

    @staticmethod
    def _is_capacity_error(error: Exception) -> bool:
        message = str(error).lower()
        return "503" in message or "unavailable" in message or "high demand" in message

    def _generate_with_retry(self, model: str, prompt: str):
        for attempt in range(2):
            try:
                return self.client.models.generate_content(model=model, contents=prompt)
            except Exception as exc:
                if not self._is_capacity_error(exc) or attempt == 1:
                    raise
                time.sleep(2 ** attempt)

    def answer(self, question: str, hits: list[dict]) -> tuple[str, bool]:
        if not hits:
            return ABSTENTION, True

        evidence = "\n\n".join(
            f"[{i}] Fuente: {hit['source']} (fragmento {hit['chunk_index']})\n{hit['text']}"
            for i, hit in enumerate(hits, 1)
        )

        prompt = f"""Eres un asistente informativo sobre leyes de México. Respondes en español claro
para personas sin formación jurídica, usando exclusivamente la evidencia incluida abajo.

Reglas:
1. Si la evidencia no permite contestar con claridad, responde exactamente: {ABSTENTION}
2. No agregues datos de conocimiento general ni de otras leyes que no aparezcan en la evidencia.
3. Cada afirmación factual debe llevar la cita del fragmento de donde sale, por ejemplo [1].
   No inventes citas ni uses números de fragmento que no existan.
4. Cuando el fragmento lo indique, menciona el ordenamiento y el artículo junto a la cita,
   por ejemplo: "según el artículo 386 del Código Penal Federal [2]".
5. Si la evidencia advierte que la regla puede variar según la ley de cada estado, dilo.
6. Explica qué dice la ley; no afirmes cómo resolverá un juez un caso concreto.

EVIDENCIA:
{evidence}

PREGUNTA: {question}
RESPUESTA:"""

        try:
            response = self._generate_with_retry(self.model, prompt)
        except Exception as primary_error:
            if not self._is_capacity_error(primary_error):
                raise
            if not self.fallback_model or self.fallback_model == self.model:
                raise ModelUnavailableError(
                    f"El modelo {self.model} está temporalmente saturado. Intenta de nuevo en unos minutos."
                ) from primary_error
            try:
                response = self._generate_with_retry(self.fallback_model, prompt)
            except Exception as fallback_error:
                if self._is_capacity_error(fallback_error):
                    raise ModelUnavailableError(
                        "Gemini está temporalmente saturado en el modelo principal y en el alternativo. "
                        "Espera unos minutos y vuelve a consultar."
                    ) from fallback_error
                raise

        text = (response.text or "").strip()
        if not text:
            return ABSTENTION, True
        if ABSTENTION.lower() in text.lower() or "no tengo evidencia suficiente" in text.lower():
            return ABSTENTION, True
        cited = {int(n) for n in re.findall(r"\[(\d+)\]", text)}
        valid = set(range(1, len(hits) + 1))
        if not cited or not cited.issubset(valid):
            return ABSTENTION, True
        return text, False
