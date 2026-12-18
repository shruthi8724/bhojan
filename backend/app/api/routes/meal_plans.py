from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_household
from app.models.household import Household
from app.models.planning import MealPlan
from app.schemas.planning import MealPlanCreate, MealPlanOut, MealPlanUpdate

router = APIRouter(prefix="/meal-plans", tags=["Meal Planner"])


@router.get("", response_model=List[MealPlanOut])
def list_meal_plans(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> List[MealPlanOut]:
    stmt = select(MealPlan).where(MealPlan.household_id == household.id)
    if start_date:
        stmt = stmt.where(MealPlan.planned_date >= start_date)
    if end_date:
        stmt = stmt.where(MealPlan.planned_date <= end_date)
    rows = db.scalars(stmt.order_by(MealPlan.planned_date.asc(), MealPlan.id.asc())).all()
    return [MealPlanOut.model_validate(r) for r in rows]


@router.post("", response_model=MealPlanOut, status_code=status.HTTP_201_CREATED)
def create_meal_plan(
    payload: MealPlanCreate,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> MealPlanOut:
    mp = MealPlan(household_id=household.id, **payload.model_dump())
    db.add(mp)
    db.commit()
    db.refresh(mp)
    return MealPlanOut.model_validate(mp)


@router.patch("/{plan_id}", response_model=MealPlanOut)
def update_meal_plan(
    plan_id: int,
    payload: MealPlanUpdate,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> MealPlanOut:
    mp = db.scalar(
        select(MealPlan).where(MealPlan.id == plan_id, MealPlan.household_id == household.id)
    )
    if not mp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meal plan not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(mp, k, v)
    db.commit()
    db.refresh(mp)
    return MealPlanOut.model_validate(mp)


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_meal_plan(
    plan_id: int,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> None:
    mp = db.scalar(
        select(MealPlan).where(MealPlan.id == plan_id, MealPlan.household_id == household.id)
    )
    if not mp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meal plan not found.")
    db.delete(mp)
    db.commit()
