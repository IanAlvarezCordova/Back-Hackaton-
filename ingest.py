import os
import glob
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

# Cargar variables de entorno
load_dotenv()

# Rutas de las carpetas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_CANDIDATOS_DIR = os.path.join(BASE_DIR, "data", "candidatos")
DATA_OFICIAL_DIR = os.path.join(BASE_DIR, "data", "oficial")
DB_DIR = os.path.join(BASE_DIR, "db")

# Crear carpetas si no existen
os.makedirs(DATA_CANDIDATOS_DIR, exist_ok=True)
os.makedirs(DATA_OFICIAL_DIR, exist_ok=True)
os.makedirs(DB_DIR, exist_ok=True)

# 1. Configurar modelo de Embeddings (Gratuito y Local)
print("Cargando modelo de embeddings...")
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# 2. Inicializar ChromaDB (Base de datos vectorial)
vectorstore = Chroma(persist_directory=DB_DIR, embedding_function=embeddings)

# 3. Configurar el Text Splitter (Para dividir textos largos)
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
    is_separator_regex=False,
)

def process_directory(directory_path, source_type):
    """Lee todos los PDFs y TXTs de una carpeta y los guarda en ChromaDB con metadatos."""
    print(f"\nProcesando carpeta: {directory_path} (Tipo: {source_type})")
    
    # Buscar archivos PDF y TXT
    files = glob.glob(os.path.join(directory_path, "*.pdf")) + glob.glob(os.path.join(directory_path, "*.txt"))
    
    if not files:
        print(f"No se encontraron archivos en {directory_path}")
        return

    for file_path in files:
        print(f"  -> Leyendo: {os.path.basename(file_path)}")
        
        # Cargar el documento dependiendo de la extensión
        if file_path.endswith('.pdf'):
            loader = PyPDFLoader(file_path)
        else:
            loader = TextLoader(file_path, encoding='utf-8')
            
        docs = loader.load()
        
        # Dividir en fragmentos
        chunks = text_splitter.split_documents(docs)
        
        # Inyectar metadatos a cada fragmento
        for chunk in chunks:
            chunk.metadata["source_type"] = source_type
            filename = os.path.basename(file_path)
            chunk.metadata["file_name"] = filename
            candidato_name = os.path.splitext(filename)[0].replace("_", " ").title()
            chunk.metadata["candidato"] = candidato_name
            
        if chunks:
            # Guardar en ChromaDB
            vectorstore.add_documents(chunks)
            print(f"  [OK] Se guardaron {len(chunks)} fragmentos en la base de datos.")
        else:
            print(f"  [WARNING] No se encontraron textos validos para procesar.")

if __name__ == "__main__":
    print("=== INICIANDO INGESTA DE DATOS ===")
    
    # Procesar promesas de candidatos
    process_directory(DATA_CANDIDATOS_DIR, source_type="candidatos")
    
    # Procesar datos oficiales (INEC, SERCOP, etc.)
    process_directory(DATA_OFICIAL_DIR, source_type="oficial")
    
    print("\n=== INGESTA COMPLETADA EXITOSAMENTE ===")
    print(f"Los datos vectoriales se han guardado en: {DB_DIR}")
