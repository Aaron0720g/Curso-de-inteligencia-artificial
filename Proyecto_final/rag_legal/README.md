# Asistente legal MX: RAG con Streamlit, FastAPI, ChromaDB y Google AI

Aplicación de preguntas y respuestas sobre **términos y reglas legales en México**, fundamentada en documentos. El usuario pregunta en lenguaje natural (por ejemplo, "¿qué cláusulas de un contrato de adhesión no son válidas?") y el sistema responde **solo con base en los documentos indexados**, citando el fragmento, la ley y el artículo de donde sale cada afirmación. Si los documentos no contienen la respuesta, el asistente se abstiene.


## Estructura

```text
rag_legal/
  app/                      Backend: API y etapas del pipeline RAG
    __init__.py             descripción del paquete
    config.py               lee .env y expone la configuración
    chunk.py                divide el texto en fragmentos con solapamiento
    embed.py                convierte textos y preguntas en vectores (Google AI)
    store.py                guarda y busca vectores en ChromaDB
    generate.py             redacta la respuesta con Gemini usando solo la evidencia
    main.py                 rutas FastAPI /health, /ingest y /query
  ui/streamlit_app.py       interfaz web (cliente HTTP de la API)
  data/                     corpus legal (8 documentos Markdown)
  chroma/                   índice local (se crea al arrancar; ignorado por Git)
  .env.example              plantilla de configuración
  requirements.txt
```



### Fuentes oficiales consultadas (25-11-2026)

- Constitución Política de los Estados Unidos Mexicanos, última reforma DOF 07-10-2026: <https://www.diputados.gob.mx/LeyesBiblio/pdf/CPEUM.pdf>
- Código Penal Federal, última reforma DOF 13-11-2026: <https://www.diputados.gob.mx/LeyesBiblio/pdf/CPF.pdf>
- Código Nacional de Procedimientos Penales, última reforma DOF 28-11-2025: <https://www.diputados.gob.mx/LeyesBiblio/pdf/CNPP.pdf>
- Código Civil Federal, última reforma DOF 14-11-2025: <https://www.diputados.gob.mx/LeyesBiblio/pdf/CCF.pdf>
- Ley Federal de Protección al Consumidor, última reforma DOF 12-12-2025: <https://www.diputados.gob.mx/LeyesBiblio/pdf/LFPC.pdf>
- Ley de Amparo, última reforma DOF 16-10-2025: <https://www.diputados.gob.mx/LeyesBiblio/pdf/LAmp.pdf>
- Ley General para Prevenir, Investigar y Sancionar los Delitos en Materia de Extorsión, DOF 28-11-2025: <https://www.diputados.gob.mx/LeyesBiblio/pdf/LGPISDME.pdf>
- Valor de la UMA 2026, INEGI: <https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2026/uma/uma2026.pdf>



## Requisitos

- Python 3.10 o posterior con las dependencias de `requirements.txt` instaladas.
- Una clave de Google AI Studio: <https://aistudio.google.com/apikey>.
- Conexión a internet para Google AI durante la ingesta y las consultas.

## Configuración

Copia `.env.example` como `.env` en la raíz de `rag-app` y pega tu clave en `GOOGLE_API_KEY=`. Variables disponibles:

| Variable | Valor por defecto | Uso |
|---|---|---|
| `GOOGLE_API_KEY` | (vacía) | clave de Google AI |
| `GOOGLE_EMBEDDING_MODEL` | `gemini-embedding-001` | embeddings de documentos y preguntas |
| `GOOGLE_GENERATION_MODEL` | `gemini-3.1-flash-lite` | modelo que redacta la respuesta |
| `GOOGLE_FALLBACK_GENERATION_MODEL` | `gemini-3.8-flash` | modelo alternativo si el principal devuelve 503 |
| `CHROMA_PATH` | `./chroma` | carpeta del índice |
| `CHROMA_COLLECTION` | `legal_mx` | colección dentro de Chroma |
| `API_URL` | `http://localhost:8000` | dirección de la API que usa Streamlit |
| `CHUNK_WORDS` / `CHUNK_OVERLAP` | `300` / `60` | tamaño y solapamiento de fragmentos |
| `DEFAULT_TOP_K` | `4` | fragmentos recuperados por pregunta |
| `MIN_SIMILARITY` | `0.35` | umbral de abstención |

Si cambias el modelo de embeddings o el tamaño de fragmento, borra la carpeta `chroma/` y vuelve a indexar.

## Arranque

Abre dos terminales en la carpeta `rag-app` (con tu entorno de Python activo en ambas).

Terminal 1, API:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Comprueba `http://localhost:8000/health` y la documentación interactiva en `http://localhost:8000/docs`.

Terminal 2, interfaz:

```powershell
python -m streamlit run ui/streamlit_app.py
```

Abre la dirección que muestre Streamlit (normalmente `http://localhost:8501`). Pulsa **Indexar documentos** tras seleccionar los ocho archivos `.md` de `data/` (o escribe la ruta absoluta de la carpeta `data`). Después escribe una pregunta y pulsa **Consultar**.

## Preguntas para probar

Preguntas que el corpus puede responder:

- ¿Me pueden meter a la cárcel por no pagar una deuda?
- ¿Qué cláusulas de un contrato de adhesión no son válidas?
- ¿Cuánto tiempo tengo para presentar una queja ante Profeco?
- ¿Cuáles son las obligaciones del arrendador?
- ¿Cuál es el plazo para presentar una demanda de amparo?

Pregunta fuera del corpus para verificar la abstención:

- ¿Cuántos días de vacaciones me corresponden por ley?

(La Ley Federal del Trabajo no forma parte del corpus, así que la respuesta esperada es que no hay evidencia suficiente.)

# link del video de demostracion:

https://drive.google.com/file/d/1tjFBsvPJE-UmPamFx06IZuO9cXRVnWeX/view?usp=sharing
