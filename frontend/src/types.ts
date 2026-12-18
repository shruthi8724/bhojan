export interface UserPreference {
  default_currency: string;
  preferred_language: string;
  preferred_cuisines: string[];
  daily_calorie_target: number;
  daily_protein_target_g: number;
  default_cooking_time_mins: number;
  measurement_system: string;
  ammu_tone: string;
  notes?: string | null;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
  preferences?: UserPreference | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
  default_household_id?: number | null;
}

export interface DietaryPreference {
  id: number;
  preference_name: string;
  preference_type: string;
  strictness: string;
  notes?: string | null;
}

export interface Allergen {
  id: number;
  allergen_name: string;
  severity: string;
  notes?: string | null;
}

export interface HouseholdMember {
  id: number;
  household_id: number;
  name: string;
  age_group: string;
  diet_type: string;
  spice_tolerance: string;
  food_preferences: string[];
  preferred_cuisines: string[];
  nutrition_goals: string[];
  calorie_target?: number | null;
  is_active: boolean;
  dietary_preferences: DietaryPreference[];
  allergens: Allergen[];
}

export interface Household {
  id: number;
  owner_user_id: number;
  name: string;
  region: string;
  city?: string | null;
  daily_budget_inr: number;
  monthly_grocery_budget_inr: number;
  default_servings: number;
  preferred_cuisines: string[];
  kitchen_notes?: string | null;
  created_at: string;
  members: HouseholdMember[];
}

export interface PantryItem {
  id: number;
  household_id: number;
  ingredient_id?: number | null;
  item_name: string;
  category: string;
  quantity: number;
  unit: string;
  min_stock_threshold: number;
  purchase_date?: string | null;
  actual_expiry_date?: string | null;
  estimated_freshness_score: number;
  freshness_basis: string;
  storage_location: string;
  purchase_price_inr?: number | null;
  notes?: string | null;
  last_used_at?: string | null;
  created_at: string;
  updated_at: string;
  is_low_stock: boolean;
  days_until_actual_expiry?: number | null;
  expiry_alert_level: string;
  safety_notice: string;
}

export interface InventoryTransaction {
  id: number;
  item_name: string;
  transaction_type: string;
  quantity_delta: number;
  unit: string;
  estimated_value_inr: number;
  reason?: string | null;
  created_at: string;
}

export interface NutritionInfo {
  basis: string;
  calories_kcal: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
  sugar_g: number;
  sodium_mg: number;
  data_source: string;
  is_estimated: boolean;
  assumptions?: string | null;
}

export interface RecipeIngredient {
  id: number;
  ingredient_id?: number | null;
  ingredient_name: string;
  quantity: number;
  unit: string;
  preparation_note?: string | null;
  is_optional: boolean;
  substitute_suggestions: string[];
}

export interface RecipeInstruction {
  id: number;
  step_number: number;
  instruction_text: string;
  duration_minutes?: number | null;
  timer_label?: string | null;
  copilot_tip?: string | null;
}

export interface Recipe {
  id: number;
  household_id?: number | null;
  name: string;
  slug: string;
  description: string;
  region: string;
  cuisine_type: string;
  meal_type: string;
  cooking_method: string;
  is_vegetarian: boolean;
  is_vegan: boolean;
  prep_time_mins: number;
  cook_time_mins: number;
  total_time_mins: number;
  base_servings: number;
  difficulty: string;
  dietary_tags: string[];
  allergen_tags: string[];
  culinary_notes?: string | null;
  source_type: string;
  source_url?: string | null;
  is_favorite: boolean;
  created_at: string;
  ingredients: RecipeIngredient[];
  instructions: RecipeInstruction[];
  nutrition?: NutritionInfo | null;
}

export interface IngredientMatchDetail {
  ingredient_name: string;
  required_quantity: number;
  required_unit: string;
  available_quantity: number;
  missing_quantity: number;
  status: string;
  estimated_missing_cost_inr: number;
  is_expiring_soon: boolean;
  substitutes: string[];
}

export interface MealRecommendation {
  recipe_id: number;
  recipe_name: string;
  region: string;
  meal_type: string;
  is_vegetarian: boolean;
  prep_time_mins: number;
  cook_time_mins: number;
  total_time_mins: number;
  servings: number;
  estimated_missing_cost_inr: number;
  estimated_total_meal_cost_inr: number;
  pantry_coverage_pct: number;
  reason_for_recommendation: string;
  score_breakdown: {
    pantry_coverage_score: number;
    expiry_rescue_score: number;
    budget_fit_score: number;
    time_fit_score: number;
    nutrition_fit_score: number;
    cuisine_preference_score: number;
    total_score: number;
  };
  ingredients_available: IngredientMatchDetail[];
  missing_ingredients: IngredientMatchDetail[];
  expiring_ingredients_used: string[];
  nutrition_per_serving?: NutritionInfo | null;
  steps: RecipeInstruction[];
  dietary_warnings: string[];
}

export interface DecisionResponse {
  household_id: number;
  household_name: string;
  constraints_applied: Record<string, unknown>;
  kitchen_twin_snapshot: {
    pantry_count: number;
    expiring_soon_count: number;
    allergens_enforced: string[];
    strict_veg_household: boolean;
  };
  primary_recommendation?: MealRecommendation | null;
  alternatives: MealRecommendation[];
  blocked_for_safety_count: number;
  blocked_examples: { recipe_id: number; recipe_name: string; block_reasons: string[] }[];
  ai_used: boolean;
  fallback_used: boolean;
  explanation_source: string;
}

export interface MealPlan {
  id: number;
  household_id: number;
  recipe_id?: number | null;
  meal_name: string;
  planned_date: string;
  meal_type: string;
  servings: number;
  estimated_cost_inr: number;
  status: string;
  decision_reason?: string | null;
  created_at: string;
}

export interface GroceryListItem {
  id: number;
  grocery_list_id: number;
  ingredient_id?: number | null;
  item_name: string;
  category: string;
  required_quantity: number;
  pantry_available_quantity: number;
  missing_quantity: number;
  unit: string;
  estimated_cost_inr: number;
  actual_cost_inr?: number | null;
  priority: string;
  is_purchased: boolean;
  purchased_at?: string | null;
}

export interface GroceryList {
  id: number;
  household_id: number;
  title: string;
  budget_inr: number;
  status: string;
  notes?: string | null;
  created_at: string;
  items: GroceryListItem[];
  total_estimated_cost_inr: number;
  within_budget: boolean;
}

export interface GroceryPurchase {
  id: number;
  item_name: string;
  category: string;
  quantity: number;
  unit: string;
  cost_inr: number;
  store_name?: string | null;
  purchased_at: string;
}

export interface WasteReport {
  expiring_soon_items: {
    pantry_item_id: number;
    item_name: string;
    quantity: number;
    unit: string;
    actual_expiry_date?: string | null;
    days_remaining?: number | null;
    estimated_freshness_score: number;
    suggested_recipes: { recipe_id: number; recipe_name: string; region: string; total_time_mins: number }[];
  }[];
  frequently_unused_items: {
    pantry_item_id: number;
    item_name: string;
    quantity: number;
    unit: string;
    category: string;
    days_since_added_or_used: number;
  }[];
  monthly_waste_stats: {
    measured_discard_events_this_month: number;
    total_all_time_discard_events: number;
    estimated_monthly_loss_inr: number;
    by_reason: Record<string, number>;
    most_wasted_items: { item_name: string; discard_events: number }[];
  };
  purchasing_recommendations: string[];
  measurement_transparency_note: string;
}

export interface AIMessage {
  id: number;
  conversation_id: number;
  role: string;
  content: string;
  structured_payload?: Record<string, unknown> | null;
  retrieved_context_summary?: Record<string, unknown> | null;
  ai_provider: string;
  is_fallback: boolean;
  created_at: string;
}

export interface AIConversation {
  id: number;
  title: string;
  context_type: string;
  updated_at: string;
  messages: AIMessage[];
}

export interface CookingSession {
  id: number;
  recipe_id: number;
  servings: number;
  current_step: number;
  status: string;
  active_timers: { step_number: number; label: string; duration_minutes: number }[];
  notes?: string | null;
  started_at: string;
}

export interface AnalyticsOverview {
  pantry_overview: {
    total_items: number;
    low_stock_items: number;
    by_category: Record<string, number>;
    estimated_inventory_value_inr: number;
  };
  expiry_alerts_summary: {
    expired_count: number;
    critical_within_2_days: number;
    warning_within_5_days: number;
  };
  monthly_grocery_spend: {
    tracked_spend_inr: number;
    monthly_budget_inr: number;
    budget_utilization_pct: number;
    purchase_records_this_month: number;
  };
  food_waste_summary: {
    measured_discard_events_this_month: number;
    estimated_waste_loss_inr_this_month: number;
    all_time_discard_events: number;
  };
  frequently_used_ingredients: { item_name: string; consume_events: number }[];
  estimated_savings: {
    estimated_home_cooking_savings_inr: number;
    cooked_meals_counted: number;
    methodology: string;
    is_estimated: boolean;
  };
  meal_history_summary: {
    total_meal_plans: number;
    cooked_count: number;
    upcoming_planned_count: number;
    recent_meals: {
      id: number;
      meal_name: string;
      planned_date: string;
      meal_type: string;
      status: string;
      estimated_cost_inr: number;
    }[];
  };
  nutrition_summary: {
    meals_analyzed: number;
    avg_calories_per_serving: number;
    avg_protein_g_per_serving: number;
    avg_carbs_g_per_serving: number;
    avg_fat_g_per_serving: number;
    is_estimated: boolean;
  };
  spending_trends: { period: string; spend_inr: number; data_type: string }[];
  data_transparency_note: string;
}
