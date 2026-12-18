from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_household
from app.models.household import Household
from app.models.pantry import Ingredient
from app.models.planning import FoodWasteRecord
from app.schemas.waste import WastePreventionReport, WasteRecordCreate, WasteRecordOut
from app.services.units import canonicalize_name, convert_quantity
from app.services.waste_engine import build_waste_prevention_report

router = APIRouter(prefix="/waste", tags=["Food Waste Prevention Engine"])


@router.get("/report", response_model=WastePreventionReport)
def get_waste_report(
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> WastePreventionReport:
    return build_waste_prevention_report(db, household)


@router.get("/records", response_model=List[WasteRecordOut])
def list_waste_records(
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> List[WasteRecordOut]:
    rows = db.scalars(
        select(FoodWasteRecord)
        .where(FoodWasteRecord.household_id == household.id)
        .order_by(FoodWasteRecord.recorded_at.desc())
        .limit(100)
    ).all()
    return [WasteRecordOut.model_validate(r) for r in rows]


@router.post("/records", response_model=WasteRecordOut, status_code=status.HTTP_201_CREATED)
def log_waste_record(
    payload: WasteRecordCreate,
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> WasteRecordOut:
    est_loss = payload.estimated_loss_inr
    ing = db.scalar(
        select(Ingredient).where(Ingredient.canonical_key == canonicalize_name(payload.item_name))
    )
    if est_loss is None:
        if ing:
            base_qty, _ = convert_quantity(payload.quantity_wasted, payload.unit, ing.default_unit, payload.item_name)
            est_loss = round(base_qty * float(ing.avg_cost_per_base_unit_inr), 2)
        else:
            est_loss = round(payload.quantity_wasted * 0.08, 2)

    rec = FoodWasteRecord(
        household_id=household.id,
        pantry_item_id=payload.pantry_item_id,
        ingredient_id=ing.id if ing else None,
        item_name=payload.item_name.strip(),
        quantity_wasted=payload.quantity_wasted,
        unit=payload.unit,
        reason=payload.reason,
        estimated_loss_inr=est_loss,
        was_past_actual_expiry=payload.was_past_actual_expiry,
        notes=payload.notes,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return WasteRecordOut.model_validate(rec)
