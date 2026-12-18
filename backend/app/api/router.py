from fastapi import APIRouter

from app.api.routes import (
    ammu,
    analytics,
    auth,
    copilot,
    decision,
    groceries,
    households,
    ingredients,
    meal_plans,
    nutrition,
    pantry,
    recipes,
    waste,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(households.router)
api_router.include_router(ingredients.router)
api_router.include_router(pantry.router)
api_router.include_router(recipes.router)
api_router.include_router(decision.router)
api_router.include_router(meal_plans.router)
api_router.include_router(groceries.router)
api_router.include_router(nutrition.router)
api_router.include_router(waste.router)
api_router.include_router(ammu.router)
api_router.include_router(copilot.router)
api_router.include_router(analytics.router)
