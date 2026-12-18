from app.core.config import settings
from app.services.decision_engine import _expand_allergen_terms
from app.services.embeddings import cosine_similarity, generate_text_embedding
from app.services.llm_service import llm_service
from app.services.recipe_intelligence import parse_recipe_text
from app.services.seed_data import SEED_INGREDIENTS, SEED_RECIPES
from app.services.units import canonicalize_name, convert_quantity, to_estimated_grams


def test_unit_conversions_and_canonicalization():
    kg_to_g, exact = convert_quantity(1.5, "kg", "g", "Potato")
    assert exact is True
    assert kg_to_g == 1500.0

    l_to_ml, exact_v = convert_quantity(0.5, "l", "ml", "Cooking Oil")
    assert exact_v is True
    assert l_to_ml == 500.0

    assert canonicalize_name("Toor Dal (Kandi)") == "toor dal kandi"
    assert to_estimated_grams(2, "pcs", "Tomato") == 180.0


def test_allergen_synonym_expansion():
    peanut_terms = _expand_allergen_terms("peanut")
    assert "groundnut" in peanut_terms
    assert "moongphali" in peanut_terms

    dairy_terms = _expand_allergen_terms("dairy")
    assert "paneer" in dairy_terms
    assert "ghee" in dairy_terms


def test_embeddings_similarity_and_seed_integrity():
    v1 = generate_text_embedding("Telangana Tomato Pappu Toor Dal")
    v2 = generate_text_embedding("Telangana Pappu Tomato Dal")
    v3 = generate_text_embedding("Chocolate Ice Cream Cake")
    assert cosine_similarity(v1, v2) > cosine_similarity(v1, v3)
    assert len(SEED_INGREDIENTS) >= 40
    assert len(SEED_RECIPES) >= 18


def test_recipe_text_parser_and_llm_fallback():
    raw = """Telangana Pachi Pulusu
Ingredients:
20 g Tamarind
1 Onion
2 Green Chilli
Instructions:
1. Soak tamarind for 10 minutes and extract tangy juice.
2. Mix with crushed onion and green chilli.
"""
    parsed = parse_recipe_text(raw, default_region="Telangana", default_meal_type="lunch")
    assert parsed.success is True
    assert parsed.extracted_recipe is not None
    assert parsed.extracted_recipe.name == "Telangana Pachi Pulusu"
    assert len(parsed.extracted_recipe.ingredients) == 3
    assert len(parsed.extracted_recipe.instructions) == 2

    if not settings.ai_enabled:
        resp = llm_service.generate("System", "Hello", "Deterministic fallback reply")
        assert resp.ai_used is False
        assert resp.fallback_used is True
        assert resp.text == "Deterministic fallback reply"
