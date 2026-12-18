# BHOJAN — System Architecture & Database Overview

## 1. High-Level Architecture

```
React + TypeScript + Vite Frontend (17 pages)
                 │  REST + JWT (JSON over HTTP)
                 ▼
FastAPI Backend (/api/v1/*)
  ├── Auth & Household Isolation (PyJWT + bcrypt)
  ├── Household Digital Kitchen Twin (kitchen_twin.py)
  ├── Kitchen Decision Engine (decision_engine.py)
  ├── Smart Pantry & Unit Converter (pantry.py, units.py)
  ├── Food Waste Prevention Engine (waste_engine.py)
  ├── Smart Grocery Optimizer (grocery_optimizer.py)
  ├── Nutrition Intelligence (nutrition_service.py)
  ├── Recipe Intelligence (recipe_intelligence.py)
  ├── AMMU Grounded RAG Agent & Cooking Copilot (ammu_agent.py, copilot.py)
  └── Configurable LLM Adapter + Deterministic Fallback (llm_service.py)
                 │  SQLAlchemy 2.0 + Alembic
                 ▼
PostgreSQL 16 (+ pgvector extension via Docker Compose)
```

## 2. Database Relationship Overview (21 Tables)

- **Identity & Household**: `users` -> `user_preferences`, `users` -> `households` -> `household_members` -> (`dietary_preferences`, `allergens`).
- **Smart Pantry**: `ingredients` (master catalog with regional names, INR reference costs, allergen tags, semantic embedding vectors) <- `pantry_inventory` -> `inventory_transactions`.
- **Culinary & Nutrition**: `recipes` -> (`recipe_ingredients`, `recipe_instructions`, `nutrition_info`). `ingredients` also link to per-100g `nutrition_info`.
- **Planning & Waste**: `households` -> `meal_plans`, `grocery_lists` -> `grocery_list_items`, `grocery_purchases`, `food_waste_records`, `cooking_sessions`.
- **AMMU Conversational Memory**: `ai_conversations` -> `ai_messages` (stores retrieved context summary and AI vs deterministic fallback flags).

## 3. Core API Endpoints (`/api/v1`)

| Domain | Endpoints |
|---|---|
| Health | `GET /`, `GET /health` |
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `PATCH /auth/preferences` |
| Households | `GET/POST /households`, `GET/PATCH /households/{id}`, `GET /households/{id}/kitchen-twin`, `POST/PATCH/DELETE /households/{id}/members` |
| Ingredients | `GET/POST /ingredients` |
| Smart Pantry | `GET/POST /pantry`, `PATCH/DELETE /pantry/{id}`, `POST /pantry/{id}/consume`, `POST /pantry/{id}/discard`, `GET /pantry/alerts/summary`, `GET /pantry/history/transactions` |
| Recipes | `GET/POST /recipes`, `GET /recipes/{id}`, `POST /recipes/{id}/favorite`, `POST /recipes/parse-text`, `POST /recipes/import-url` |
| Decision Engine | `POST /decision/recommend`, `POST /decision/select-meal` |
| Meal Plans | `GET/POST /meal-plans`, `PATCH/DELETE /meal-plans/{id}` |
| Groceries | `GET /groceries/lists`, `POST /groceries/lists/generate`, `POST /groceries/lists/{id}/items`, `POST /groceries/items/{id}/purchase`, `GET /groceries/purchases` |
| Nutrition | `GET /nutrition/recipes/{id}`, `GET /nutrition/daily-summary` |
| Food Waste | `GET /waste/report`, `GET/POST /waste/records` |
| AMMU | `GET /ammu/status`, `POST /ammu/chat`, `GET /ammu/conversations` |
| Cooking Copilot | `GET/POST /copilot/sessions`, `PATCH /copilot/sessions/{id}/step`, `POST /copilot/sessions/{id}/ask` |
| Analytics | `GET /analytics/overview` |
