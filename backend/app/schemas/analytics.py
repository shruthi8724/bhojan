from typing import Dict, List

from pydantic import BaseModel


class AnalyticsOverview(BaseModel):
    pantry_overview: Dict[str, object]
    expiry_alerts_summary: Dict[str, object]
    monthly_grocery_spend: Dict[str, object]
    food_waste_summary: Dict[str, object]
    frequently_used_ingredients: List[Dict[str, object]]
    estimated_savings: Dict[str, object]
    meal_history_summary: Dict[str, object]
    nutrition_summary: Dict[str, object]
    spending_trends: List[Dict[str, object]]
    data_transparency_note: str
