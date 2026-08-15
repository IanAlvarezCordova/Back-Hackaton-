import os
from dotenv import load_dotenv
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs

# Cargar variables de entorno
load_dotenv()

# Configuracion de ChromaDB
DB_DIR = os.path.join(os.path.dirname(__file__), "db")

# Lista de URLs de Youtube de Debates/Entrevistas (Agrega las tuyas aqui)
YOUTUBE_URLS = [
    
    {
        "url": "https://www.youtube.com/watch?v=2mlTS34Qno8",
        "fuente": "Entrevista profunda - BN Periodismo",
        "candidato": "Jorge Yunda",
        "fecha": "2022"
    },
    {
        "url": "https://www.youtube.com/watch?v=-7MNVrmnrEM",
        "fuente": "Entrevista - Radio Sucesos 101.7 FM",
        "candidato": "Jorge Yunda",
        "fecha": "2022"
    },
    {
        "url": "https://www.youtube.com/watch?v=I3YSRitARbQ",
        "fuente": "Castigo Divino - La Posta",
        "candidato": "Jorge Yunda",
        "fecha": "2019"
    },
    {
        "url": "https://www.youtube.com/watch?v=BMlVwmN7Egk",
        "fuente": "Entrevista - Teleamazonas",
        "candidato": "Jorge Yunda",
        "fecha": "2019"
    },
    {
        "url": "https://www.youtube.com/watch?v=wMAOQOHQnFg",
        "fuente": "Debate de candidatos a la Alcaldía de Quito",
        "candidato": "Jorge Yunda",
        "fecha": "2023"
    },
    {
        "url": "https://www.youtube.com/watch?v=8hQxdeR-so8",
        "fuente": "Otro Relato - Radio Pichincha",
        "candidato": "Jorge Yunda",
        "fecha": "2023"
    },
    {
        "url": "https://www.youtube.com/watch?v=mc7Vl861Lxo",
        "fuente": "Entrevista - Teleamazonas",
        "candidato": "Jorge Yunda",
        "fecha": "2023"
    },
    {
        "url": "https://www.youtube.com/watch?v=vCS05EMKH6E",
        "fuente": "Entrevista / Programa completo - Ecuadorinmediato",
        "candidato": "Jorge Yunda",
        "fecha": "2021"
    },
    {
        "url": "https://www.youtube.com/watch?v=YCY2Vv-yWT0",
        "fuente": "Entrevista - Teleamazonas",
        "candidato": "Jorge Yunda",
        "fecha": "2020"
    }
]

def extract_video_id(url):
    """Extrae el ID del video de una URL de YouTube"""
    parsed_url = urlparse(url)
    if parsed_url.hostname == 'youtu.be':
        return parsed_url.path[1:]
    if parsed_url.hostname in ('www.youtube.com', 'youtube.com'):
        if parsed_url.path == '/watch':
            p = parse_qs(parsed_url.query)
            return p['v'][0]
    return None

def process_youtube_videos():
    if not YOUTUBE_URLS:
        print("[!] No hay URLs configuradas en YOUTUBE_URLS.")
        return

    print("Cargando modelo de embeddings...")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    vectorstore = Chroma(persist_directory=DB_DIR, embedding_function=embeddings)
    
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

    for item in YOUTUBE_URLS:
        url = item["url"]
        fuente = item.get("fuente", "YouTube")
        candidato = item.get("candidato", "Desconocido")
        fecha = item.get("fecha", "Desconocida")
        
        video_id = extract_video_id(url)
        if not video_id:
            print(f"[!] URL invalida: {url}")
            continue
            
        print(f"-> Descargando transcripcion: {url}")
        try:
            # Instanciar la API
            api = YouTubeTranscriptApi()
            # Obtener transcripcion en español o auto-generada
            transcript_list = api.list(video_id)
            try:
                transcript = transcript_list.find_transcript(['es']).fetch()
            except:
                # Si no hay subtitulos manuales, intentar buscar generados automaticamente
                transcript = transcript_list.find_generated_transcript(['es']).fetch()

            # La API devuelve objetos en nuevas versiones, o diccionarios en antiguas
            full_text = " ".join([t['text'] if isinstance(t, dict) else t.text for t in transcript])
            
            # Crear documento de LangChain agregando fecha y fuente al contexto
            doc = Document(
                page_content=full_text, 
                metadata={
                    "source_type": "entrevista", 
                    "url": url, 
                    "file_name": f"YouTube-{video_id}",
                    "fuente": fuente,
                    "candidato": candidato,
                    "fecha": fecha
                }
            )
            chunks = text_splitter.split_documents([doc])
            
            if chunks:
                vectorstore.add_documents(chunks)
                print(f"  [OK] Se guardaron {len(chunks)} fragmentos de video en la base de datos.")
            else:
                print(f"  [WARNING] Transcripcion vacia para {url}")
                
        except Exception as e:
            print(f"  [ERROR] No se pudo procesar el video {url}. Error: {e}")

if __name__ == "__main__":
    print("=== INICIANDO INGESTA DE YOUTUBE ===")
    process_youtube_videos()
    print("=== COMPLETADO ===")
