"""Pydantic schemas for AI Career Assistant Chat."""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str


class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="User question or prompt")
    conversation_history: Optional[List[ChatMessage]] = Field(default=[], description="Recent messages in thread")
    context_role: Optional[str] = Field(default=None, description="Optional target role context")


class AIChatResponse(BaseModel):
    response: str
    suggested_followups: List[str] = []
    user_context_used: Dict[str, str] = {}
