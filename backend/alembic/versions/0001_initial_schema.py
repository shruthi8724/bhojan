"""Initial BHOJAN schema with 21 relational tables

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-14 18:26:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable pgvector if available in PostgreSQL server (e.g., pgvector/pgvector:pg16)
    conn = op.get_bind()
    try:
        conn.execute(sa.text("SAVEPOINT sp_pgvector"))
        conn.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.execute(sa.text("RELEASE SAVEPOINT sp_pgvector"))
    except Exception:
        conn.execute(sa.text("ROLLBACK TO SAVEPOINT sp_pgvector"))

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "user_preferences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("default_currency", sa.String(10), nullable=False, server_default="INR"),
        sa.Column("preferred_language", sa.String(30), nullable=False, server_default="en"),
        sa.Column("preferred_cuisines", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("daily_calorie_target", sa.Integer(), nullable=False, server_default="2000"),
        sa.Column("daily_protein_target_g", sa.Numeric(8, 2), nullable=False, server_default="60.0"),
        sa.Column("default_cooking_time_mins", sa.Integer(), nullable=False, server_default="35"),
        sa.Column("measurement_system", sa.String(20), nullable=False, server_default="metric_indian"),
        sa.Column("ammu_tone", sa.String(40), nullable=False, server_default="warm_family"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "households",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("region", sa.String(80), nullable=False, server_default="Telangana"),
        sa.Column("city", sa.String(80), nullable=True),
        sa.Column("daily_budget_inr", sa.Numeric(10, 2), nullable=False, server_default="300.0"),
        sa.Column("monthly_grocery_budget_inr", sa.Numeric(10, 2), nullable=False, server_default="9000.0"),
        sa.Column("default_servings", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("preferred_cuisines", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("kitchen_notes", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("daily_budget_inr >= 0", name="ck_household_daily_budget_nonneg"),
        sa.CheckConstraint("default_servings >= 1", name="ck_household_servings_pos"),
    )
    op.create_index("ix_households_owner_user_id", "households", ["owner_user_id"])

    op.create_table(
        "household_members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("age_group", sa.String(40), nullable=False, server_default="adult"),
        sa.Column("diet_type", sa.String(40), nullable=False, server_default="vegetarian"),
        sa.Column("spice_tolerance", sa.String(30), nullable=False, server_default="medium"),
        sa.Column("food_preferences", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("preferred_cuisines", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("nutrition_goals", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("calorie_target", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_household_members_household_id", "household_members", ["household_id"])

    op.create_table(
        "dietary_preferences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("household_members.id", ondelete="CASCADE"), nullable=False),
        sa.Column("preference_name", sa.String(80), nullable=False),
        sa.Column("preference_type", sa.String(40), nullable=False, server_default="restriction"),
        sa.Column("strictness", sa.String(30), nullable=False, server_default="strict"),
        sa.Column("notes", sa.String(255), nullable=True),
        sa.UniqueConstraint("member_id", "preference_name", name="uq_member_dietary_pref"),
    )
    op.create_index("ix_dietary_preferences_member_id", "dietary_preferences", ["member_id"])

    op.create_table(
        "allergens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("household_members.id", ondelete="CASCADE"), nullable=False),
        sa.Column("allergen_name", sa.String(80), nullable=False),
        sa.Column("severity", sa.String(30), nullable=False, server_default="severe"),
        sa.Column("notes", sa.String(255), nullable=True),
        sa.UniqueConstraint("member_id", "allergen_name", name="uq_member_allergen"),
    )
    op.create_index("ix_allergens_member_id", "allergens", ["member_id"])

    op.create_table(
        "ingredients",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.Column("canonical_key", sa.String(120), nullable=False, unique=True),
        sa.Column("category", sa.String(60), nullable=False, server_default="pantry"),
        sa.Column("default_unit", sa.String(30), nullable=False, server_default="g"),
        sa.Column("avg_cost_per_base_unit_inr", sa.Numeric(10, 4), nullable=False, server_default="0.1"),
        sa.Column("typical_shelf_life_days", sa.Integer(), nullable=False, server_default="14"),
        sa.Column("regional_names", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("allergen_tags", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("dietary_flags", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("substitutes", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("embedding_vector", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("is_perishable", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_ingredients_name", "ingredients", ["name"], unique=True)
    op.create_index("ix_ingredients_canonical_key", "ingredients", ["canonical_key"], unique=True)
    op.create_index("ix_ingredients_category", "ingredients", ["category"])

    op.create_table(
        "pantry_inventory",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("item_name", sa.String(120), nullable=False),
        sa.Column("category", sa.String(60), nullable=False, server_default="pantry"),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=False, server_default="0.0"),
        sa.Column("unit", sa.String(30), nullable=False, server_default="g"),
        sa.Column("min_stock_threshold", sa.Numeric(12, 3), nullable=False, server_default="100.0"),
        sa.Column("purchase_date", sa.Date(), nullable=True),
        sa.Column("actual_expiry_date", sa.Date(), nullable=True),
        sa.Column("estimated_freshness_score", sa.Integer(), nullable=False, server_default="90"),
        sa.Column("freshness_basis", sa.String(120), nullable=False, server_default="estimated_from_purchase_and_category"),
        sa.Column("storage_location", sa.String(60), nullable=False, server_default="pantry_shelf"),
        sa.Column("purchase_price_inr", sa.Numeric(10, 2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quantity >= 0", name="ck_pantry_qty_nonneg"),
        sa.CheckConstraint(
            "estimated_freshness_score >= 0 AND estimated_freshness_score <= 100",
            name="ck_pantry_freshness_range",
        ),
    )
    op.create_index("ix_pantry_inventory_household_id", "pantry_inventory", ["household_id"])
    op.create_index("ix_pantry_household_expiry", "pantry_inventory", ["household_id", "actual_expiry_date"])

    op.create_table(
        "inventory_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("pantry_item_id", sa.Integer(), sa.ForeignKey("pantry_inventory.id", ondelete="SET NULL"), nullable=True),
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("item_name", sa.String(120), nullable=False),
        sa.Column("transaction_type", sa.String(30), nullable=False),
        sa.Column("quantity_delta", sa.Numeric(12, 3), nullable=False),
        sa.Column("unit", sa.String(30), nullable=False),
        sa.Column("estimated_value_inr", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("reason", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_inventory_transactions_household_id", "inventory_transactions", ["household_id"])
    op.create_index("ix_inventory_transactions_created_at", "inventory_transactions", ["created_at"])

    op.create_table(
        "recipes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("slug", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("region", sa.String(80), nullable=False, server_default="Pan-Indian"),
        sa.Column("cuisine_type", sa.String(80), nullable=False, server_default="Indian"),
        sa.Column("meal_type", sa.String(40), nullable=False, server_default="lunch"),
        sa.Column("cooking_method", sa.String(80), nullable=False, server_default="stovetop"),
        sa.Column("is_vegetarian", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_vegan", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("prep_time_mins", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("cook_time_mins", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("base_servings", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("difficulty", sa.String(30), nullable=False, server_default="easy"),
        sa.Column("dietary_tags", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("allergen_tags", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("culinary_notes", sa.Text(), nullable=True),
        sa.Column("source_type", sa.String(40), nullable=False, server_default="curated"),
        sa.Column("source_url", sa.String(500), nullable=True),
        sa.Column("is_favorite", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("embedding_vector", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("base_servings >= 1", name="ck_recipe_servings_pos"),
        sa.CheckConstraint("prep_time_mins >= 0 AND cook_time_mins >= 0", name="ck_recipe_time_nonneg"),
    )
    op.create_index("ix_recipes_region", "recipes", ["region"])
    op.create_index("ix_recipes_meal_type", "recipes", ["meal_type"])

    op.create_table(
        "recipe_ingredients",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("ingredient_name", sa.String(120), nullable=False),
        sa.Column("quantity", sa.Numeric(10, 3), nullable=False),
        sa.Column("unit", sa.String(30), nullable=False, server_default="g"),
        sa.Column("preparation_note", sa.String(120), nullable=True),
        sa.Column("is_optional", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("substitute_suggestions", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
    )
    op.create_index("ix_recipe_ingredients_recipe_id", "recipe_ingredients", ["recipe_id"])

    op.create_table(
        "recipe_instructions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("step_number", sa.Integer(), nullable=False),
        sa.Column("instruction_text", sa.Text(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("timer_label", sa.String(80), nullable=True),
        sa.Column("copilot_tip", sa.String(300), nullable=True),
    )
    op.create_index("ix_recipe_instructions_recipe_id", "recipe_instructions", ["recipe_id"])

    op.create_table(
        "nutrition_info",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=True, unique=True),
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=True, unique=True),
        sa.Column("basis", sa.String(30), nullable=False, server_default="per_serving"),
        sa.Column("calories_kcal", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("protein_g", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("carbs_g", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("fat_g", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("fiber_g", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("sugar_g", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("sodium_mg", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("data_source", sa.String(160), nullable=False),
        sa.Column("is_estimated", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("assumptions", sa.Text(), nullable=True),
    )

    op.create_table(
        "meal_plans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("meal_name", sa.String(160), nullable=False),
        sa.Column("planned_date", sa.Date(), nullable=False),
        sa.Column("meal_type", sa.String(40), nullable=False, server_default="dinner"),
        sa.Column("servings", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("estimated_cost_inr", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("status", sa.String(30), nullable=False, server_default="planned"),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_meal_plans_household_id", "meal_plans", ["household_id"])
    op.create_index("ix_meal_plans_planned_date", "meal_plans", ["planned_date"])

    op.create_table(
        "grocery_lists",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(140), nullable=False),
        sa.Column("budget_inr", sa.Numeric(10, 2), nullable=False, server_default="1000.0"),
        sa.Column("status", sa.String(30), nullable=False, server_default="active"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_grocery_lists_household_id", "grocery_lists", ["household_id"])

    op.create_table(
        "grocery_list_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("grocery_list_id", sa.Integer(), sa.ForeignKey("grocery_lists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("item_name", sa.String(120), nullable=False),
        sa.Column("category", sa.String(60), nullable=False, server_default="pantry"),
        sa.Column("required_quantity", sa.Numeric(12, 3), nullable=False, server_default="0.0"),
        sa.Column("pantry_available_quantity", sa.Numeric(12, 3), nullable=False, server_default="0.0"),
        sa.Column("missing_quantity", sa.Numeric(12, 3), nullable=False, server_default="0.0"),
        sa.Column("unit", sa.String(30), nullable=False, server_default="g"),
        sa.Column("estimated_cost_inr", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("actual_cost_inr", sa.Numeric(10, 2), nullable=True),
        sa.Column("priority", sa.String(20), nullable=False, server_default="essential"),
        sa.Column("is_purchased", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("purchased_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_grocery_list_items_grocery_list_id", "grocery_list_items", ["grocery_list_id"])

    op.create_table(
        "grocery_purchases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("item_name", sa.String(120), nullable=False),
        sa.Column("category", sa.String(60), nullable=False, server_default="pantry"),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=False),
        sa.Column("unit", sa.String(30), nullable=False, server_default="g"),
        sa.Column("cost_inr", sa.Numeric(10, 2), nullable=False),
        sa.Column("store_name", sa.String(120), nullable=True),
        sa.Column("purchased_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("cost_inr >= 0", name="ck_purchase_cost_nonneg"),
    )
    op.create_index("ix_grocery_purchases_household_id", "grocery_purchases", ["household_id"])
    op.create_index("ix_grocery_purchases_purchased_at", "grocery_purchases", ["purchased_at"])

    op.create_table(
        "food_waste_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("pantry_item_id", sa.Integer(), sa.ForeignKey("pantry_inventory.id", ondelete="SET NULL"), nullable=True),
        sa.Column("ingredient_id", sa.Integer(), sa.ForeignKey("ingredients.id", ondelete="SET NULL"), nullable=True),
        sa.Column("item_name", sa.String(120), nullable=False),
        sa.Column("quantity_wasted", sa.Numeric(12, 3), nullable=False),
        sa.Column("unit", sa.String(30), nullable=False, server_default="g"),
        sa.Column("reason", sa.String(80), nullable=False, server_default="expired"),
        sa.Column("estimated_loss_inr", sa.Numeric(10, 2), nullable=False, server_default="0.0"),
        sa.Column("was_past_actual_expiry", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("notes", sa.String(300), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_food_waste_records_household_id", "food_waste_records", ["household_id"])

    op.create_table(
        "cooking_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("servings", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("current_step", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(30), nullable=False, server_default="in_progress"),
        sa.Column("active_timers", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_cooking_sessions_household_id", "cooking_sessions", ["household_id"])

    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("household_id", sa.Integer(), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(160), nullable=False, server_default="Chat with Ammu"),
        sa.Column("context_type", sa.String(40), nullable=False, server_default="ammu_assistant"),
        sa.Column("related_recipe_id", sa.Integer(), sa.ForeignKey("recipes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_ai_conversations_household_id", "ai_conversations", ["household_id"])

    op.create_table(
        "ai_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("structured_payload", postgresql.JSONB(), nullable=True),
        sa.Column("retrieved_context_summary", postgresql.JSONB(), nullable=True),
        sa.Column("ai_provider", sa.String(40), nullable=False, server_default="deterministic_fallback"),
        sa.Column("is_fallback", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_ai_messages_conversation_id", "ai_messages", ["conversation_id"])


def downgrade() -> None:
    op.drop_table("ai_messages")
    op.drop_table("ai_conversations")
    op.drop_table("cooking_sessions")
    op.drop_table("food_waste_records")
    op.drop_table("grocery_purchases")
    op.drop_table("grocery_list_items")
    op.drop_table("grocery_lists")
    op.drop_table("meal_plans")
    op.drop_table("nutrition_info")
    op.drop_table("recipe_instructions")
    op.drop_table("recipe_ingredients")
    op.drop_table("recipes")
    op.drop_table("inventory_transactions")
    op.drop_table("pantry_inventory")
    op.drop_table("ingredients")
    op.drop_table("allergens")
    op.drop_table("dietary_preferences")
    op.drop_table("household_members")
    op.drop_table("households")
    op.drop_table("user_preferences")
    op.drop_table("users")
