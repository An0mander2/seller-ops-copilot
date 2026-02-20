import logging
import traceback

from fastapi import APIRouter, HTTPException

from models.schemas import IngestResponse
from services.ingest_service import NoMarkdownFilesError, ingest_service

router = APIRouter()
log = logging.getLogger(__name__)


@router.post("/ingest", response_model=IngestResponse)
def ingest():
    """Read markdown from data/kb, chunk, embed, store in Chroma. Returns chunk count and fallback_used."""
    try:
        n, fallback_used = ingest_service.run()
        return IngestResponse(chunks_ingested=n, fallback_used=fallback_used)
    except NoMarkdownFilesError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        traceback.print_exc()
        detail = f"{type(e).__name__}: {e}"
        raise HTTPException(status_code=500, detail=detail)
