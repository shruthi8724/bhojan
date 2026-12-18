from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.models.household import Household, HouseholdMember
from app.models.user import User, UserPreference
from app.schemas.auth import (
    TokenResponse,
    UserLogin,
    UserOut,
    UserPreferenceOut,
    UserPreferenceUpdate,
    UserRegister,
)

router = APIRouter(prefix="/auth", tags=["Authentication & Preferences"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegister, db: Session = Depends(get_db)) -> TokenResponse:
    existing = db.scalar(select(User).where(User.email == payload.email.lower().strip()))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email.lower().strip(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    prefs = UserPreference(
        user_id=user.id,
        preferred_cuisines=[payload.region],
    )
    db.add(prefs)

    hh_name = (payload.household_name or f"{payload.full_name.split()[0]}'s Kitchen").strip()
    household = Household(
        owner_user_id=user.id,
        name=hh_name,
        region=payload.region,
        daily_budget_inr=payload.daily_budget_inr,
        monthly_grocery_budget_inr=round(payload.daily_budget_inr * 30.0, 2),
        default_servings=payload.default_servings,
        preferred_cuisines=[payload.region],
    )
    db.add(household)
    db.flush()

    # Add owner as primary household member
    db.add(
        HouseholdMember(
            household_id=household.id,
            name=payload.full_name.strip(),
            age_group="adult",
            diet_type="vegetarian",
            preferred_cuisines=[payload.region],
        )
    )
    db.commit()

    user_loaded = db.scalar(
        select(User).options(joinedload(User.preferences)).where(User.id == user.id)
    )
    token = create_access_token(
        subject=str(user.id),
        extra_claims={"email": user.email, "household_id": household.id},
    )
    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user_loaded),
        default_household_id=household.id,
    )


@router.post("/login", response_model=TokenResponse)
def login_user(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(
        select(User)
        .options(joinedload(User.preferences))
        .where(User.email == payload.email.lower().strip())
    )
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    household = db.scalar(
        select(Household)
        .where(Household.owner_user_id == user.id)
        .order_by(Household.id.asc())
    )
    token = create_access_token(
        subject=str(user.id),
        extra_claims={"email": user.email, "household_id": household.id if household else None},
    )
    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user),
        default_household_id=household.id if household else None,
    )


@router.get("/me", response_model=UserOut)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    user = db.scalar(
        select(User).options(joinedload(User.preferences)).where(User.id == current_user.id)
    )
    return UserOut.model_validate(user)


@router.patch("/preferences", response_model=UserPreferenceOut)
def update_preferences(
    payload: UserPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferenceOut:
    prefs = db.scalar(select(UserPreference).where(UserPreference.user_id == current_user.id))
    if not prefs:
        prefs = UserPreference(user_id=current_user.id)
        db.add(prefs)
        db.flush()

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(prefs, field, val)
    db.commit()
    db.refresh(prefs)
    return UserPreferenceOut.model_validate(prefs)
