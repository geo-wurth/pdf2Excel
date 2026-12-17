"""FastAPI backend application for the web interface."""
import uuid
from pathlib import Path
from typing import Dict, Any
from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import io

from app.pipeline.processor import PdfQuestionProcessor

app = FastAPI(title="PDF to Excel Question Converter")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).parent / "static"
processor = PdfQuestionProcessor()

# In-memory storage for active sessions/downloads
sessions: Dict[str, Dict[str, Any]] = {}


@app.get("/", response_class=HTMLResponse)
async def get_index():
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Index HTML not found")
    return index_path.read_text(encoding="utf-8")


@app.post("/api/process")
async def process_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Apenas arquivos PDF são suportados.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")

    session_id = str(uuid.uuid4())

    try:
        result = processor.process(
            source=content,
            filename=file.filename
        )

        # Store artifacts in session
        report = result["report"]
        sessions[session_id] = {
            "filename": file.filename,
            "excel_bytes": result["excel_bytes"],
            "report_md": report.to_markdown(),
            "report_json": report.to_json(),
        }

        return {
            "session_id": session_id,
            "filename": file.filename,
            "report": report.to_dict(),
            "questions": [q.to_dict() for q in result["questions"]],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro no processamento do PDF: {str(e)}")


@app.get("/api/download/excel")
async def download_excel(session_id: str = Query(...)):
    session = sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Sessão expirada ou inválida.")

    excel_bytes = session["excel_bytes"]
    base_name = Path(session["filename"]).stem
    filename = f"{base_name}_questoes.xlsx"

    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@app.get("/api/download/report-md")
async def download_report_md(session_id: str = Query(...)):
    session = sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Sessão expirada ou inválida.")

    content = session["report_md"]
    base_name = Path(session["filename"]).stem
    filename = f"{base_name}_relatorio.md"

    return Response(
        content=content.encode("utf-8"),
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@app.get("/api/download/report-json")
async def download_report_json(session_id: str = Query(...)):
    session = sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Sessão expirada ou inválida.")

    content = session["report_json"]
    base_name = Path(session["filename"]).stem
    filename = f"{base_name}_relatorio.json"

    return Response(
        content=content.encode("utf-8"),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
