from typing import List, Dict, Any, Optional
from loguru import logger


def build_prompt(
    query: str,
    context_chunks: List[Dict[str, Any]],
    chat_history: Optional[List[Dict[str, str]]] = None,
) -> str:
    context_text = ""
    for i, chunk in enumerate(context_chunks, 1):
        context_text += f"\n[Source {i} - Page {chunk.get('page_number', 'N/A')}]\n"
        context_text += chunk["content"] + "\n"

    history_text = ""
    if chat_history:
        for msg in chat_history[-10:]:
            role = "User" if msg["role"] == "user" else "Assistant"
            history_text += f"{role}: {msg['content']}\n"

    prompt = f"""You are an intelligent document assistant. Answer the user's question based ONLY on the provided context. If the answer is not in the context, say "I don't have enough information in the documents to answer this."

CONTEXT FROM DOCUMENTS:
{context_text}

CONVERSATION HISTORY:
{history_text}

USER QUESTION: {query}

ANSWER: """

    return prompt


def reason(
    query: str,
    context_chunks: List[Dict[str, Any]],
    chat_history: Optional[List[Dict[str, str]]] = None,
) -> str:
    """Reasoner Agent: build prompt and generate an answer from the LLM."""
    from app.core.config import settings
    from llm.local_llm import get_llm

    prompt = build_prompt(query, context_chunks, chat_history)

    llm = get_llm(settings.LLM_MODEL_PATH)
    answer = llm.generate(
        prompt=prompt,
        max_tokens=512,
        temperature=0.1,
    )

    logger.info("Reasoner: answer generated")
    return answer


def reason_conversational(query: str) -> str:
    """Reasoner Agent: handle simple conversational queries without retrieval."""
    normalized = query.strip().lower().rstrip("!?.")

    responses = {
        "hi": "Hello! I'm your document assistant. Ask me anything about your uploaded documents.",
        "hello": "Hi there! How can I help you with your documents today?",
        "hey": "Hey! What would you like to know about your documents?",
        "thanks": "You're welcome!",
        "thank you": "You're welcome! Let me know if you have more questions.",
        "bye": "Goodbye! Come back anytime you have more questions.",
        "goodbye": "Goodbye! Come back anytime you have more questions.",
        "how are you": "I'm doing well, thanks for asking! Ready to help with your documents.",
        "who are you": "I'm an AI assistant that answers questions based on your uploaded documents.",
        "what can you do": "I can answer questions about documents you've uploaded, using semantic search and a local LLM.",
    }

    return responses.get(normalized, "Hello! Ask me anything about your documents.")