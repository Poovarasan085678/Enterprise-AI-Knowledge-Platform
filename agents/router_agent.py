from loguru import logger

CONVERSATIONAL_PATTERNS = {
    "hi", "hello", "hey", "thanks", "thank you", "bye", "goodbye",
    "how are you", "who are you", "what can you do",
}


def route_query(query: str) -> str:
    """
    Decide the strategy for this query.
    Returns: "conversational" or "retrieval"
    """
    normalized = query.strip().lower().rstrip("!?.")

    if normalized in CONVERSATIONAL_PATTERNS:
        logger.info(f"Router: '{query}' classified as conversational")
        return "conversational"

    logger.info(f"Router: '{query}' classified as retrieval")
    return "retrieval"