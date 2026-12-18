from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.pantry import Ingredient
from app.models.user import User
from app.schemas.pantry import IngredientCreate, IngredientOut
from app.services.embeddings import cosine_similarity, generate_text_embedding
from app.services.units import canonicalize_name

router = APIRouter(prefix="/ingredients", tags=["Ingredients & Indian Culinary Catalog"])


@router.get("", response_model=List[IngredientOut])
def list_ingredients(
    q: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[IngredientOut]:
    stmt = select(Ingredient)
    if category and category.lower() != "all":
        stmt = stmt.where(Ingredient.category == category.lower())
    rows = db.scalars(stmt.order_by(Ingredient.name.asc())).all()

    if q and q.strip():
        q_low = q.strip().lower()
        q_vec = generate_text_embedding(q_low)
        scored = []
        for ing in rows:
            reg_blob = " ".join(str(v).lower() for v in (ing.regional_names or {}).values())
            exact = q_low in ing.name.lower() or q_low in reg_blob or q_low in ing.category.lower()
            sim = cosine_similarity(q_vec, ing.embedding_vector or [])
            if exact or sim >= 0.25:
                scored.append((1.0 if exact else sim, ing))
        scored.sort(key=lambda x: x[0], reverse=True)
        rows = [ing for _, ing in scored]

    return [IngredientOut.model_validate(i) for i in rows]


@router.post("", response_model=IngredientOut, status_code=status.HTTP_201_CREATED)
def create_ingredient(
    payload: IngredientCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IngredientOut:
    ckey = canonicalize_name(payload.name)
    existing = db.scalar(select(Ingredient).where(Ingredient.canonical_key == ckey))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ingredient '{existing.name}' already exists in catalog.",
        )
    embed_text = " ".join([payload.name, payload.category] + list(payload.regional_names.values()))
    ing = Ingredient(
        name=payload.name.strip(),
        canonical_key=ckey,
        category=payload.category.lower().strip(),
        default_unit=payload.default_unit,
        avg_cost_per_base_unit_inr=payload.avg_cost_per_base_unit_inr,
        typical_shelf_life_days=payload.typical_shelf_life_days,
        regional_names=payload.regional_names,
        allergen_tags=payload.allergen_tags,
        dietary_flags=payload.dietary_flags,
        substitutes=payload.substitutes,
        embedding_vector=generate_text_embedding(embed_text),
        is_perishable=payload.is_perishable,
    )
    db.add(ing)
    db.commit()
    db.refresh(ing)
    return IngredientOut.model_validate(ing)
