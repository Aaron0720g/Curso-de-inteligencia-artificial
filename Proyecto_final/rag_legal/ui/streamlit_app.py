from __future__ import annotations

import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="Asistente legal MX", page_icon="⚖️", layout="wide")
st.title("⚖️ Asistente de términos legales en México")
st.caption(
    "Pregunta sobre la Constitución, el Código Penal Federal, el procedimiento penal, contratos, "
    "arrendamiento y protección al consumidor. Las respuestas se basan en los documentos indexados "
    "y muestran sus fuentes."
)

with st.sidebar:
    st.subheader("Estado del sistema")
    try:
        health = requests.get(f"{API_URL}/health", timeout=5)
        health.raise_for_status()
        state = health.json()
        st.success(f"API y Chroma disponibles · {state['indexed_chunks']} fragmentos")
        if not state["google_api_key_configured"]:
            st.warning("Falta GOOGLE_API_KEY en el .env de la API.")
        else:
            st.caption("La clave está configurada; Google AI se comprueba al generar una respuesta.")
    except requests.RequestException:
        st.error(f"No se puede conectar con la API en {API_URL}.")

st.header("1. Cargar documentos")
uploaded = st.file_uploader("Archivos PDF, TXT o Markdown", type=["pdf", "txt", "md", "markdown"],
                            accept_multiple_files=True)
folder = st.text_input("O ruta a una carpeta local (opcional)", placeholder=r"C:\ruta\a\rag-app\data")
if st.button("Indexar documentos", type="primary"):
    if not uploaded and not folder.strip():
        st.info("Adjunta uno o más archivos o indica una carpeta.")
    else:
        try:
            files = [("files", (item.name, item.getvalue(), "application/octet-stream")) for item in uploaded]
            with st.spinner("Extrayendo texto, calculando embeddings e indexando en Chroma…"):
                response = requests.post(f"{API_URL}/ingest", files=files,
                                         data={"directory": folder.strip()},
                                         timeout=600)
            response.raise_for_status()
            result = response.json()
            st.success(f"Se indexaron {result['documents_indexed']} documentos y {result['chunks_indexed']} fragmentos.")
            if result["skipped"]:
                st.warning("\n".join(result["skipped"]))
        except requests.RequestException as exc:
            detail = exc.response.text if exc.response is not None else str(exc)
            st.error(f"No se pudieron indexar los documentos: {detail}")

st.header("2. Preguntar")
question = st.text_area("Escribe tu pregunta",
                        placeholder="¿Qué cláusulas de un contrato de adhesión no son válidas?", height=90)
top_k = st.slider("Fragmentos de contexto", min_value=1, max_value=10, value=4)
if st.button("Consultar", type="primary"):
    if not question.strip():
        st.info("Escribe una pregunta antes de consultar.")
    else:
        try:
            with st.spinner("Buscando evidencia y redactando respuesta…"):
                response = requests.post(f"{API_URL}/query",
                                         json={"question": question.strip(), "top_k": top_k},
                                         timeout=300)
            response.raise_for_status()
            result = response.json()
            if result["abstained"]:
                st.warning(result["answer"])
            else:
                st.markdown(result["answer"])
            with st.expander(f"Evidencia recuperada ({len(result['citations'])} fragmentos)", expanded=True):
                for i, citation in enumerate(result["citations"], start=1):
                    st.markdown(f"**[{i}] {citation['source']} · fragmento {citation['chunk_index']} · "
                                f"similitud {citation['score']:.3f}**")
                    st.write(citation["text"])
        except requests.RequestException as exc:
            detail = exc.response.text if exc.response is not None else str(exc)
            st.error(f"La consulta falló: {detail}")
