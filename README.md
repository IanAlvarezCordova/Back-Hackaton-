# Backend - Asistente de Verificación Política (Fact-Checker)

Este proyecto es un backend construido con FastAPI, LangChain y ChromaDB que funciona como un oráculo de fact-checking político para las elecciones.

## ⚙️ Flujo Secuencial de Funcionamiento

El sistema opera bajo un enfoque de **Generación Aumentada por Recuperación (RAG)** y múltiples agentes para brindar la respuesta más objetiva posible. El flujo paso a paso es el siguiente:

### 1. Ingesta de Datos (Preparación)
Antes de poder responder preguntas, el sistema necesita conocimiento.
* Los scripts `ingest.py` y `youtube_ingest.py` leen documentos de texto (planes de gobierno) y videos de entrevistas desde la carpeta `/data`.
* Estos textos se convierten en vectores (números) utilizando el modelo de embeddings de **HuggingFace** (`all-MiniLM-L6-v2`).
* Los vectores se almacenan en una base de datos local llamada **ChromaDB** en la carpeta `/db`. Cada vector guarda *metadata* clave, como de qué candidato proviene la información.

### 2. Recepción de la Pregunta (El Usuario)
* El Frontend de React envía una solicitud `POST` al endpoint `/api/chat` con la duda del usuario (Ej. *"¿Es cierto que Yunda va a construir un tren volador?"*).

### 3. Agente Optimizador (Mejora de Búsqueda)
* El sistema le pide al LLM que re-escriba la pregunta del usuario en un formato amigable para motores de búsqueda (keywords precisas), eliminando ruido.

### 4. Agente Investigador Local (ChromaDB)
* El sistema busca en la base de datos vectorial local (`/db`) los fragmentos de texto o entrevistas que más se parezcan a la pregunta optimizada.
* Retorna los textos extraídos con la cita exacta del documento original.

### 5. Agente Investigador Web (Tavily)
* Simultáneamente, el sistema usa **Tavily** para buscar en la web en tiempo real.
* **Filtro de Confianza:** La búsqueda está restringida a dominios oficiales o periodísticos confiables (Tier 1: CNE, INEC. Tier 2: Ecuavisa, El Comercio).

### 6. Agente Juez (El Veredicto Final LLM)
* Toda la evidencia recolectada (Local + Web) se junta y se envía al modelo principal de Inteligencia Artificial (**Groq / Llama-3.1** o **Google Gemini**).
* El modelo evalúa la afirmación contra la evidencia siguiendo reglas estrictas (no mezclar candidatos, desmentir rumores si no constan en el plan).
* Retorna un objeto JSON con una **etiqueta de veracidad** (Ej. *Falso*, *Engañoso*, *Verdadero*), una **explicación** breve y las **fuentes citadas**.

### 7. Respuesta al Frontend
* El backend devuelve el JSON al Frontend, que renderiza la tarjeta del chat mostrando el veredicto y las pruebas para que el usuario tome su decisión final.

---

## 🚀 Despliegue Local

1. Instalar dependencias: `pip install -r requirements.txt`
2. Configurar variables de entorno en el archivo `.env`
3. (Opcional) Reconstruir la base de datos: `python ingest.py`
4. Levantar el servidor: `python -m uvicorn main:app --reload`
