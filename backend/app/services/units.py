import re
from typing import Tuple

# Canonical unit families -> base unit & multiplier
MASS_UNITS = {
    "mg": 0.001,
    "g": 1.0,
    "gm": 1.0,
    "gms": 1.0,
    "gram": 1.0,
    "grams": 1.0,
    "kg": 1000.0,
    "kgs": 1000.0,
}

VOLUME_UNITS = {
    "ml": 1.0,
    "l": 1000.0,
    "litre": 1000.0,
    "litres": 1000.0,
    "liter": 1000.0,
    "liters": 1000.0,
    "tsp": 5.0,
    "tbsp": 15.0,
    "cup": 240.0,
    "cups": 240.0,
}

COUNT_UNITS = {
    "pcs": 1.0,
    "pc": 1.0,
    "piece": 1.0,
    "pieces": 1.0,
    "clove": 1.0,
    "cloves": 1.0,
    "bunch": 1.0,
    "bunches": 1.0,
    "sprig": 1.0,
    "sprigs": 1.0,
    "slice": 1.0,
    "slices": 1.0,
    "packet": 1.0,
    "packets": 1.0,
    "pinch": 0.1,
    "pinches": 0.1,
    "leaf": 1.0,
    "leaves": 1.0,
}

# Approximate average piece weight in grams for common Indian kitchen items
APPROX_PIECE_GRAMS = {
    "onion": 100.0,
    "tomato": 90.0,
    "potato": 120.0,
    "green chilli": 5.0,
    "garlic": 4.0,
    "lemon": 45.0,
    "egg": 55.0,
    "banana": 110.0,
    "curry leaves": 1.0,
    "coriander leaves": 40.0,
    "bread": 30.0,
    "carrot": 75.0,
    "capsicum": 110.0,
    "cucumber": 180.0,
    "brinjal": 120.0,
    "okra": 15.0,
}


def normalize_unit(unit: str) -> str:
    u = (unit or "g").strip().lower()
    aliases = {
        "gm": "g",
        "gms": "g",
        "gram": "g",
        "grams": "g",
        "kgs": "kg",
        "liter": "l",
        "liters": "l",
        "litre": "l",
        "litres": "l",
        "pc": "pcs",
        "piece": "pcs",
        "pieces": "pcs",
        "cups": "cup",
        "bunches": "bunch",
        "cloves": "clove",
        "sprigs": "sprig",
        "slices": "slice",
        "packets": "packet",
        "leaves": "leaf",
    }
    return aliases.get(u, u)


def canonicalize_name(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (name or "").lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def unit_family(unit: str) -> str:
    u = normalize_unit(unit)
    if u in MASS_UNITS:
        return "mass"
    if u in VOLUME_UNITS:
        return "volume"
    if u in COUNT_UNITS:
        return "count"
    return "other"


def convert_quantity(quantity: float, from_unit: str, to_unit: str, item_name: str = "") -> Tuple[float, bool]:
    """Convert quantity between units. Returns (converted_value, exact_conversion_flag)."""
    u_from = normalize_unit(from_unit)
    u_to = normalize_unit(to_unit)
    if u_from == u_to:
        return float(quantity), True

    fam_from = unit_family(u_from)
    fam_to = unit_family(u_to)

    if fam_from == fam_to == "mass":
        grams = float(quantity) * MASS_UNITS[u_from]
        return grams / MASS_UNITS[u_to], True

    if fam_from == fam_to == "volume":
        ml = float(quantity) * VOLUME_UNITS[u_from]
        return ml / VOLUME_UNITS[u_to], True

    if fam_from == fam_to == "count":
        if u_from == "pinch" or u_to == "pinch":
            base = float(quantity) * COUNT_UNITS[u_from]
            return base / COUNT_UNITS[u_to], False
        return float(quantity), True

    # Cross-family approximations (e.g., pcs <-> g, cup <-> g, tsp <-> g)
    grams = to_estimated_grams(float(quantity), u_from, item_name)
    if fam_to == "mass":
        return grams / MASS_UNITS[u_to], False
    if fam_to == "volume":
        # Approximate density ~1 g/ml for general kitchen conversions
        return grams / VOLUME_UNITS[u_to], False
    if fam_to == "count":
        piece_g = _lookup_piece_grams(item_name)
        return grams / piece_g, False

    return float(quantity), False


def _lookup_piece_grams(item_name: str) -> float:
    key = canonicalize_name(item_name)
    for token, grams in APPROX_PIECE_GRAMS.items():
        if token in key:
            return grams
    return 50.0


def to_estimated_grams(quantity: float, unit: str, item_name: str = "") -> float:
    """Estimate gram weight for nutrition and cross-unit math."""
    u = normalize_unit(unit)
    if u in MASS_UNITS:
        return float(quantity) * MASS_UNITS[u]
    if u in VOLUME_UNITS:
        ml = float(quantity) * VOLUME_UNITS[u]
        # Dry grains/flours in cups weigh ~140-180g per 240ml cup; spices ~2.5g/tsp
        key = canonicalize_name(item_name)
        if u == "cup" and any(w in key for w in ("rice", "dal", "lentil", "atta", "flour", "poha", "oats", "rava", "suji")):
            return float(quantity) * 165.0
        if u in ("tsp", "tbsp") and any(w in key for w in ("powder", "masala", "turmeric", "chilli", "cumin", "mustard", "salt", "sugar")):
            return float(quantity) * (3.0 if u == "tsp" else 9.0)
        return ml
    if u == "pinch":
        return float(quantity) * 0.5
    if u == "bunch":
        return float(quantity) * 80.0
    if u in COUNT_UNITS:
        return float(quantity) * _lookup_piece_grams(item_name)
    return float(quantity) * 50.0
