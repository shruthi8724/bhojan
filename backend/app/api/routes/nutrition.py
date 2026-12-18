from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_household, get_current_user
from app.models.household import Household
from app.models.recipe import Recipe, RecipeIngredient
from app.models.user import User
from app.schemas.nutrition import DailyNutritionSummary, RecipeNutritionAnalysis
from app.services.nutrition_service import analyze_recipe_nutrition, get_daily_nutrition_summary

router = APIRouter(prefix="/nutrition", tags=["Nutrition Intelligence"])


@router.get("/recipes/{recipe_id}", response_model=RecipeNutritionAnalysis)
def get_recipe_nutrition(
    recipe_id: int,
    servings: Optional[int] = Query(default=None, ge=1, le=20),
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> RecipeNutritionAnalysis:
    recipe = db.scalar(
        select(Recipe)
        .options(
            joinedload(Recipe.ingredients).joinedload(RecipeIngredient.ingredient),
            joinedload(Recipe.nutrition),
        )
        .where(
            Recipe.id == recipe_id,
            or_(Recipe.household_id.is_(None), Recipe.household_id == household.id),
        )
    )
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found.")
    return analyze_recipe_nutrition(db, recipe, requested_servings=servings)


@router.get("/daily-summary", response_model=DailyNutritionSummary)
def get_daily_summary(
    target_date: Optional[date] = Query(default=None),
    household: Household = Depends(get_current_household),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyNutritionSummary:
    cal_target = current_user.preferences.daily_calorie_target if current_user.preferences else 2000
    pro_target = (
        float(current_user.preferences.daily_protein_target_g)
        if current_user.preferences
        else 60.0
    )
    return get_daily_nutrition_summary(
        db,
        household,
        target_date or date.today(),
        calorie_target=cal_target,
        protein_target_g=pro_target,
    )
