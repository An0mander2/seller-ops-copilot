from fastapi import APIRouter

from .chat import router as chat_router
from .ingest import router as ingest_router
from .insights import router as insights_router
from .seed import router as seed_router

api_router = APIRouter()
api_router.include_router(seed_router)
api_router.include_router(ingest_router)
api_router.include_router(insights_router)
api_router.include_router(chat_router)

__all__ = ["api_router"]
