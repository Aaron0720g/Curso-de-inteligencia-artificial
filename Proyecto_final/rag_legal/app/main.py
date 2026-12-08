from __future__ import annotations

import hashlib
import io
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from pypdf import PdfReader

from app.chunk import split_into_chunks
from app.config import (CHROMA_PATH, CHUNK_OVERLAP, CHUNK_WORDS, DEFAULT_TOP_K,
                        EMBEDDING_MODEL, FALLBACK_GENERATION_MODEL, GENERATION_MODEL,
                        GOOGLE_API_KEY, MIN_SIMILARITY)
from app.embed import GoogleEmbedder
from app.generate import ABSTENTION, GroundedGenerator, ModelUnavailableError
from app.store import ChromaStore


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.store = ChromaStore()
    app.state.embedder = None
    app.state.generator = None
    yield


app = FastAPI(
    title="Asistente legal MX",
    version="1.1.0",
    lifespan=lifespan,
    description=("Ingesta documentos legales mexicanos, recupera evidencia con Chroma y genera "
                 "respuestas citadas con Gemini"),
)


class QueryRequest(BaseModel):

    question: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=10)


def services():
    if not GOOGLE_API_KEY:
        raise HTTPException(status_code=503, detail="Falta GOOGLE_API_KEY en .env.")
    try:
        if app.state.embedder is None:
            app.state.embedder = GoogleEmbedder(GOOGLE_API_KEY, EMBEDDING_MODEL)
            app.state.generator = GroundedGenerator(
                GOOGLE_API_KEY, GENERATION_MODEL, FALLBACK_GENERATION_MODEL
            )
        return app.state.embedder, app.state.generator
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"No se pudo iniciar Google AI: {exc}") from exc


def extract_text(name: str, content: bytes) -> str:
    suffix = Path(name).suffix.lower()
    try:
        if suffix == ".pdf":
            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if suffix in {".txt", ".md", ".markdown"}:
            return content.decode("utf-8-sig").strip()
    except Exception as exc:
        raise ValueError(f"No se pudo leer {name}: {exc}") from exc
    raise ValueError(f"Formato no admitido: {name}. Usa PDF, TXT o Markdown.")


def folder_documents(directory: str) -> list[tuple[str, bytes]]:
    root = Path(directory).expanduser().resolve()
    if not root.is_dir():
        raise HTTPException(status_code=400, detail="La ruta indicada no es una carpeta accesible.")
    files = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in {".pdf", ".txt", ".md", ".markdown"}]
    return [(p.name, p.read_bytes()) for p in files]


@app.get("/health")
def health():
    try:
        store = app.state.store
        return {"status": "ok", "chroma": "ok", "indexed_chunks": store.count,
                "google_api_key_configured": bool(GOOGLE_API_KEY), "chroma_path": str(CHROMA_PATH)}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Chroma no disponible: {exc}") from exc


@app.post("/ingest")
async def ingest(files: list[UploadFile] = File(default=[]), directory: str = Form(default="")):
    sources: list[tuple[str, bytes]] = []
    for upload in files:
        sources.append((Path(upload.filename or "documento.txt").name, await upload.read()))
    if directory.strip():
        sources.extend(folder_documents(directory.strip()))
    if not sources:
        raise HTTPException(status_code=400, detail="Adjunta archivos o indica una carpeta.")

    embedder, _ = services()
    document_count = 0
    chunk_count = 0
    skipped = []

    for name, raw in sources:
        try:
            text = extract_text(name, raw)
        except ValueError as exc:
            skipped.append(str(exc))
            continue
        if not text:
            skipped.append(f"{name}: no contiene texto extraíble.")
            continue
        chunks = split_into_chunks(text, CHUNK_WORDS, CHUNK_OVERLAP)
        embeddings = embedder.embed_many([chunk.text for chunk in chunks])
        ids = [hashlib.sha256(f"{name}:{chunk.index}:{chunk.text}".encode()).hexdigest() for chunk in chunks]
        metadatas = [{"source": name, "chunk_index": chunk.index, "title": Path(name).stem} for chunk in chunks]
        app.state.store.replace_source(name, ids, [c.text for c in chunks], embeddings, metadatas)
        document_count += 1
        chunk_count += len(chunks)

    if document_count == 0:
        raise HTTPException(status_code=400, detail="No se pudo indexar ningún documento. " + " ".join(skipped))
    return {"documents_indexed": document_count, "chunks_indexed": chunk_count,
            "total_chunks": app.state.store.count, "skipped": skipped}


@app.post("/query")
def query(request: QueryRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="La pregunta no puede estar vacía.")
    if app.state.store.count == 0:
        return {"answer": ABSTENTION, "citations": [], "abstained": True}

    embedder, generator = services()
    try:
        vector = embedder.embed_query(question)
        hits = app.state.store.search(vector, request.top_k)
        if not hits or hits[0]["score"] < MIN_SIMILARITY:
            return {"answer": ABSTENTION, "citations": hits, "abstained": True}
        answer, abstained = generator.answer(question, hits)
        return {"answer": answer, "citations": hits, "abstained": abstained}
    except HTTPException:
        raise
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Falló la consulta a Google AI: {exc}") from exc
