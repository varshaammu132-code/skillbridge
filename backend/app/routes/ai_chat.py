"""AI Career Assistant Chat route."""
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.database.mongodb import get_db
from app.schemas.ai_chat import AIChatRequest, AIChatResponse
from app.services.ai_chat_service import handle_user_chat
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/ai", tags=["AI Career Assistant"])


def _require_db(db: Database) -> Database:
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable")
    return db


@router.post("/chat", response_model=AIChatResponse, summary="Chat with context-aware AI Career Navigator")
async def chat_with_career_assistant(
    payload: AIChatRequest,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    db = _require_db(db)
    history_dicts = [m.model_dump() for m in payload.conversation_history]
    return await handle_user_chat(
        db=db,
        user_id=current_user["id"],
        message=payload.message,
        conversation_history=history_dicts,
        context_role=payload.context_role,
    )
