
import os
import tempfile
import logging
from pathlib import Path

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Query
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# ==========================================
# LOGGING
# ==========================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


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

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf", ".docx", ".txt", ".csv"
}


# ==========================================
# SESSION VALIDATION
# ==========================================

def validate_session_id(session_id):
    session_id = str(session_id).strip()

    if not session_id or len(session_id) > 128:
        raise HTTPException(
            status_code=400,
            detail="A valid session ID is required."
        )

    return session_id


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
    session_id: str = "default"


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
    return {"status": "OK"}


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

        # Lazy imports
        from app.document_processor import extract_text, clean_text
        from app.chunker import chunk_text
        from app.embeddings import create_embeddings
        from app.vector_store import add_documents

        text = clean_text(extract_text(str(temp_path)))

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

        if len(embeddings) != len(chunks):
            raise ValueError("Embedding count does not match chunk count.")

        add_documents(
            chunks,
            embeddings,
            document_name=original_name,
            file_type=extension.lstrip(".")
        )

        return {
            "message": "File uploaded and indexed successfully",
            "filename": original_name,
            "file_type": extension.lstrip("."),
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
        logger.exception("Document processing failed")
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
    session_id = validate_session_id(request.session_id)

    if not user_query:
        raise HTTPException(
            status_code=400,
            detail="Please enter a question."
        )

    try:
        from app.orchestrator import process_query

        return process_query(
            user_query,
            session_id=session_id
        )

    except Exception:
        logger.exception("Query processing failed")
        raise HTTPException(
            status_code=500,
            detail="Query processing failed. Please check the server logs."
        )


# ==========================================
# CONVERSATION MEMORY
# ==========================================

@app.get("/memory")
def memory(
    session_id: str = Query(default="default", min_length=1, max_length=128)
):
    session_id = validate_session_id(session_id)

    from app.conversation_memory_agent import get_memory

    return {
        "conversation_memory": get_memory(session_id=session_id)
    }


# ==========================================
# CLEAR CONVERSATION MEMORY
# ==========================================

@app.post("/memory/clear")
@app.get("/memory/clear")
def clear_memory_data(
    session_id: str = Query(default="default", min_length=1, max_length=128)
):
    session_id = validate_session_id(session_id)

    from app.conversation_memory_agent import clear_memory
    from app.orchestrator import pending_queries

    clear_memory(session_id=session_id)
    pending_queries.pop(session_id, None)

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
        suffix = Path(file.filename or "audio.webm").suffix.lower()

        if not suffix:
            suffix = ".webm"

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

        from app.speech_to_text import transcribe_audio

        text = transcribe_audio(str(temp_path))

        return {"text": text}

    except HTTPException:
        raise

    except Exception:
        logger.exception("Audio transcription failed")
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
    return {
        "analytics": get_analytics_module().get_analytics()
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
