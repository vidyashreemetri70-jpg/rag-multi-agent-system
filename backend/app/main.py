
import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# ==========================================
# APP CONFIGURATION
# ==========================================

app = FastAPI(
    title="AI Knowledge Retrieval Platform",
    version="1.0.0"
)

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv"
}


# ==========================================
# CORS
# ==========================================

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "https://fancy-pasca-877a94.netlify.app"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_URL,
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================
# REQUEST MODEL
# ==========================================

class QueryRequest(BaseModel):
    query: str


# ==========================================
# HOME
# ==========================================

@app.get("/")
def home():
    return {
        "message": "RAG Knowledge Retrieval Platform is running"
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
def health():
    return {
        "status": "OK"
    }


# ==========================================
# DOCUMENT UPLOAD
# ==========================================

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):

    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()

    if not original_name or extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX, TXT and CSV files are supported."
        )

    temp_path = None
    file_size = 0

    try:
        # Save in small pieces instead of loading the
        # complete uploaded file into memory.

        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=extension,
            prefix="upload_",
            dir=UPLOAD_DIR,
            delete=False
        ) as temp_file:

            temp_path = Path(temp_file.name)

            while True:
                content = await file.read(1024 * 1024)

                if not content:
                    break

                file_size += len(content)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File is too large. Maximum size is 10 MB."
                    )

                temp_file.write(content)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        # Import document processing only when uploading.
        from app.document_processor import extract_text, clean_text
        from app.chunking import chunk_text
        from app.embeddings import create_embeddings
        from app.vector_store import add_documents

        text = extract_text(str(temp_path))
        text = clean_text(text)

        if not text:
            raise HTTPException(
                status_code=400,
                detail="No readable text was found in the file."
            )

        chunks = chunk_text(text)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No text chunks could be created."
            )

        embeddings = create_embeddings(chunks)

        add_documents(
            chunks,
            embeddings,
            document_name=original_name,
            file_type=extension.replace(".", "")
        )

        return {
            "message": "File uploaded and indexed successfully",
            "filename": original_name,
            "file_type": extension.replace(".", ""),
            "chunks": len(chunks)
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Document processing failed. Please check the server logs."
        )

    finally:
        await file.close()

        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)


# ==========================================
# QUERY
# ==========================================

@app.post("/query")
def query(request: QueryRequest):

    user_query = request.query.strip()

    if not user_query:
        raise HTTPException(
            status_code=400,
            detail="Please enter a question."
        )

    try:
        # Load the query system only when required.
        from app.orchestrator import process_query

        return process_query(user_query)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Query processing failed. Please check the server logs."
        )


# ==========================================
# CONVERSATION MEMORY
# ==========================================

@app.get("/memory")
def memory():

    from app.conversation_memory_agent import get_memory

    return {
        "conversation_memory": get_memory()
    }


# ==========================================
# CLEAR CONVERSATION MEMORY
# ==========================================

@app.get("/memory/clear")
def clear_memory_data():

    from app.conversation_memory_agent import clear_memory

    clear_memory()

    return {
        "message": "Conversation memory cleared successfully"
    }


# ==========================================
# SPEECH TO TEXT
# ==========================================

@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):

    temp_path = None

    try:
        suffix = Path(file.filename or "audio.webm").suffix or ".webm"

        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=suffix,
            dir=UPLOAD_DIR,
            delete=False
        ) as temp_file:

            temp_path = Path(temp_file.name)
            file_size = 0

            while True:
                content = await file.read(1024 * 1024)

                if not content:
                    break

                file_size += len(content)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Audio file is too large."
                    )

                temp_file.write(content)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Audio file is empty."
            )

        # Whisper is imported only when this endpoint is used.
        from app.speech_to_text import transcribe_audio

        text = transcribe_audio(str(temp_path))

        return {
            "text": text
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Audio transcription failed. Please check server logs."
        )

    finally:
        await file.close()

        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)


# ==========================================
# ANALYTICS HELPER
# ==========================================

def get_analytics_module():

    from app import query_analytics

    return query_analytics


# ==========================================
# ALL ANALYTICS
# ==========================================

@app.get("/analytics")
def analytics():

    module = get_analytics_module()

    return {
        "analytics": module.get_analytics()
    }


# ==========================================
# ANALYTICS SUMMARY
# ==========================================

@app.get("/analytics/summary")
def analytics_summary():

    return get_analytics_module().get_analytics_summary()


# ==========================================
# KNOWLEDGE GAPS
# ==========================================

@app.get("/analytics/knowledge-gaps")
def knowledge_gaps():

    return {
        "knowledge_gaps":
            get_analytics_module().detect_knowledge_gaps()
    }


# ==========================================
# QUERY TYPE STATISTICS
# ==========================================

@app.get("/analytics/query-types")
def query_type_statistics():

    return {
        "query_type_statistics":
            get_analytics_module().get_query_type_statistics()
    }


# ==========================================
# DOMAIN STATISTICS
# ==========================================

@app.get("/analytics/domains")
def domain_statistics():

    return {
        "domain_statistics":
            get_analytics_module().get_domain_statistics()
    }


# ==========================================
# COMMON QUERIES
# ==========================================

@app.get("/analytics/common-queries")
def common_queries():

    return {
        "common_queries":
            get_analytics_module().get_common_queries()
    }


# ==========================================
# LOW CONFIDENCE QUERIES
# ==========================================

@app.get("/analytics/low-confidence")
def low_confidence_queries():

    return {
        "low_confidence_queries":
            get_analytics_module().get_low_confidence_queries()
    }


# ==========================================
# RETRIEVAL STATISTICS
# ==========================================

@app.get("/analytics/retrieval")
def retrieval_statistics():

    return get_analytics_module().get_retrieval_statistics()


# ==========================================
# DAILY STATISTICS
# ==========================================

@app.get("/analytics/daily")
def daily_statistics():

    return {
        "daily_statistics":
            get_analytics_module().get_daily_statistics()
    }


# ==========================================
# COMPLETE ANALYTICS REPORT
# ==========================================

@app.get("/analytics/report")
def analytics_report():

    return get_analytics_module().get_analytics_report()
