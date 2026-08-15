# Arquitectura y Estado del Backend (VOTE ONE / PoliBot) - Hackathon 2027

Este documento resume todo el trabajo realizado en el backend, las decisiones arquitectónicas tomadas, y las "lecciones aprendidas" (lo que NO debes hacer) para que cualquier miembro del equipo o IA pueda retomar el proyecto en otro dispositivo sin perder tiempo.

## 1. Stack Tecnológico
*   **Framework:** FastAPI (Python)
*   **IA & RAG:** LangChain, ChromaDB (Base de datos vectorial local).
*   **Modelos LLM:** Groq (`llama-3.1-8b-instant`) como principal por su rapidez y fiabilidad. Google Gemini (`gemini-1.5-flash`) como secundario.
*   **Embeddings:** HuggingFace (`all-MiniLM-L6-v2`) ejecutado localmente para evitar costos de API.

---

## 2. Endpoints Actuales (`main.py`)

### `GET /api/candidatos?region=Quito`
*   **Propósito:** Retorna la lista de candidatos según la región solicitada por el frontend.
*   **Estado:** Usa *Mock Data* (datos duros en el código).
*   **Hack de UI:** Para las fotos, usa la API gratuita de `ui-avatars.com` para generar avatares circulares con iniciales de colores automáticamente.
*   **Payload:** Expone las llaves tanto en español (`nombre`, `foto`) como en inglés (`name`, `imageUrl`) para garantizar compatibilidad absoluta con cualquier componente de UI de React (como `CandidateCard`).

### `POST /api/chat`
*   **Propósito:** Endpoint principal del Oráculo RAG.
*   **Flujo RAG:** Toma la `pregunta`, busca en ChromaDB los fragmentos relevantes usando HuggingFace Embeddings, y los inyecta junto al historial en el `JUEZ_PROMPT`.
*   **Estructura de Salida:** Obliga al LLM a devolver un objeto JSON estricto:
    ```json
    {
      "etiqueta": "Verdadero | Falso | Engañoso | Impreciso | Sin Información Suficiente",
      "explicacion": "...",
      "fuentes_citadas": [{"nombre": "...", "detalle": "...", "url": "..."}]
    }
    ```

---

## 3. Lecciones Aprendidas (¡NO REPETIR ESTOS ERRORES!)

### ⚠️ El Problema de YouTube (Ingesta)
*   **Falla:** La librería `youtube-transcript-api` bloquea IPs de la nube o da errores `429 Too Many Requests` tras varias llamadas.
*   **Solución Temporal:** Se modificó `youtube_ingest.py` para inyectar la metadata `"candidato"`, pero es **altamente inestable**.
*   **Mandamiento:** Para la demo de la Hackathon, **prioriza alimentar el modelo usando textos planos (TXT o PDFs)** de planes de gobierno en la carpeta `/data`. Evita depender de transcripciones en tiempo real de YouTube.

### ⚠️ El Problema de Gemini (Hangs del Servidor)
*   **Falla:** Cuando Gemini alcanzaba su límite de cuota gratuita, LangChain intentaba reintentar la conexión infinitamente, "congelando" la consola y requiriendo reiniciar el servidor a la fuerza (`Ctrl+C`).
*   **Solución Aplicada:** Se forzó el parámetro `max_retries=0` en `ChatGoogleGenerativeAI` dentro de `main.py`. Si Gemini falla, explota rápido y el frontend captura el error.
*   **Mandamiento:** Usa **Groq** para las demostraciones en vivo. Es mucho más rápido y sus límites de cuota son más amigables.

### ⚠️ El "Blindaje" de los Candidatos y los Rumores (Fake News Rule)
*   **Falla:** El RAG mezclaba las propuestas (Ej. le atribuía propuestas de Yunda a Páez). Además, si se le preguntaba por un rumor loco (Ej. "50,000 policías"), el modelo decía "Sin Información".
*   **Solución Aplicada (Metadata):** Se modificó `ingest.py` para extraer el nombre del candidato del nombre del archivo y guardarlo como `metadata={"candidato": "Jorge Yunda"}` en ChromaDB.
*   **Solución Aplicada (Prompt):** Se incluyó la **REGLA FAKE NEWS** en el `JUEZ_PROMPT`. Si el usuario pregunta por un rumor extremo y este *no existe* en el Plan de Gobierno recuperado, el modelo está obligado a etiquetarlo como `"Falso"`, desmintiéndolo contundentemente.

---

## 4. Instrucciones para migrar a otro PC

1. **Copiar todo el proyecto**, PERO puedes omitir las carpetas `venv/`, `__pycache__/` y `db/` (si quieres empezar desde cero o pesa mucho).
2. **Instalar dependencias:** `pip install -r requirements.txt`
3. **Variables de Entorno:** Asegúrate de llevarte el archivo `.env` con tus API Keys (`GROQ_API_KEY`, `GEMINI_API_KEY`, `TAVILY_API_KEY`).
4. **Reconstruir Vector Store:** Si borraste la carpeta `db/`, corre:
    `python ingest.py`
    *(Asegúrate de que tus archivos en la carpeta `/data` tengan en su nombre el nombre del candidato, ej. `plan_jorge_yunda.txt`)*
5. **Levantar el servidor:**
    `python -m uvicorn main:app --reload`
6. **Levantar el Frontend:** `npm run dev` en la carpeta de React.
