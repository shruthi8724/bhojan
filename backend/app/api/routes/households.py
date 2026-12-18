from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.household import Allergen, DietaryPreference, Household, HouseholdMember
from app.models.user import User
from app.schemas.household import (
    HouseholdCreate,
    HouseholdMemberCreate,
    HouseholdMemberOut,
    HouseholdMemberUpdate,
    HouseholdOut,
    HouseholdUpdate,
)
from app.services.kitchen_twin import build_kitchen_twin_snapshot

router = APIRouter(prefix="/households", tags=["Households & Family Intelligence"])


def _get_owned_household(db: Session, household_id: int, user_id: int) -> Household:
    hh = db.scalar(
        select(Household)
        .options(
            joinedload(Household.members).joinedload(HouseholdMember.allergens),
            joinedload(Household.members).joinedload(HouseholdMember.dietary_preferences),
        )
        .where(Household.id == household_id, Household.owner_user_id == user_id)
    )
    if not hh:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Household not found or access denied.",
        )
    return hh


@router.get("", response_model=List[HouseholdOut])
def list_households(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[HouseholdOut]:
    rows = db.scalars(
        select(Household)
        .options(
            joinedload(Household.members).joinedload(HouseholdMember.allergens),
            joinedload(Household.members).joinedload(HouseholdMember.dietary_preferences),
        )
        .where(Household.owner_user_id == current_user.id)
        .order_by(Household.id.asc())
    ).unique().all()
    return [HouseholdOut.model_validate(h) for h in rows]


@router.post("", response_model=HouseholdOut, status_code=status.HTTP_201_CREATED)
def create_household(
    payload: HouseholdCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HouseholdOut:
    hh = Household(owner_user_id=current_user.id, **payload.model_dump())
    db.add(hh)
    db.commit()
    return HouseholdOut.model_validate(_get_owned_household(db, hh.id, current_user.id))


@router.get("/{household_id}", response_model=HouseholdOut)
def get_household(
    household_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HouseholdOut:
    return HouseholdOut.model_validate(_get_owned_household(db, household_id, current_user.id))


@router.patch("/{household_id}", response_model=HouseholdOut)
def update_household(
    household_id: int,
    payload: HouseholdUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HouseholdOut:
    hh = _get_owned_household(db, household_id, current_user.id)
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(hh, field, val)
    db.commit()
    return HouseholdOut.model_validate(_get_owned_household(db, household_id, current_user.id))


@router.get("/{household_id}/kitchen-twin")
def get_kitchen_twin(
    household_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    hh = _get_owned_household(db, household_id, current_user.id)
    return build_kitchen_twin_snapshot(db, hh)


@router.post("/{household_id}/members", response_model=HouseholdMemberOut, status_code=status.HTTP_201_CREATED)
def add_member(
    household_id: int,
    payload: HouseholdMemberCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HouseholdMemberOut:
    hh = _get_owned_household(db, household_id, current_user.id)
    member = HouseholdMember(
        household_id=hh.id,
        name=payload.name.strip(),
        age_group=payload.age_group,
        diet_type=payload.diet_type,
        spice_tolerance=payload.spice_tolerance,
        food_preferences=payload.food_preferences,
        preferred_cuisines=payload.preferred_cuisines,
        nutrition_goals=payload.nutrition_goals,
        calorie_target=payload.calorie_target,
    )
    db.add(member)
    db.flush()

    for pref in payload.dietary_preferences:
        db.add(DietaryPreference(member_id=member.id, **pref.model_dump()))
    for alg in payload.allergens:
        db.add(Allergen(member_id=member.id, **alg.model_dump()))

    db.commit()
    loaded = db.scalar(
        select(HouseholdMember)
        .options(
            joinedload(HouseholdMember.allergens),
            joinedload(HouseholdMember.dietary_preferences),
        )
        .where(HouseholdMember.id == member.id)
    )
    return HouseholdMemberOut.model_validate(loaded)


@router.patch("/{household_id}/members/{member_id}", response_model=HouseholdMemberOut)
def update_member(
    household_id: int,
    member_id: int,
    payload: HouseholdMemberUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HouseholdMemberOut:
    _get_owned_household(db, household_id, current_user.id)
    member = db.scalar(
        select(HouseholdMember)
        .options(
            joinedload(HouseholdMember.allergens),
            joinedload(HouseholdMember.dietary_preferences),
        )
        .where(HouseholdMember.id == member_id, HouseholdMember.household_id == household_id)
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")

    data = payload.model_dump(exclude_unset=True)
    diet_prefs = data.pop("dietary_preferences", None)
    allergens = data.pop("allergens", None)

    for field, val in data.items():
        setattr(member, field, val)

    if diet_prefs is not None:
        member.dietary_preferences.clear()
        db.flush()
        for pref in diet_prefs:
            member.dietary_preferences.append(DietaryPreference(member_id=member.id, **pref))

    if allergens is not None:
        member.allergens.clear()
        db.flush()
        for alg in allergens:
            member.allergens.append(Allergen(member_id=member.id, **alg))

    db.commit()
    loaded = db.scalar(
        select(HouseholdMember)
        .options(
            joinedload(HouseholdMember.allergens),
            joinedload(HouseholdMember.dietary_preferences),
        )
        .where(HouseholdMember.id == member.id)
    )
    return HouseholdMemberOut.model_validate(loaded)


@router.delete("/{household_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_member(
    household_id: int,
    member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    _get_owned_household(db, household_id, current_user.id)
    member = db.scalar(
        select(HouseholdMember).where(
            HouseholdMember.id == member_id,
            HouseholdMember.household_id == household_id,
        )
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found.")
    db.delete(member)
    db.commit()
