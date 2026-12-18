import hashlib
import math
from typing import Iterable, List

EMBEDDING_DIM = 64


def generate_text_embedding(text: str, dim: int = EMBEDDING_DIM) -> List[float]:
    """
    Deterministic, zero-dependency semantic hash embedding for culinary RAG.
    Maps unigrams, bigrams, and character 3-grams into a normalized L2 vector.
    """
    vec = [0.0] * dim
    cleaned = (text or "").lower().strip()
    if not cleaned:
        return vec

    tokens = [t for t in cleaned.replace(",", " ").replace(".", " ").split() if t]
    features: List[str] = []
    features.extend(tokens)
    for i in range(len(tokens) - 1):
        features.append(f"{tokens[i]}_{tokens[i+1]}")
    for token in tokens:
        if len(token) >= 3:
            for j in range(len(token) - 2):
                features.append(token[j : j + 3])

    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:2], "big") % dim
        sign = 1.0 if (digest[2] % 2 == 0) else -1.0
        weight = 2.0 if "_" in feat else (1.5 if len(feat) > 3 else 0.6)
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [round(v / norm, 6) for v in vec]
    return vec


def cosine_similarity(a: Iterable[float], b: Iterable[float]) -> float:
    va = list(a)
    vb = list(b)
    if not va or not vb or len(va) != len(vb):
        return 0.0
    dot = sum(x * y for x, y in zip(va, vb))
    na = math.sqrt(sum(x * x for x in va))
    nb = math.sqrt(sum(y * y for y in vb))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
