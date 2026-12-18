from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_household
from app.models.household import Household
from app.models.pantry import Ingredient
from app.models.recipe import NutritionInfo, Recipe, RecipeIngredient, RecipeInstruction
from app.schemas.recipe import (
    RecipeCreate,
    RecipeImportUrlRequest,
    RecipeOut,
    RecipeParseResponse,
    RecipeParseTextRequest,
)
from app.services.embeddings import generate_text_embedding
from app.services.nutrition_service import analyze_recipe_nutrition
from app.services.recipe_intelligence import import_recipe_from_url, parse_recipe_text
from app.services.units import canonicalize_name

router = APIRouter(prefix="/recipes", tags=["Recipes & Culinary Intelligence"])


def _to_recipe_out(r: Recipe, servings_override: Optional[int] = None) -> RecipeOut:
    out = RecipeOut.model_validate(r)
    out.total_time_mins = r.prep_time_mins + r.cook_time_mins
    if servings_override and servings_override != r.base_servings and r.base_servings > 0:
        factor = servings_override / r.base_servings
        for ing in out.ingredients:
            ing.quantity = round(float(ing.quantity) * factor, 2)
    return out


def _save_recipe_record(
    db: Session,
    household_id: Optional[int],
    payload: RecipeCreate,
    source_type: str = "user_created",
    source_url: Optional[str] = None,
) -> Recipe:
    ing_catalog = {
        ing.canonical_key: ing for ing in db.scalars(select(Ingredient)).all()
    }
    slug = canonicalize_name(payload.name).replace(" ", "-")
    embed_text = " ".join(
        [payload.name, payload.region, payload.cuisine_type, payload.meal_type, payload.description]
        + [i.ingredient_name for i in payload.ingredients]
    )
    recipe = Recipe(
        household_id=household_id,
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        region=payload.region,
        cuisine_type=payload.cuisine_type,
        meal_type=payload.meal_type,
        cooking_method=payload.cooking_method,
        is_vegetarian=payload.is_vegetarian,
        is_vegan=payload.is_vegan,
        prep_time_mins=payload.prep_time_mins,
        cook_time_mins=payload.cook_time_mins,
        base_servings=payload.base_servings,
        difficulty=payload.difficulty,
        dietary_tags=payload.dietary_tags,
        allergen_tags=payload.allergen_tags,
        culinary_notes=payload.culinary_notes,
        source_type=source_type,
        source_url=source_url,
        embedding_vector=generate_text_embedding(embed_text),
    )
    db.add(recipe)
    db.flush()

    for ing_in in payload.ingredients:
        matched = ing_catalog.get(canonicalize_name(ing_in.ingredient_name))
        db.add(
            RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_id=ing_in.ingredient_id or (matched.id if matched else None),
                ingredient_name=ing_in.ingredient_name,
                quantity=ing_in.quantity,
                unit=ing_in.unit,
                preparation_note=ing_in.preparation_note,
                is_optional=ing_in.is_optional,
                substitute_suggestions=ing_in.substitute_suggestions,
            )
        )

    for step in payload.instructions:
        db.add(RecipeInstruction(recipe_id=recipe.id, **step.model_dump()))

    db.flush()
    loaded = db.scalar(
        select(Recipe)
        .options(
            joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient),
            joinedload(Recipe.instructions),
        )
        .where(Recipe.id == recipe.id)
    )
    nut_analysis = analyze_recipe_nutrition(db, loaded, requested_servings=loaded.base_servings)
    ps = nut_analysis.per_serving
    db.add(
        NutritionInfo(
            recipe_id=recipe.id,
            basis="per_serving",
            calories_kcal=ps["calories_kcal"],
            protein_g=ps["protein_g"],
            carbs_g=ps["carbs_g"],
            fat_g=ps["fat_g"],
            fiber_g=ps["fiber_g"],
            sugar_g=ps["sugar_g"],
            sodium_mg=ps["sodium_mg"],
            data_source=nut_analysis.data_source,
            is_estimated=True,
        )
    )
    db.commit()
    return db.scalar(
        select(Recipe)
        .options(
            joinedload(Recipe.ingredients),
            joinedload(Recipe.instructions),
            joinedload(Recipe.nutrition),
        )
        .where(Recipe.id == recipe.id)
    )


@router.get("", response_model=List[RecipeOut])
def list_recipes(
    q: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    meal_type: Optional[str] = Query(default=None),
    vegetarian_only: Optional[bool] = Query(default=None),
    max_time_mins: Optional[int] = Query(default=None, ge=5),
    favorites_only: bool = Query(default=False),
    ingredients: Optional[str] = Query(default=None, description="Comma-separated available ingredients"),
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> List[RecipeOut]:
    stmt = (
        select(Recipe)
        .options(
            joinedload(Recipe.ingredients),
            joinedload(Recipe.instructions),
            joinedload(Recipe.nutrition),
        )
        .where(or_(Recipe.household_id.is_(None), Recipe.household_id == household.id))
    )
    if region and region.lower() != "all":
        stmt = stmt.where(Recipe.region.ilike(f"%{region}%"))
    if meal_type and meal_type.lower() != "all":
        stmt = stmt.where(Recipe.meal_type == meal_type.lower())
    if vegetarian_only is True:
        stmt = stmt.where(Recipe.is_vegetarian.is_(True))
    elif vegetarian_only is False:
        stmt = stmt.where(Recipe.is_vegetarian.is_(False))
    if favorites_only:
        stmt = stmt.where(Recipe.is_favorite.is_(True))

    rows = db.scalars(stmt.order_by(Recipe.id.asc())).unique().all()

    if max_time_mins is not None:
        rows = [r for r in rows if (r.prep_time_mins + r.cook_time_mins) <= max_time_mins]

    if q and q.strip():
        ql = q.strip().lower()
        rows = [
            r
            for r in rows
            if ql in r.name.lower()
            or ql in r.region.lower()
            or ql in r.description.lower()
            or any(ql in ri.ingredient_name.lower() for ri in r.ingredients)
        ]

    if ingredients and ingredients.strip():
        tokens = [canonicalize_name(t) for t in ingredients.split(",") if t.strip()]
        scored = []
        for r in rows:
            ing_blob = " ".join(canonicalize_name(ri.ingredient_name) for ri in r.ingredients)
            hits = sum(1 for tok in tokens if tok in ing_blob)
            if hits > 0:
                scored.append((hits, r))
        scored.sort(key=lambda x: x[0], reverse=True)
        rows = [r for _, r in scored]

    return [_to_recipe_out(r) for r in rows]


@router.get("/{recipe_id}", response_model=RecipeOut)
def get_recipe(
    recipe_id: int,
    servings: Optional[int] = Query(default=None, ge=1, le=20),
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> RecipeOut:
    recipe = db.scalar(
        select(Recipe)
        .options(
            joinedload(Recipe.ingredients),
            joinedload(Recipe.instructions),
            joinedload(Recipe.nutrition),
        )
        .where(
            Recipe.id == recipe_id,
            or_(Recipe.household_id.is_(None), Recipe.household_id == household.id),
        )
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")
    return _to_recipe_out(recipe, servings_override=servings)


@router.post("", response_model=RecipeOut, status_code=status.HTTP_201_CREATED)
def create_recipe(
    payload: RecipeCreate,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> RecipeOut:
    saved = _save_recipe_record(db, household.id, payload, source_type="user_created")
    return _to_recipe_out(saved)


@router.post("/{recipe_id}/favorite", response_model=RecipeOut)
def toggle_favorite(
    recipe_id: int,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> RecipeOut:
    recipe = db.scalar(
        select(Recipe)
        .options(
            joinedload(Recipe.ingredients),
            joinedload(Recipe.instructions),
            joinedload(Recipe.nutrition),
        )
        .where(
            Recipe.id == recipe_id,
            or_(Recipe.household_id.is_(None), Recipe.household_id == household.id),
        )
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")
    recipe.is_favorite = not recipe.is_favorite
    db.commit()
    db.refresh(recipe)
    return _to_recipe_out(recipe)


@router.post("/parse-text", response_model=RecipeParseResponse)
def parse_text_endpoint(
    payload: RecipeParseTextRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> RecipeParseResponse:
    parsed = parse_recipe_text(
        payload.raw_text,
        default_region=payload.default_region,
        default_meal_type=payload.default_meal_type,
    )
    if parsed.success and payload.save_to_library and parsed.extracted_recipe is not None:
        saved = _save_recipe_record(
            db, household.id, parsed.extracted_recipe, source_type="parsed_text"
        )
        parsed.saved_recipe = _to_recipe_out(saved)
    return parsed


@router.post("/import-url", response_model=RecipeParseResponse)
def import_url_endpoint(
    payload: RecipeImportUrlRequest,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> RecipeParseResponse:
    parsed = import_recipe_from_url(payload.url)
    if parsed.success and payload.save_to_library and parsed.extracted_recipe is not None:
        saved = _save_recipe_record(
            db,
            household.id,
            parsed.extracted_recipe,
            source_type="imported_url",
            source_url=payload.url,
        )
        parsed.saved_recipe = _to_recipe_out(saved)
    return parsed
