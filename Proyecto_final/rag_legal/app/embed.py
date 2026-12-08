from __future__ import annotations

from google import genai
from google.genai import types


class GoogleEmbedder:

    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise RuntimeError("Falta GOOGLE_API_KEY. Configúrala en el archivo .env.")
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), 16):
            batch = texts[start : start + 16]
            result = self.client.models.embed_content(
                model=self.model,
                contents=batch,
                config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
            )
            if not result.embeddings:
                raise RuntimeError("Google AI no devolvió embeddings.")
            vectors.extend([list(item.values) for item in result.embeddings])
        return vectors

    def embed_query(self, text: str) -> list[float]:
        result = self.client.models.embed_content(
            model=self.model,
            contents=text,
            config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
        )
        if not result.embeddings:
            raise RuntimeError("Google AI no devolvió el embedding de la pregunta.")
        return list(result.embeddings[0].values)
