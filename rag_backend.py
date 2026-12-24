import os
import traceback
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from groq import Groq
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "index.html"
ASSISTANT_FILE = BASE_DIR / "assistant.html"

app = FastAPI(
    title="JARVIS GenAI RAG Assistant API",
    description="FastAPI backend serving the JARVIS landing page, assistant UI, and grounded Q&A via Groq.",
    version="2.3.0",
)

# allow_credentials must be False when allow_origins is ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
api_key = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=api_key) if api_key else None

# In-memory document store
document_chunks: list[str] = []
active_filename: str | None = None


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)


@app.get("/", include_in_schema=False)
@app.get("/index.html", include_in_schema=False)
def serve_landing():
    """Serve the JARVIS landing page directly from Render."""
    if INDEX_FILE.exists():
        return FileResponse(INDEX_FILE)
    return read_api_info()


@app.get("/assistant", include_in_schema=False)
@app.get("/assistant.html", include_in_schema=False)
def serve_assistant():
    """Serve the interactive JARVIS RAG assistant UI."""
    if ASSISTANT_FILE.exists():
        return FileResponse(ASSISTANT_FILE)
    return serve_landing()


@app.get("/api/info")
def read_api_info():
    return {
        "service": "JARVIS GenAI RAG Assistant API",
        "version": app.version,
        "provider": "groq",
        "status": "live",
        "model": GROQ_MODEL,
        "health": "/health",
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    """Lightweight endpoint for Render health checks and uptime keep-alive pings."""
    return {"status": "ok", "provider": "groq", "api_key_configured": bool(client)}


@app.get("/status")
def get_status():
    return {
        "document_loaded": bool(document_chunks),
        "filename": active_filename,
        "chunk_count": len(document_chunks),
        "provider": "groq",
        "model": GROQ_MODEL,
    }


@app.delete("/reset-doc")
def reset_document():
    global document_chunks, active_filename
    document_chunks = []
    active_filename = None
    return {"status": "success", "message": "Knowledge base cleared."}


@app.post("/upload-doc")
async def upload_document(file: UploadFile = File(...)):
    global document_chunks, active_filename
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        text = content.decode("utf-8", errors="ignore").strip()
        if not text:
            raise HTTPException(status_code=400, detail="No readable UTF-8 text found in file.")

        text_splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=50)
        chunks = text_splitter.split_text(text)

        document_chunks = chunks
        active_filename = file.filename
        return {
            "status": "success",
            "filename": active_filename,
            "chunk_count": len(chunks),
            "message": f"Successfully indexed {len(chunks)} chunks from {file.filename}.",
        }
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat")
def chat_with_docs(request: QueryRequest):
    if not client:
        raise HTTPException(
            status_code=503,
            detail="GROQ_API_KEY is not configured on the server.",
        )

    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        context = "\n\n".join(document_chunks) if document_chunks else "No documents uploaded yet."
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are JARVIS, a concise and grounded document assistant. "
                        "Answer the user's question using the provided context when available. "
                        "If the context does not contain the answer, say so clearly."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {question}",
                },
            ],
            temperature=0.3,
        )
        answer = completion.choices[0].message.content if completion.choices else None
        return {
            "answer": answer or "No response text returned.",
            "sources_used": len(document_chunks),
            "filename": active_filename,
            "model": GROQ_MODEL,
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
