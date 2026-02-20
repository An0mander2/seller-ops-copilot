from fastapi import APIRouter, HTTPException, Request

from models.schemas import ChatRequest, ChatResponse
from services.chat_service import chat_service

router = APIRouter()

MAX_QUESTION_LENGTH = 4000
MAX_CONVERSATION_MESSAGES = 50


@router.post("/chat", response_model=ChatResponse)
def chat(request: Request, req: ChatRequest):
    """RAG chat with seller context and KB citations; returns answer, citations, action, meta."""
    request_id = getattr(request.state, "request_id", None) or "unknown"

    user_question = (req.user_question or "").strip()
    if not user_question:
        raise HTTPException(
            status_code=400,
            detail="Please provide a question. The question cannot be empty.",
        )
    if len(user_question) > MAX_QUESTION_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Question is too long. Please use {MAX_QUESTION_LENGTH} characters or fewer.",
        )
    conversation = req.conversation or []
    if len(conversation) > MAX_CONVERSATION_MESSAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Too many messages in conversation. Please send at most {MAX_CONVERSATION_MESSAGES} messages.",
        )

    try:
        return chat_service.run(
            conversation=conversation,
            seller_context=req.seller_context or {},
            user_question=user_question,
            request_id=request_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
