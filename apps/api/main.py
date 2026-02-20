import logging
import traceback
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from config import settings
from routers import api_router
from services.chroma_store import get_chroma_count
from services.keyword_store import get_retrieval_mode, has_kb_chunks

log = logging.getLogger(__name__)


def _kb_ready() -> bool:
    mode = get_retrieval_mode()
    if mode == "keyword":
        return has_kb_chunks()
    return get_chroma_count() > 0


app = FastAPI(title="seller-ops-copilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow any origin so browser fetch from app works
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request.state.request_id = getattr(request.state, "request_id", None) or uuid.uuid4().hex
    response = await call_next(request)
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    request_id = getattr(request.state, "request_id", None) or "unknown"
    errors = exc.errors()
    messages = []
    for e in errors:
        loc = ".".join(str(x) for x in e.get("loc", []) if x != "body")
        msg = e.get("msg", "Invalid value")
        if loc:
            messages.append(f"{loc}: {msg}")
        else:
            messages.append(msg)
    detail = " ".join(messages) if messages else "Request validation failed. Check your input and try again."
    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "request_id": request_id,
            "detail": detail,
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    request_id = getattr(request.state, "request_id", None) or "unknown"
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "http_error",
            "request_id": request_id,
            "detail": exc.detail,
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", None) or "unknown"
    log.exception(
        "Unhandled exception request_id=%s path=%s: %s\n%s",
        request_id,
        request.url.path,
        exc,
        traceback.format_exc(),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "request_id": request_id,
            "exception_type": type(exc).__name__,
            "message": str(exc) or "Internal server error",
            "hint": "Check server logs for request_id to see full traceback.",
        },
    )


app.include_router(api_router)


@app.get("/health")
def health():
    mode = get_retrieval_mode()
    return {
        "ok": True,
        "kb_ready": _kb_ready(),
        "retrieval_mode": mode,
        "provider": settings.embeddings_provider,
    }
