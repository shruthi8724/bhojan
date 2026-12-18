from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_household, get_current_user
from app.models.ai import AIConversation
from app.models.household import Household
from app.models.user import User
from app.schemas.ai import AIConversationOut, AIMessageOut, AmmuChatRequest, AmmuChatResponse
from app.services.ammu_agent import chat_with_ammu

router = APIRouter(prefix="/ammu", tags=["AMMU — Conversational Kitchen Assistant"])


@router.get("/status")
def ammu_status(current_user: User = Depends(get_current_user)) -> dict:
    return {
        "assistant_name": settings.ASSISTANT_NAME,
        "app_name": settings.APP_NAME,
        "ai_enabled": settings.ai_enabled,
        "configured_provider": settings.LLM_PROVIDER,
        "configured_model": settings.LLM_MODEL if settings.ai_enabled else "deterministic_kitchen_twin_rag",
        "mode": "llm_enhanced" if settings.ai_enabled else "deterministic_fallback",
    }


@router.post("/chat", response_model=AmmuChatResponse)
def talk_to_ammu(
    payload: AmmuChatRequest,
    household: Household = Depends(get_current_household),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AmmuChatResponse:
    conv, user_msg, ammu_msg = chat_with_ammu(
        db=db,
        household=household,
        user_id=current_user.id,
        message=payload.message,
        conversation_id=payload.conversation_id,
    )
    badge = (
        f"AMMU ({ammu_msg.ai_provider})"
        if not ammu_msg.is_fallback
        else "AMMU (Kitchen Twin Grounded Fallback — No LLM API key configured)"
    )
    return AmmuChatResponse(
        conversation_id=conv.id,
        user_message=AIMessageOut.model_validate(user_msg),
        ammu_reply=AIMessageOut.model_validate(ammu_msg),
        ai_status_badge=badge,
    )


@router.get("/conversations", response_model=List[AIConversationOut])
def list_conversations(
    household: Household = Depends(get_current_household),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[AIConversationOut]:
    rows = db.scalars(
        select(AIConversation)
        .options(joinedload(AIConversation.messages))
        .where(
            AIConversation.household_id == household.id,
            AIConversation.user_id == current_user.id,
        )
        .order_by(AIConversation.updated_at.desc())
        .limit(25)
    ).unique().all()
    return [AIConversationOut.model_validate(c) for c in rows]


@router.get("/conversations/{conversation_id}", response_model=AIConversationOut)
def get_conversation(
    conversation_id: int,
    household: Household = Depends(get_current_household),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AIConversationOut:
    conv = db.scalar(
        select(AIConversation)
        .options(joinedload(AIConversation.messages))
        .where(
            AIConversation.id == conversation_id,
            AIConversation.household_id == household.id,
            AIConversation.user_id == current_user.id,
        )
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return AIConversationOut.model_validate(conv)
