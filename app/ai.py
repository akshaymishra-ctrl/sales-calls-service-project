from __future__ import annotations

import os
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
from transformers import pipeline
from .config import settings

# Cached model instances (lazy initialization)
_EMB_MODEL = None
_SENT_MODEL = None


def embeddings_model() -> SentenceTransformer:
    """
    Return a shared instance of the embeddings model.
    Lazily loads on first call.
    """
    global _EMB_MODEL
    if _EMB_MODEL is None:
        _EMB_MODEL = SentenceTransformer(settings.embeddings_model)
    return _EMB_MODEL


def sentiment_model():
    """
    Return a shared instance of the sentiment analysis model.
    Lazily loads on first call.
    """
    global _SENT_MODEL
    if _SENT_MODEL is None:
        _SENT_MODEL = pipeline("sentiment-analysis", model=settings.sentiment_model)
    return _SENT_MODEL


def embed_text(text: str) -> np.ndarray:
    """
    Generate a normalized embedding vector for a given text.
    """
    return np.array(
        embeddings_model().encode(text, normalize_embeddings=True),
        dtype=np.float32
    )


def score_sentiment(text: str) -> float:
    """
    Score sentiment as a float in [-1, 1], where positive values
    indicate positive sentiment and negative values indicate negative sentiment.
    """
    result = sentiment_model()(text[:4000])[0]  # clip to 4k chars for speed
    label = result["label"].upper()
    score = float(result["score"])
    return score if "POS" in label else -score


def cosine_top_k(query_vec: np.ndarray, mat: np.ndarray, k: int = 5) -> list[int]:
    """
    Return indices of top-k most similar vectors to the query vector.
    """
    sims = cosine_similarity([query_vec], mat)[0]
    return np.argsort(-sims)[:k].tolist()


def coaching_nudges(talk_ratio: float, sentiment: float, has_openai: bool) -> list[str]:
    """
    Generate up to 3 short coaching tips for an agent based on talk ratio and sentiment.
    Uses OpenAI if available; otherwise falls back to heuristic tips.
    """
    if has_openai and settings.openai_api_key:
        try:
            import openai  # type: ignore
            client = openai.OpenAI(api_key=settings.openai_api_key)

            prompt = (
                f"Agent talk ratio: {talk_ratio:.2f}, customer sentiment: {sentiment:.2f}. "
                "Give 3 coaching tips under 40 words each for the agent."
            )

            chat = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                n=1
            )

            text = chat.choices[0].message.content
            tips = [t.strip("- *\n ") for t in text.split("\n") if t.strip()][:3]
            return [t[:180] for t in tips]

        except Exception:
            # Fail silently and fall back to heuristics
            pass

    # --- Fallback heuristic-based tips ---
    tips: list[str] = []

    if talk_ratio > 0.65:
        tips.append("Pause more and ask open questions; aim for a 50–60% talk ratio.")
    else:
        tips.append("Good balance—continue mirroring and summarising key points.")

    if sentiment < 0:
        tips.append("Acknowledge frustration and restate the goal before proposing solutions.")
    else:
        tips.append("Reinforce positives and transition to next steps with clear, time-bound actions.")

    tips.append("Confirm resolution by asking the customer to recap agreed actions.")

    return tips[:3]
