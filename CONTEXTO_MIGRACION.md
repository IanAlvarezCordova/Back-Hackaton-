# Contexto de Migración - Proyecto: Backend Fact-Checker (MediaHack II)

Este documento contiene el estado exacto, la arquitectura y las decisiones técnicas tomadas hasta el `14 de agosto de 2026`. Sirve para inicializar el contexto de una nueva instancia de IA.

## 1. Objetivo General del Software
Construir el backend de un **Asistente Virtual de Fact-Checking Político** (RAG Híbrido) para la Hackathon MediaHack II. Su propósito es mitigar la desinformación electoral comparando las afirmaciones de los candidatos contra sus Planes de Gobierno y contrastándolas con Datos Oficiales/Periodísticos. Debe adherirse estrictamente a principios de *Transparencia, Neutralidad y Trazabilidad*.

## 2. Arquitectura Actual y Estructura
Arquitectura **Híbrida Multi-Agente** construida sobre **FastAPI** y **LangChain**.

*   `main.py`: Servidor FastAPI. Contiene el endpoint `POST /api/chat` y la orquestación del sistema de 3 Agentes:
    *   **Agente 1 (Local Retriever):** Consulta ChromaDB para extraer planes de gobierno.
    *   **Agente 2 (Web Retriever):** Usa Tavily Search API con dominios restringidos.
    *   **Agente 3 (LLM Judge):** Recibe evidencias de A1 y A2, pondera mediante un Prompt Metodológico y devuelve JSON con veredicto, etiqueta probabilística y fuentes.
*   `ingest.py`: Script ETL. Carga PDFs de `/data/candidatos`, aplica chunking (1000 chars, 200 overlap), genera embeddings y los persiste en ChromaDB.
*   `/db`: Carpeta persistente generada automáticamente por ChromaDB.
*   `/data/candidatos`: Directorio de entrada manual para los PDFs oficiales.
*   `.env` / `requirements.txt`: Variables de entorno y dependencias.

## 3. Decisiones Técnicas Inamovibles (Por qué se tomaron)
*   **VectorStore (ChromaDB vs Postgres):** Se eligió ChromaDB local (SQLite) sobre pgvector para evitar setups complejos de Docker/Server en un entorno de Hackathon (36h límite).
*   **Embeddings Locales:** Se usa `HuggingFaceEmbeddings("all-MiniLM-L6-v2")`. Es rápido, gratuito y evita quemar cuotas de APIs pagas durante la ingesta de PDFs pesados.
*   **Trust Tiers Programáticos (Tavily):** No se confía en búsquedas web abiertas (Agentic Scraping) por riesgo de alucinación/sesgo. Se usa Tavily con `include_domains` para restringir la búsqueda a sitios verificados. *Decisión Crítica:* La asignación del nivel de confianza (`[TIER 1]`, `[TIER 2]`) se hace por código Python basándose en el string de la URL *antes* de enviarlo al Prompt del LLM (líneas ~145-155 en `main.py`). Esto fuerza el razonamiento del LLM a respetar la jerarquía de las fuentes oficiales (INEC, IFCN) por sobre las periodísticas.
*   **Etiquetas de Fact-Checking:** Se programó al LLM para responder usando una escala estricta: Verdadero, Mayormente Verdadero, Engañoso, Impreciso (con %), Falso, Sin Información.

## 4. Estado Actual del Código
*   **Funcional:** La lógica en `main.py` (RAG local + Búsqueda Web + LLM Judge) está codificada y completada. `ingest.py` está listo. CORS habilitado para integración frontend.
*   **Dependencias / Bug de Entorno:** Hubo un error al compilar `numpy` porque se intentó usar Python 3.14 (muy reciente, sin wheels). **Probando ejecucion:** se esta instalando todavia las librerias con `pip install -r requirements.txt`.

## 5. Siguientes 3 Pasos Inmediatos
1.  **Levantar el Entorno y Ejecutar Ingesta:** Asegurar el VENV en Python 3.12, instalar dependencias, colocar PDFs reales en `/data/candidatos/` y ejecutar `python ingest.py`.
2.  **Configurar Keys y Pruebas Unitarias Manuales:** Rellenar `.env` con las API keys reales (Groq/Gemini y Tavily). Levantar servidor (`uvicorn main:app --reload`) y usar el Swagger (`http://localhost:8000/docs`) para hacer pruebas de stress con "Fake News".
3.  **Refinamiento de Prompts (Tuning):** Dependiendo de las respuestas del paso 2, ajustar el `JUEZ_PROMPT` en `main.py` para asegurar que el modelo sea 100% estricto devolviendo el JSON requerido por el Frontend.
