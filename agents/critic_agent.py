from typing import List, Dict, Any
from loguru import logger


def critique(answer: str, context_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Critic Agent: check if the answer is supported by the retrieved context.
    """
    if not context_chunks:
        return {
            "is_grounded": False,
            "confidence": 0.0,
            "note": "No context was retrieved, so the answer cannot be verified.",
        }

    combined_context = " ".join(chunk["content"] for chunk in context_chunks).lower()
    context_words = set(combined_context.split())

    answer_words = [w for w in answer.lower().split() if len(w) > 4]
    if not answer_words:
        return {"is_grounded": True, "confidence": 1.0, "note": "Answer too short to evaluate meaningfully."}

    overlap = sum(1 for w in answer_words if w.strip(".,!?") in context_words)
    ratio = overlap / len(answer_words)

    is_grounded = ratio >= 0.15

    logger.info(f"Critic: grounding ratio={ratio:.2f}, is_grounded={is_grounded}")

    return {
        "is_grounded": is_grounded,
        "confidence": round(ratio, 3),
        "note": "Answer appears grounded in retrieved context." if is_grounded else "Answer may not be fully supported by the retrieved context.",
    }