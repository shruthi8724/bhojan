import re
from typing import Any, Dict, List

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.ai import AIConversation, AIMessage
from app.models.household import Household
from app.models.recipe import Recipe
from app.schemas.decision import DecisionRequest
from app.services.decision_engine import run_kitchen_decision_engine
from app.services.embeddings import cosine_similarity, generate_text_embedding
from app.services.kitchen_twin import build_kitchen_twin_snapshot
from app.services.llm_service import llm_service
from app.services.nutrition_service import analyze_recipe_nutrition
from app.services.waste_engine import build_waste_prevention_report


def _retrieve_relevant_recipes(db: Session, household_id: int, query: str, top_k: int = 4) -> List[Recipe]:
    q_vec = generate_text_embedding(query)
    recipes = db.scalars(
        select(Recipe)
        .options(joinedload(Recipe.ingredients), joinedload(Recipe.nutrition))
        .where(or_(Recipe.household_id.is_(None), Recipe.household_id == household_id))
    ).unique().all()

    scored = []
    q_low = query.lower()
    for r in recipes:
        sim = cosine_similarity(q_vec, r.embedding_vector or [])
        keyword_bonus = 0.25 if any(tok in r.name.lower() for tok in q_low.split() if len(tok) > 3) else 0.0
        scored.append((sim + keyword_bonus, r))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in scored[:top_k]]


def _extract_budget_from_query(text: str) -> float | None:
    m = re.search(r"(?:₹|rs\.?|inr)\s*(\d+)", text, flags=re.IGNORECASE)
    if m:
        return float(m.group(1))
    m2 = re.search(r"under\s+(\d+)", text, flags=re.IGNORECASE)
    if m2:
        return float(m2.group(1))
    return None


def chat_with_ammu(
    db: Session,
    household: Household,
    user_id: int,
    message: str,
    conversation_id: int | None = None,
) -> tuple[AIConversation, AIMessage, AIMessage]:
    """
    AMMU — BHOJAN's grounded conversational kitchen companion.
    Retrieves actual Digital Kitchen Twin state, Decision Engine rankings,
    Waste Prevention alerts, and RAG recipe matches before crafting every answer.
    """
    if conversation_id is not None:
        conv = db.scalar(
            select(AIConversation)
            .options(joinedload(AIConversation.messages))
            .where(
                AIConversation.id == conversation_id,
                AIConversation.household_id == household.id,
                AIConversation.user_id == user_id,
            )
        )
    else:
        conv = None

    if conv is None:
        conv = AIConversation(
            household_id=household.id,
            user_id=user_id,
            title=message[:70] if len(message) <= 70 else message[:67] + "...",
            context_type="ammu_assistant",
        )
        db.add(conv)
        db.flush()

    user_msg = AIMessage(
        conversation_id=conv.id,
        role="user",
        content=message,
        ai_provider="user_input",
        is_fallback=False,
    )
    db.add(user_msg)
    db.flush()

    # 1. Retrieve grounded household data
    twin = build_kitchen_twin_snapshot(db, household)
    waste_report = build_waste_prevention_report(db, household)
    rag_recipes = _retrieve_relevant_recipes(db, household.id, message, top_k=4)

    q_low = message.lower()
    budget_override = _extract_budget_from_query(message)
    meal_type_filter = None
    for mt in ("breakfast", "lunch", "dinner", "snack"):
        if mt in q_low:
            meal_type_filter = mt
            break

    # Extract any explicit ingredients mentioned (e.g., "potatoes, tomatoes and rice")
    pantry_names = [p["name"] for p in twin["pantry_items"]]
    mentioned_ingredients = [
        name for name in pantry_names if name.lower().split()[0] in q_low
    ]
    for common in ("potato", "tomato", "rice", "onion", "paneer", "dal", "egg", "poha"):
        if common in q_low and common not in [m.lower() for m in mentioned_ingredients]:
            mentioned_ingredients.append(common)

    decision = run_kitchen_decision_engine(
        db,
        household,
        DecisionRequest(
            budget_inr=budget_override,
            meal_type=meal_type_filter,
            selected_ingredients=mentioned_ingredients if "with " in q_low or "leftover" in q_low else [],
            prioritize_expiring=True,
            query_note=message,
        ),
    )

    # 2. Build intent-aware deterministic response grounded in real DB values
    structured_payload: Dict[str, Any] = {
        "household_name": household.name,
        "pantry_count": twin["pantry_count"],
        "expiring_soon": twin["expiring_soon"][:5],
        "allergens_enforced": [a["allergen"] for a in twin["allergens"]],
    }

    lines: List[str] = []

    if any(w in q_low for w in ("expire", "expiry", "spoil", "waste", "throw", "rescue")):
        exp = waste_report.expiring_soon_items
        if exp:
            items_txt = ", ".join(
                f"{e.item_name} ({e.quantity} {e.unit}, {e.days_remaining}d left)"
                if e.days_remaining is not None
                else f"{e.item_name} (freshness {e.estimated_freshness_score}%)"
                for e in exp[:4]
            )
            lines.append(f"Namaste! Looking at {household.name}'s pantry, these items need attention soon: {items_txt}.")
            if exp[0].suggested_recipes:
                recs = ", ".join(r["recipe_name"] for r in exp[0].suggested_recipes[:3])
                lines.append(f"To avoid wastage, you can cook {recs} using {exp[0].item_name}.")
        else:
            lines.append(f"Good news! Nothing in {household.name}'s pantry is near its recorded expiry date right now.")
        lines.append(
            f"This month you've logged {waste_report.monthly_waste_stats['measured_discard_events_this_month']} discard event(s) "
            f"(estimated ₹{waste_report.monthly_waste_stats['estimated_monthly_loss_inr']} value)."
        )
        structured_payload["waste_summary"] = waste_report.monthly_waste_stats

    elif any(w in q_low for w in ("buy", "purchase", "grocery", "groceries", "shopping")):
        low_items = twin["low_stock_items"]
        if low_items:
            low_txt = ", ".join(f"{i['name']} ({i['quantity']} {i['unit']} left)" for i in low_items[:5])
            lines.append(f"From your Smart Pantry, these essentials are running low: {low_txt}.")
        else:
            lines.append("Your pantry staple thresholds look well stocked right now.")
        if decision.primary_recommendation and decision.primary_recommendation.missing_ingredients:
            miss = ", ".join(
                f"{m.ingredient_name} ({m.missing_quantity} {m.required_unit}, ~₹{m.estimated_missing_cost_inr:.0f})"
                for m in decision.primary_recommendation.missing_ingredients[:4]
            )
            lines.append(
                f"For your top meal match ({decision.primary_recommendation.recipe_name}), you would only need: {miss}."
            )
        lines.append(
            f"Monthly grocery spend so far is ₹{twin['month_grocery_spend_inr']:.0f} against your ₹{twin['household']['monthly_grocery_budget_inr']:.0f} budget."
        )

    elif any(w in q_low for w in ("protein", "calorie", "calories", "nutrition", "healthy")):
        target_recipe = rag_recipes[0] if rag_recipes else None
        if decision.primary_recommendation is not None:
            rec = decision.primary_recommendation
            n = rec.nutrition_per_serving
            if n:
                lines.append(
                    f"A healthy option right now is {rec.recipe_name} ({rec.pantry_coverage_pct:.0f}% in pantry). "
                    f"Estimated per serving: {n.calories_kcal:.0f} kcal, {n.protein_g:.1f}g protein, "
                    f"{n.carbs_g:.1f}g carbs, {n.fat_g:.1f}g fat, and {n.fiber_g:.1f}g fiber."
                )
                structured_payload["nutrition_per_serving"] = n.model_dump()
        elif target_recipe is not None:
            analysis = analyze_recipe_nutrition(db, target_recipe)
            ps = analysis.per_serving
            lines.append(
                f"{target_recipe.name} provides an estimated {ps['calories_kcal']} kcal and {ps['protein_g']}g protein per serving."
            )
        lines.append("Note: Nutritional figures are reference estimates, not medical advice.")

    elif any(w in q_low for w in ("ingredients do we have", "in pantry", "what do we have", "inventory")):
        if twin["pantry_items"]:
            top_items = ", ".join(
                f"{p['name']} ({p['quantity']} {p['unit']})" for p in twin["pantry_items"][:8]
            )
            lines.append(
                f"You currently have {twin['pantry_count']} item(s) in {household.name}'s Smart Pantry, including: {top_items}."
            )
            lines.append(f"Estimated pantry value: ₹{twin['estimated_pantry_value_inr']:.0f}.")
        else:
            lines.append("Your Smart Pantry is currently empty. Add a few staples like rice, onions, tomatoes, or dal so I can plan meals for you!")

    else:
        # Meal recommendation / "what can I cook today?" / "dinner under ₹100" / "leftover rice"
        if decision.primary_recommendation is not None:
            top = decision.primary_recommendation
            lines.append(
                f"Ammu recommends **{top.recipe_name}** ({top.region}, {top.total_time_mins} mins) for {top.servings} servings."
            )
            lines.append(top.reason_for_recommendation)
            if top.missing_ingredients:
                miss_txt = ", ".join(
                    f"{m.ingredient_name} (~₹{m.estimated_missing_cost_inr:.0f})"
                    for m in top.missing_ingredients[:3]
                )
                lines.append(f"Missing items: {miss_txt} (total extra ~₹{top.estimated_missing_cost_inr:.0f}).")
            else:
                lines.append("You already have 100% of the required ingredients at home (₹0 extra spend)!")
            if decision.alternatives:
                alts = ", ".join(a.recipe_name for a in decision.alternatives[:2])
                lines.append(f"Other good options: {alts}.")
            structured_payload["recommended_meal"] = {
                "recipe_id": top.recipe_id,
                "recipe_name": top.recipe_name,
                "pantry_coverage_pct": top.pantry_coverage_pct,
                "estimated_missing_cost_inr": top.estimated_missing_cost_inr,
                "total_time_mins": top.total_time_mins,
            }
        else:
            lines.append(
                "I couldn't find a matching recipe under those strict filters and household safety rules. "
                "Try increasing your cooking time or adding more staple ingredients to your pantry."
            )
        if decision.blocked_for_safety_count > 0:
            lines.append(
                f"Safety check: {decision.blocked_for_safety_count} recipe(s) were automatically excluded due to your household's declared allergies or dietary restrictions."
            )

    fallback_reply = "\n\n".join(lines)

    # 3. Optional LLM phrasing with strict grounding in retrieved household context
    history = [{"role": m.role, "content": m.content} for m in conv.messages]
    llm_resp = llm_service.generate(
        system_prompt=(
            "You are AMMU, the caring, wise, practical Indian family kitchen companion inside BHOJAN. "
            "Always base your answer strictly on the retrieved household Kitchen Twin facts below. "
            "Never invent pantry items, prices, or claim an allergen-violating dish is safe. "
            "Use INR (₹) for currency and keep the tone warm, concise, and actionable."
        ),
        user_prompt=(
            f"User Question: {message}\n\n"
            f"Retrieved Kitchen Twin Context:\n{fallback_reply}\n\n"
            f"Active Allergens Blocked: {[a['allergen'] for a in twin['allergens']]}"
        ),
        fallback_text=fallback_reply,
        history=history,
    )

    ammu_msg = AIMessage(
        conversation_id=conv.id,
        role="assistant",
        content=llm_resp.text,
        structured_payload=structured_payload,
        retrieved_context_summary={
            "pantry_items_checked": twin["pantry_count"],
            "expiring_items_found": len(twin["expiring_soon"]),
            "allergens_enforced": [a["allergen"] for a in twin["allergens"]],
            "rag_recipes_retrieved": [r.name for r in rag_recipes],
        },
        ai_provider=llm_resp.provider,
        is_fallback=llm_resp.fallback_used,
    )
    db.add(ammu_msg)
    db.commit()
    db.refresh(conv)
    db.refresh(user_msg)
    db.refresh(ammu_msg)
    return conv, user_msg, ammu_msg
