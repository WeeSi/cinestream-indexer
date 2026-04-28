"""
Wrapper sentence-transformers optimisé pour Elasticsearch kNN.
Singleton model + batch encoding + normalisation cohérente.
"""

import logging
import numpy as np
from sentence_transformers import SentenceTransformer

from config import EMBEDDING_MODEL, EMBEDDING_BATCH

log = logging.getLogger(__name__)

_model = None


# ─────────────────────────────────────────────────────────────────────────────
# Model singleton
# ─────────────────────────────────────────────────────────────────────────────

def get_model() -> SentenceTransformer:
    global _model

    if _model is None:
        log.info(f"Chargement modèle embeddings : {EMBEDDING_MODEL}")
        log.info("Téléchargement initial possible (~100MB)")

        _model = SentenceTransformer(EMBEDDING_MODEL)

        log.info("Modèle chargé avec succès")

    return _model


# ─────────────────────────────────────────────────────────────────────────────
# Encoding batch
# ─────────────────────────────────────────────────────────────────────────────

def encode_texts(texts: list[str]) -> list[list[float]]:
    model = get_model()

    if not texts:
        return []

    vectors = []

    for i in range(0, len(texts), EMBEDDING_BATCH):
        batch = texts[i:i + EMBEDDING_BATCH]

        batch_vectors = model.encode(
            batch,
            batch_size=EMBEDDING_BATCH,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        vectors.extend(batch_vectors.tolist())

    return vectors


# ─────────────────────────────────────────────────────────────────────────────
# User profile embedding
# ─────────────────────────────────────────────────────────────────────────────

def encode_user_profile(
    favorite_genre_names: list[str],
    watch_history_texts: list[str],
    weights: list[float] | None = None,
) -> list[float]:

    texts = [
        f"Genres favoris: {', '.join(favorite_genre_names)}."
    ] + watch_history_texts

    vectors = np.array(encode_texts(texts), dtype=np.float32)

    if len(vectors) == 0:
        return [0.0] * 384

    if weights and len(weights) == len(vectors):
        w = np.array(weights, dtype=np.float32)
        w = w / w.sum()
        profile = np.average(vectors, axis=0, weights=w)
    else:
        profile = np.mean(vectors, axis=0)

    # Normalisation finale (UNE seule fois)
    norm = np.linalg.norm(profile)
    if norm > 0:
        profile = profile / norm

    return profile.tolist()
