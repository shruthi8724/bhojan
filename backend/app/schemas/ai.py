from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AmmuChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[int] = None


class AIMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: str
    content: str
    structured_payload: Optional[Dict[str, object]] = None
    retrieved_context_summary: Optional[Dict[str, object]] = None
    ai_provider: str
    is_fallback: bool
    created_at: datetime


class AmmuChatResponse(BaseModel):
    conversation_id: int
    user_message: AIMessageOut
    ammu_reply: AIMessageOut
    ai_status_badge: str


class AIConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    title: str
    context_type: str
    related_recipe_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    messages: List[AIMessageOut] = Field(default_factory=list)


class CopilotStartRequest(BaseModel):
    recipe_id: int
    servings: int = Field(default=2, ge=1, le=20)


class CopilotAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    current_step: Optional[int] = Field(default=None, ge=1)


class CopilotStepUpdateRequest(BaseModel):
    current_step: int = Field(ge=1)
    status: Optional[str] = None
    notes: Optional[str] = None


class CookingSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    household_id: int
    recipe_id: int
    servings: int
    current_step: int
    status: str
    active_timers: List[dict]
    notes: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
