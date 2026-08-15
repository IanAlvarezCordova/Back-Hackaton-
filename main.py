import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# LangChain Imports
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain_community.tools.tavily_search import TavilySearchResults

# Cargar variables de entorno
load_dotenv()

app = FastAPI(title="Backend Híbrido Fact-Checker Elecciones")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuración de Rutas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "db")

# Variables Globales
vectorstore = None
embeddings = None
tavily_tool = None

@app.on_event("startup")
async def startup_event():
    global vectorstore, embeddings, tavily_tool
    print("Inicializando Servidor y conectando a ChromaDB...")
    
    # Inicializar Base de Datos Local (Agente 1)
    try:
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        vectorstore = Chroma(persist_directory=DB_DIR, embedding_function=embeddings)
        print("[OK] Base de datos vectorial (ChromaDB) lista.")
    except Exception as e:
        print(f"Advertencia: No se pudo cargar ChromaDB. Error: {e}")

    # Inicializar Herramienta Web (Agente 2)
    if os.getenv("TAVILY_API_KEY") and os.getenv("TAVILY_API_KEY") != "TU_API_KEY_AQUI":
        # Filtramos dominios confiables (Trust Tiers ampliados)
        dominios_confiables = [
            "ecuadorchequea.com", "inec.gob.ec", "cne.gob.ec", "sri.gob.ec", "bce.fin.ec", "iadb.org", "cepal.org", # Tier 1
            "elcomercio.com", "eluniverso.com", "primicias.ec", "expreso.ec", "vistazo.com", "teleamazonas.com", "ecuavisa.com", "planv.com.ec" # Tier 2
        ]
        tavily_tool = TavilySearchResults(
            max_results=3
        )
        print("[OK] Herramienta Web (Tavily) lista.")
    else:
        print("Advertencia: TAVILY_API_KEY no configurada. La búsqueda web fallará.")

class ChatRequest(BaseModel):
    pregunta: str
    modelo: str = "gemini" 

# PROMPT DEL AGENTE 3 (EL JUEZ)
JUEZ_PROMPT = """
Eres PoliBot, un asistente experto en Fact-Checking Político de Ecuador.
Analiza la afirmación del usuario usando la evidencia proporcionada.
REGLA DE ORO: NO eres un tribunal humano infalible, eres una herramienta de contraste de datos. Usa lenguaje probabilístico y objetivo.
REGLA DE CONTAMINACIÓN CRUZADA (¡CRÍTICA!): El buscador a veces trae documentos de OTROS candidatos por error. Si el usuario pregunta por un candidato específico (Ej. Patricio Alarcón), DEBES IGNORAR COMPLETAMENTE cualquier evidencia de otros candidatos (Ej. Pabel Muñoz, Freile, etc). No los cites ni los menciones. Si toda la evidencia es de otros candidatos, dictamina 'Sin Información Suficiente'.

METODOLOGÍA DE PONDERACIÓN (TRUST TIERS):
* Nivel 1 (Máximo peso): Planes de Gobierno, Instituciones Oficiales (INEC, CNE, SRI, BID).
* Nivel 2 (Peso referencial): Medios de comunicación, Entrevistas en YouTube.
* Si un candidato no menciona algo en su plan, significa que "No consta en el plan oficial".

REGLAS DE ETIQUETADO (Elige una):
* Verdadero (Totalmente respaldado por Nivel 1)
* Parcialmente Sustentado (Esencia real pero falta un detalle técnico)
* Engañoso (Dato real pero usado con intención manipuladora)
* Falso (Contradice fuente oficial)
* Impreciso (Contradicciones en Nivel 2 o falta de Nivel 1)
* Sin Información Suficiente (Si no hay datos)

EVIDENCIA RECOLECTADA:
--- REPORTE LOCAL ---
{evidencia_local}

--- REPORTE WEB ---
{evidencia_web}

PREGUNTA DEL USUARIO:
{pregunta}

Debes responder ÚNICAMENTE con un objeto JSON válido con esta estructura exacta (sin formato markdown ni backticks):
{{
  "etiqueta": "Una de las opciones arriba",
  "explicacion": "Análisis conciso (Máximo 3 o 4 líneas). REGLA FAKE NEWS: Si el usuario pregunta por un rumor extremo o exageración (ej. vender el metro, 50,000 policías) y NO hay rastro de eso en su Plan de Gobierno, DEBES etiquetarlo como 'Falso' (es una mentira), NO como 'Sin Información'. Si la web (Nivel 2) lo menciona como rumor, desmiéntelo usando el Plan (Nivel 1). Inicia siempre con algo amigable como '¡Listo! Analizado...'",
  "fuentes_citadas": [
    {{"nombre": "Plan de Gobierno Oficial", "detalle": "Pág 12", "url": null}},
    {{"nombre": "Entrevista en YouTube", "detalle": "Minuto/Fuente", "url": "https://youtu.be/..."}}
  ]
}}
"""

prompt_template = PromptTemplate(
    input_variables=["evidencia_local", "evidencia_web", "pregunta"],
    template=JUEZ_PROMPT
)

@app.get("/api/candidatos")
async def get_candidatos(region: str = "Quito"):
    # Mock data ampliada para hacer match con CandidateCard (inglés o español)
    candidatos_db = {
        "Quito": [
            {"id": 1, "nombre": "Jorge Yunda", "name": "Jorge Yunda", "partido": "Pachakutik", "party": "Pachakutik", "foto": "https://ui-avatars.com/api/?name=Jorge+Yunda&background=0D8ABC&color=fff&size=150", "imageUrl": "https://ui-avatars.com/api/?name=Jorge+Yunda&background=0D8ABC&color=fff&size=150", "image": "https://ui-avatars.com/api/?name=Jorge+Yunda&background=0D8ABC&color=fff&size=150"},
            {"id": 2, "nombre": "Pedro Freile", "name": "Pedro Freile", "partido": "Alianza UIO", "party": "Alianza UIO", "foto": "https://ui-avatars.com/api/?name=Pedro+Freile&background=E53E3E&color=fff&size=150", "imageUrl": "https://ui-avatars.com/api/?name=Pedro+Freile&background=E53E3E&color=fff&size=150", "image": "https://ui-avatars.com/api/?name=Pedro+Freile&background=E53E3E&color=fff&size=150"},
            {"id": 3, "nombre": "Pabel Muñoz", "name": "Pabel Muñoz", "partido": "Revolución Ciudadana", "party": "Revolución Ciudadana", "foto": "https://ui-avatars.com/api/?name=Pabel+Muñoz&background=38A169&color=fff&size=150", "imageUrl": "https://ui-avatars.com/api/?name=Pabel+Muñoz&background=38A169&color=fff&size=150", "image": "https://ui-avatars.com/api/?name=Pabel+Muñoz&background=38A169&color=fff&size=150"},
            {"id": 4, "nombre": "Andrés Páez", "name": "Andrés Páez", "partido": "Sociedad Patriótica", "party": "Sociedad Patriótica", "foto": "https://ui-avatars.com/api/?name=Andres+Paez&background=D69E2E&color=fff&size=150", "imageUrl": "https://ui-avatars.com/api/?name=Andres+Paez&background=D69E2E&color=fff&size=150", "image": "https://ui-avatars.com/api/?name=Andres+Paez&background=D69E2E&color=fff&size=150"},
            {"id": 5, "nombre": "Luz Elena Coloma", "name": "Luz Elena Coloma", "partido": "CREO", "party": "CREO", "foto": "https://ui-avatars.com/api/?name=Luz+Elena+Coloma&background=805AD5&color=fff&size=150", "imageUrl": "https://ui-avatars.com/api/?name=Luz+Elena+Coloma&background=805AD5&color=fff&size=150", "image": "https://ui-avatars.com/api/?name=Luz+Elena+Coloma&background=805AD5&color=fff&size=150"}
        ],
        "Guayaquil": [
            {"id": 6, "nombre": "Cynthia Viteri", "name": "Cynthia Viteri", "partido": "PSC", "party": "PSC", "foto": "https://ui-avatars.com/api/?name=Cynthia+Viteri&background=ED64A6&color=fff&size=150", "imageUrl": "https://ui-avatars.com/api/?name=Cynthia+Viteri&background=ED64A6&color=fff&size=150", "image": "https://ui-avatars.com/api/?name=Cynthia+Viteri&background=ED64A6&color=fff&size=150"},
            {"id": 7, "nombre": "Aquiles Alvarez", "name": "Aquiles Alvarez", "partido": "Revolución Ciudadana", "party": "Revolución Ciudadana", "foto": "https://ui-avatars.com/api/?name=Aquiles+Alvarez&background=319795&color=fff&size=150", "imageUrl": "https://ui-avatars.com/api/?name=Aquiles+Alvarez&background=319795&color=fff&size=150", "image": "https://ui-avatars.com/api/?name=Aquiles+Alvarez&background=319795&color=fff&size=150"}
        ]
    }
    return candidatos_db.get(region, [])


@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    # ==========================================
    # INICIALIZAR LLM SOLICITADO
    # ==========================================
    try:
        if request.modelo.lower() == "groq":
            llm = ChatGroq(temperature=0, model_name="llama-3.1-8b-instant")
        else:
            llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash", temperature=0, google_api_key=os.getenv("GEMINI_API_KEY"), max_retries=0)
    except Exception as e:
        print(f"Error instanciando LLM: {e}")
        raise HTTPException(status_code=500, detail="Error instanciando el modelo LLM.")

    # ==========================================
    # AGENTE 0: OPTIMIZADOR DE CONSULTAS
    # ==========================================
    try:
        opt_prompt = f"Mejora esta pregunta para que un motor de búsqueda web encuentre la mejor información verificada. Retorna SOLO la consulta de búsqueda mejorada sin comillas. Pregunta: '{request.pregunta}'"
        search_query_msg = llm.invoke(opt_prompt)
        search_query = search_query_msg.content.strip().replace('"', '')
        print(f"Consulta optimizada: {search_query}")
    except Exception as e:
        print(f"Error en Optimizador: {e}")
        search_query = request.pregunta

    # ==========================================
    # AGENTE 1: INVESTIGADOR LOCAL
    # ==========================================
    evidencia_local = "NO_HAY_PROMESAS. No se encontraron documentos locales para esta afirmación."
    fuentes_locales = []
    
    if vectorstore:
        resultados_locales = vectorstore.similarity_search(search_query, k=8)
        if resultados_locales:
            textos = []
            for res in resultados_locales:
                nombre_archivo = res.metadata.get('file_name', res.metadata.get('source', 'Archivo Local'))
                candidato = res.metadata.get('candidato', '')
                if candidato and candidato != "Desconocido":
                    nombre_archivo = f"Candidato: {candidato} | Archivo: {nombre_archivo}"
                else:
                    nombre_archivo = f"Archivo: {nombre_archivo}"
                    
                pagina = res.metadata.get('page', '')
                if pagina:
                    nombre_archivo += f" (Pág {pagina})"
                fuente_vid = res.metadata.get('fuente', '')
                if fuente_vid:
                    nombre_archivo += f" - {fuente_vid}"
                url_meta = res.metadata.get('url', '')
                if url_meta:
                    nombre_archivo += f" - URL: {url_meta}"
                
                textos.append(f"[{nombre_archivo}]: {res.page_content}")
                fuentes_locales.append({"tipo": "Local", "archivo": nombre_archivo})
            
            evidencia_local = "\n".join(textos)

    # ==========================================
    # AGENTE 2: INVESTIGADOR WEB
    # ==========================================
    evidencia_web = "NO_HAY_DATOS. No se pudo buscar en la web o no hay internet."
    fuentes_web = []
    
    if tavily_tool:
        try:
            resultados_web = tavily_tool.invoke({"query": search_query})
            if resultados_web and isinstance(resultados_web, list):
                textos = []
                for res in resultados_web:
                    url = res.get("url", "URL Desconocida")
                    contenido = res.get("content", "")
                    
                    # Asignar el Tier programáticamente como diccionario
                    tier_label = "[TIER DESCONOCIDO]"
                    tier1_domains = ["ecuadorchequea.com", "inec.gob.ec", "cne.gob.ec", "sri.gob.ec", "bce.fin.ec", "iadb.org", "cepal.org"]
                    tier2_domains = ["elcomercio.com", "eluniverso.com", "primicias.ec", "expreso.ec", "vistazo.com", "teleamazonas.com", "ecuavisa.com", "planv.com.ec"]
                    
                    if any(d in url for d in tier1_domains):
                        tier_label = "[TIER 1 - MÁXIMA CONFIABILIDAD]"
                    elif any(d in url for d in tier2_domains):
                        tier_label = "[TIER 2 - REFERENCIA PERIODÍSTICA]"
                        
                    textos.append(f"[Fuente Web {tier_label} - URL: {url}]: {contenido}")
                    fuentes_web.append({"tipo": "Web", "url": url, "tier": tier_label})
                
                if textos:
                    evidencia_web = "\n".join(textos)
                else:
                    evidencia_web = "NO_HAY_DATOS. La búsqueda web en dominios confiables no arrojó resultados."
        except Exception as e:
            evidencia_web = f"Error en búsqueda web: {str(e)}"

    # Unir fuentes para el Frontend
    todas_las_fuentes = fuentes_locales + fuentes_web

    # ==========================================
    # AGENTE 3: JUEZ PONDERADOR (LLM)
    # ==========================================
    try:
        chain = prompt_template | llm
        respuesta = chain.invoke({
            "evidencia_local": evidencia_local,
            "evidencia_web": evidencia_web,
            "pregunta": request.pregunta
        })
        
        import json
        texto_respuesta = respuesta.content if hasattr(respuesta, 'content') else respuesta
        
        # Limpiar formato markdown si el LLM lo añade
        if texto_respuesta.startswith("```json"):
            texto_respuesta = texto_respuesta[7:-3]
        elif texto_respuesta.startswith("```"):
            texto_respuesta = texto_respuesta[3:-3]
            
        try:
            json_respuesta = json.loads(texto_respuesta.strip())
        except Exception as e:
            print(f"Error parseando JSON: {e}. Respuesta cruda: {texto_respuesta}")
            json_respuesta = {
                "etiqueta": "Error", 
                "explicacion": texto_respuesta, 
                "fuentes_citadas": todas_las_fuentes
            }
            
        return json_respuesta
        
    except Exception as e:
        print(f"Error procesando Juez LLM: {e}")
        raise HTTPException(status_code=500, detail=str(e))
