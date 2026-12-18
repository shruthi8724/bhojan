from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_household
from app.models.household import Household
from app.models.pantry import PantryInventory
from app.models.planning import CookingSession
from app.models.recipe import Recipe, RecipeIngredient
from app.schemas.ai import CookingSessionOut, CopilotAskRequest, CopilotStartRequest, CopilotStepUpdateRequest
from app.services.llm_service import llm_service

router = APIRouter(prefix="/copilot", tags=["Intelligent Cooking Copilot"])


@router.get("/sessions", response_model=List[CookingSessionOut])
def list_sessions(
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> List[CookingSessionOut]:
    rows = db.scalars(
        select(CookingSession)
        .where(CookingSession.household_id == household.id)
        .order_by(CookingSession.started_at.desc())
        .limit(20)
    ).all()
    return [CookingSessionOut.model_validate(r) for r in rows]


@router.post("/sessions", response_model=CookingSessionOut, status_code=status.HTTP_201_CREATED)
def start_cooking_session(
    payload: CopilotStartRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> CookingSessionOut:
    recipe = db.scalar(
        select(Recipe)
        .options(joinedload(Recipe.instructions))
        .where(
            Recipe.id == payload.recipe_id,
            or_(Recipe.household_id.is_(None), Recipe.household_id == household.id),
        )
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")

    timers = [
        {
            "step_number": s.step_number,
            "label": s.timer_label or f"Step {s.step_number}",
            "duration_minutes": s.duration_minutes,
        }
        for s in recipe.instructions
        if s.duration_minutes
    ]
    session = CookingSession(
        household_id=household.id,
        recipe_id=recipe.id,
        servings=payload.servings,
        current_step=1,
        status="in_progress",
        active_timers=timers,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return CookingSessionOut.model_validate(session)


@router.patch("/sessions/{session_id}/step", response_model=CookingSessionOut)
def update_cooking_step(
    session_id: int,
    payload: CopilotStepUpdateRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> CookingSessionOut:
    session = db.scalar(
        select(CookingSession).where(
            CookingSession.id == session_id,
            CookingSession.household_id == household.id,
        )
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cooking session not found.")

    session.current_step = payload.current_step
    if payload.status:
        session.status = payload.status
        if payload.status == "completed":
            session.completed_at = datetime.now(timezone.utc)
    if payload.notes is not None:
        session.notes = payload.notes
    db.commit()
    db.refresh(session)
    return CookingSessionOut.model_validate(session)


@router.post("/sessions/{session_id}/ask")
def ask_cooking_copilot(
    session_id: int,
    payload: CopilotAskRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> dict:
    session = db.scalar(
        select(CookingSession).where(
            CookingSession.id == session_id,
            CookingSession.household_id == household.id,
        )
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cooking session not found.")

    recipe = db.scalar(
        select(Recipe)
        .options(
            joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient),
            joinedload(Recipe.instructions),
        )
        .where(Recipe.id == session.recipe_id)
    )
    pantry_names = [
        p.item_name
        for p in db.scalars(
            select(PantryInventory).where(
                PantryInventory.household_id == household.id, PantryInventory.quantity > 0
            )
        ).all()
    ]

    step_num = payload.current_step or session.current_step
    step_obj = next((s for s in recipe.instructions if s.step_number == step_num), None)
    q_low = payload.question.lower()

    # Build grounded deterministic answer from recipe steps, ingredient substitutes, and culinary notes
    answer_parts = []
    if any(w in q_low for w in ("substitute", "replace", "instead", "missing", "don't have")):
        subs_found = []
        for ri in recipe.ingredients:
            subs = list(ri.substitute_suggestions or [])
            if not subs and ri.ingredient is not None:
                subs = list(ri.ingredient.substitutes or [])
            if subs and (ri.ingredient_name.lower().split()[0] in q_low or "substitute" in q_low):
                subs_found.append(f"{ri.ingredient_name} -> {', '.join(subs)}")
        if subs_found:
            answer_parts.append(
                "Recommended Indian kitchen substitutions for this dish:\n- " + "\n- ".join(subs_found[:5])
            )
        else:
            answer_parts.append(
                f"For {recipe.name}, you can adjust spices or swap ghee with cooking oil (or vice versa) depending on what is available in your pantry ({', '.join(pantry_names[:6])})."
            )
    elif any(w in q_low for w in ("salt", "spicy", "thick", "watery", "burnt", "stick", "troubleshoot")):
        answer_parts.append(
            "Kitchen troubleshooting tip: If curry is too salty, add a small peeled potato cube or a splash of warm water/curd; if too thin, simmer uncovered 3-4 mins or mash a spoonful of dal/potato."
        )
    else:
        if step_obj:
            answer_parts.append(
                f"You are on Step {step_obj.step_number} of {recipe.name}: {step_obj.instruction_text}"
            )
            if step_obj.copilot_tip:
                answer_parts.append(f"Ammu's tip: {step_obj.copilot_tip}")
            if step_obj.duration_minutes:
                answer_parts.append(f"Suggested timer: {step_obj.duration_minutes} minutes.")
        if recipe.culinary_notes:
            answer_parts.append(f"Chef note: {recipe.culinary_notes}")

    fallback_text = "\n\n".join(answer_parts) or f"Follow Step {step_num} carefully on medium flame."

    llm_resp = llm_service.generate(
        system_prompt=(
            "You are Ammu acting as BHOJAN's step-by-step Cooking Copilot. "
            "Give concise, safe, practical cooking guidance strictly tailored to the current recipe and step."
        ),
        user_prompt=(
            f"Recipe: {recipe.name} ({session.servings} servings)\n"
            f"Current Step #{step_num}: {step_obj.instruction_text if step_obj else 'General'}\n"
            f"User Question: {payload.question}\n"
            f"Grounded Context:\n{fallback_text}"
        ),
        fallback_text=fallback_text,
    )

    return {
        "session_id": session.id,
        "recipe_name": recipe.name,
        "step_number": step_num,
        "answer": llm_resp.text,
        "ai_used": llm_resp.ai_used,
        "fallback_used": llm_resp.fallback_used,
        "provider": llm_resp.provider,
    }
