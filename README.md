# JARVIS GenAI RAG Document Assistant

A full-stack **Retrieval-Augmented Generation (RAG)** document assistant with a futuristic glassmorphic **GitHub Pages** frontend (`index.html`) connected to a **FastAPI** backend (`rag_backend.py`) powered by **Groq** (`llama-3.3-70b-versatile`) and hosted on **Render**.

## Key Features

- **Document Chunking:** Uses LangChain's `RecursiveCharacterTextSplitter` (600-character chunks, 50-character overlap) to split `.txt`, `.md`, and `.csv` uploads into queryable context.
- **Grounded Groq Q&A:** Answers questions using the active document context via the official `groq` Python SDK (`GROQ_MODEL`, defaulting to `llama-3.3-70b-versatile`).
- **Auto-Wake Render Client:** Automatically pings `/health` and retries on load with a live status pill, elapsed-time wake banner, and Retry button—no need to open Render manually.
- **Safe Chat UI:** Uses `textContent` rendering, loading states, document chunk indicator, and a clear/reset control.

## API Endpoints

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the JARVIS HUD frontend (`index.html`) |
| `GET` | `/api/info` | Service metadata |
| `GET` | `/health` | Lightweight health check for Render & uptime monitors |
| `GET` | `/status` | Current loaded document name, chunk count, provider, and model |
| `POST` | `/upload-doc` | Upload and chunk a UTF-8 text document |
| `DELETE` | `/reset-doc` | Clear the in-memory document store |
| `POST` | `/chat` | Ask a question grounded in the uploaded document |

## Avoiding Render Cold Starts

1. **Built-in auto-wake:** Opening `index.html` automatically wakes the Render backend via `/health` and syncs document state via `/status`.
2. **Fast minimal build:** `requirements.txt` contains only the 6 required backend packages, cutting Render build and restart times dramatically.
3. **Optional keep-alive ping:**
   - Set the GitHub repository variable `BACKEND_HEALTH_URL` under **Settings → Secrets and variables → Actions → Variables** to `<your-render-url>/health` for `.github/workflows/keep-alive.yml`.
   - For more reliable timing than GitHub Actions cron, add `<your-render-url>/health` to UptimeRobot or cron-job.org every 10–14 minutes.

## Local Development

```bash
pip install -r requirements.txt
# Set GROQ_API_KEY in your environment first
uvicorn rag_backend:app --reload
```

Then open `index.html` in your browser (point `API_URL` in `index.html` to your local server address for local testing).

## Project Structure

```text
rag_backend.py      # FastAPI backend & Groq API integration
index.html          # Glassmorphic JARVIS HUD frontend with auto-wake
requirements.txt    # Minimal UTF-8 Python dependencies
Procfile            # Render start command
render.yaml         # Render Blueprint with /health check
.github/workflows/  # Optional 14-minute keep-alive workflow
README.md           # Documentation
```
