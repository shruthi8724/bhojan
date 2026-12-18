from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_household
from app.models.household import Household
from app.schemas.analytics import AnalyticsOverview
from app.services.analytics_service import build_analytics_overview

router = APIRouter(prefix="/analytics", tags=["Kitchen Analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
def get_analytics_overview(
    household: Household = Depends(get_current_household),
    db: Session = Depends(get_db),
) -> AnalyticsOverview:
    return build_analytics_overview(db, household)
