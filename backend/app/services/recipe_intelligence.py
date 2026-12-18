import json
import re
from typing import List, Optional

from bs4 import BeautifulSoup
import httpx

from app.schemas.recipe import (
    RecipeCreate,
    RecipeIngredientIn,
    RecipeInstructionIn,
    RecipeParseResponse,
)

UNIT_PATTERN = r"(kg|kgs|gm|gms|g|mg|ml|litres|liters|litre|liter|l|tbsp|tsp|cups|cup|pcs|pc|pieces|piece|cloves|clove|bunch|bunches|pinch|slices|slice|packets|packet)"


def _parse_ingredient_line(line: str) -> RecipeIngredientIn:
    cleaned = re.sub(r"^[-*•\d.)\s]+", "", line).strip()
    # Match leading quantity + optional unit, e.g. "250 g paneer" or "2 tbsp oil" or "3 onions"
    match = re.match(
        rf"^(\d+(?:\.\d+)?(?:\s*/\s*\d+)?)\s*{UNIT_PATTERN}?\b\s*(.+)$",
        cleaned,
        flags=re.IGNORECASE,
    )
    if match:
        raw_qty = match.group(1).replace(" ", "")
        if "/" in raw_qty:
            num, den = raw_qty.split("/", 1)
            qty = round(float(num) / max(1.0, float(den)), 2)
        else:
            qty = float(raw_qty)
        unit = (match.group(2) or "pcs").lower()
        name = match.group(3).strip(" -:,.")
        return RecipeIngredientIn(
            ingredient_name=name[:120] or cleaned[:120],
            quantity=max(0.1, qty),
            unit=unit,
        )

    return RecipeIngredientIn(
        ingredient_name=cleaned[:120] or "Ingredient",
        quantity=1.0,
        unit="pcs",
    )


def parse_recipe_text(
    raw_text: str,
    default_region: str = "Pan-Indian",
    default_meal_type: str = "lunch",
) -> RecipeParseResponse:
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    if len(lines) < 2:
        return RecipeParseResponse(
            success=False,
            error_message="Please paste a recipe containing at least a title, ingredients, and preparation steps.",
        )

    title = lines[0].lstrip("#").strip()[:150]
    ingredients: List[RecipeIngredientIn] = []
    instructions: List[RecipeInstructionIn] = []
    section = "auto"

    for ln in lines[1:]:
        low = ln.lower().rstrip(":")
        if low in ("ingredients", "ingredient", "what you need"):
            section = "ingredients"
            continue
        if low in ("instructions", "method", "steps", "preparation", "directions"):
            section = "instructions"
            continue

        if section == "ingredients":
            ingredients.append(_parse_ingredient_line(ln))
        elif section == "instructions":
            step_text = re.sub(r"^\d+[.)]\s*", "", ln).strip()
            duration = _extract_minutes(step_text)
            instructions.append(
                RecipeInstructionIn(
                    step_number=len(instructions) + 1,
                    instruction_text=step_text,
                    duration_minutes=duration,
                    timer_label=f"Step {len(instructions) + 1} timer" if duration else None,
                )
            )
        else:
            # Heuristic split when headings are omitted
            if re.match(rf"^\d+(?:\.\d+)?\s*{UNIT_PATTERN}\b", ln, flags=re.IGNORECASE) or ln.startswith(("-", "*")):
                ingredients.append(_parse_ingredient_line(ln))
            else:
                step_text = re.sub(r"^\d+[.)]\s*", "", ln).strip()
                duration = _extract_minutes(step_text)
                instructions.append(
                    RecipeInstructionIn(
                        step_number=len(instructions) + 1,
                        instruction_text=step_text,
                        duration_minutes=duration,
                    )
                )

    warnings: List[str] = []
    if not ingredients:
        warnings.append("No explicit ingredient quantities detected; added placeholder from text.")
        ingredients.append(RecipeIngredientIn(ingredient_name="Mixed Ingredients", quantity=1, unit="pcs"))
    if not instructions:
        warnings.append("No explicit numbered steps detected; converted body into Step 1.")
        instructions.append(
            RecipeInstructionIn(step_number=1, instruction_text=" ".join(lines[1:])[:500])
        )

    total_step_mins = sum(s.duration_minutes or 0 for s in instructions)
    cook_time = max(10, total_step_mins or len(instructions) * 5)
    ing_blob = " ".join(i.ingredient_name.lower() for i in ingredients)
    is_veg = not any(m in ing_blob for m in ("chicken", "mutton", "fish", "prawn", "egg", "meat"))

    extracted = RecipeCreate(
        name=title,
        description=f"Imported via BHOJAN Recipe Intelligence text parser ({len(ingredients)} ingredients, {len(instructions)} steps).",
        region=default_region,
        cuisine_type="Indian",
        meal_type=default_meal_type,
        is_vegetarian=is_veg,
        prep_time_mins=10,
        cook_time_mins=cook_time,
        base_servings=2,
        ingredients=ingredients,
        instructions=instructions,
    )

    return RecipeParseResponse(
        success=True,
        extracted_recipe=extracted,
        warnings=warnings,
        extraction_method="deterministic_text_parser",
    )


def _extract_minutes(text: str) -> Optional[int]:
    m = re.search(r"(\d+)\s*(?:mins?|minutes?)", text, flags=re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


def _parse_iso_duration_mins(iso_str: str | None) -> int:
    if not iso_str:
        return 15
    hours = 0
    mins = 0
    hm = re.search(r"(\d+)H", iso_str, flags=re.IGNORECASE)
    mm = re.search(r"(\d+)M", iso_str, flags=re.IGNORECASE)
    if hm:
        hours = int(hm.group(1))
    if mm:
        mins = int(mm.group(1))
    total = hours * 60 + mins
    return total if total > 0 else 15


def import_recipe_from_url(url: str) -> RecipeParseResponse:
    """
    Fetch and parse structured Recipe JSON-LD from a URL.
    Honest error reporting: if the site blocks bots (403/401/429), times out,
    or lacks structured recipe data, returns an informative error telling the user
    to paste the recipe text instead. Never fabricates extraction.
    """
    if not url.startswith(("http://", "https://")):
        return RecipeParseResponse(
            success=False,
            error_message="URL must start with http:// or https://.",
        )

    try:
        with httpx.Client(
            timeout=12.0,
            follow_redirects=True,
            headers={"User-Agent": "BHOJAN-Recipe-Importer/1.0 (+https://bhojan.local)"},
        ) as client:
            resp = client.get(url)
    except Exception as exc:
        return RecipeParseResponse(
            success=False,
            error_message=(
                f"Could not reach the URL ({type(exc).__name__}). "
                "Please copy and paste the recipe text into the Paste Recipe tab."
            ),
        )

    if resp.status_code in (401, 403, 429):
        return RecipeParseResponse(
            success=False,
            error_message=(
                f"This website blocked automated extraction (HTTP {resp.status_code}). "
                "BHOJAN does not bypass site restrictions—please copy the recipe text and use 'Paste Recipe Text'."
            ),
        )
    if resp.status_code >= 400:
        return RecipeParseResponse(
            success=False,
            error_message=f"Website returned HTTP {resp.status_code}. Please paste the recipe text directly.",
        )

    soup = BeautifulSoup(resp.text, "html.parser")
    recipe_ld = None
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except Exception:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data])
        for entry in items:
            if not isinstance(entry, dict):
                continue
            rtype = entry.get("@type")
            if rtype == "Recipe" or (isinstance(rtype, list) and "Recipe" in rtype):
                recipe_ld = entry
                break
        if recipe_ld:
            break

    if not recipe_ld:
        return RecipeParseResponse(
            success=False,
            error_message=(
                "No structured Recipe metadata (JSON-LD) was found on this page. "
                "Please copy and paste the recipe text directly so BHOJAN can extract ingredients and steps accurately."
            ),
        )

    raw_ings = recipe_ld.get("recipeIngredient") or []
    ingredients = [_parse_ingredient_line(str(x)) for x in raw_ings if str(x).strip()]
    raw_steps = recipe_ld.get("recipeInstructions") or []
    instructions: List[RecipeInstructionIn] = []
    for step in raw_steps:
        text = step.get("text") if isinstance(step, dict) else str(step)
        text = (text or "").strip()
        if text:
            instructions.append(
                RecipeInstructionIn(
                    step_number=len(instructions) + 1,
                    instruction_text=text,
                    duration_minutes=_extract_minutes(text),
                )
            )

    if not ingredients or not instructions:
        return RecipeParseResponse(
            success=False,
            error_message="Structured metadata on this page was incomplete. Please paste the recipe text manually.",
        )

    name = str(recipe_ld.get("name") or "Imported Recipe")[:150]
    prep_mins = _parse_iso_duration_mins(recipe_ld.get("prepTime"))
    cook_mins = _parse_iso_duration_mins(recipe_ld.get("cookTime"))
    ing_blob = " ".join(i.ingredient_name.lower() for i in ingredients)
    is_veg = not any(m in ing_blob for m in ("chicken", "mutton", "fish", "prawn", "egg", "meat"))

    return RecipeParseResponse(
        success=True,
        extracted_recipe=RecipeCreate(
            name=name,
            description=str(recipe_ld.get("description") or "")[:400],
            region="Pan-Indian",
            cuisine_type=str(recipe_ld.get("recipeCuisine") or "Indian")[:60],
            meal_type="lunch",
            is_vegetarian=is_veg,
            prep_time_mins=prep_mins,
            cook_time_mins=cook_mins,
            base_servings=2,
            ingredients=ingredients,
            instructions=instructions,
        ),
        extraction_method="json_ld_schema_parser",
    )
