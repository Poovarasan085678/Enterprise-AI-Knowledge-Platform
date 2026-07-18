import os
from typing import Optional
from loguru import logger


class LocalLLM:
    """
    Runs a local LLM using llama-cpp-python.
    No API key needed — completely free and private.
    Model runs entirely on your machine.
    """

    def __init__(self, model_path: str):
        self.model_path = model_path
        self.llm = None
        self._load_model()

    def _load_model(self):
        """Load the GGUF model file."""
        if not os.path.exists(self.model_path):
            logger.warning(f"Model not found at {self.model_path}")
            logger.warning("Using fallback mode — download model.gguf to enable full LLM")
            return

        try:
            from llama_cpp import Llama
            logger.info(f"Loading LLM from {self.model_path}")
            self.llm = Llama(
                model_path=self.model_path,
                n_ctx=4096,
                n_threads=4,
                n_gpu_layers=0,
                verbose=False,
            )
            logger.info("LLM loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load LLM: {e}")
            self.llm = None

    def generate(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.1,
        stop: Optional[list] = None,
    ) -> str:
        """Generate a response from the LLM."""
        if self.llm is None:
            return self._fallback_response(prompt)

        try:
            response = self.llm(
                prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                stop=stop or ["USER:", "QUESTION:", "\n\n\n"],
                echo=False,
            )
            answer = response["choices"][0]["text"].strip()
            logger.info("LLM response generated successfully")
            return answer

        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            return self._fallback_response(prompt)

    def _fallback_response(self, prompt: str) -> str:
        """
        Fallback when model is not loaded.
        Extracts best sentence from context.
        """
        import re

        context_start = prompt.find("CONTEXT FROM DOCUMENTS:") + len("CONTEXT FROM DOCUMENTS:")
        context_end = prompt.find("USER QUESTION:")
        context = prompt[context_start:context_end].strip()

        question = prompt.split("USER QUESTION:")[-1].split("ANSWER:")[0].strip()
        question_words = set(question.lower().split())

        sentences = re.split(r'[.!?]', context)
        best_sentence = ""
        best_score = 0

        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:
                continue
            sentence_words = set(sentence.lower().split())
            score = len(question_words & sentence_words)
            if score > best_score:
                best_score = score
                best_sentence = sentence

        if best_sentence:
            return f"{best_sentence.strip()}."
        return "I found relevant documents but couldn't generate a complete answer. Please ensure the model file is downloaded."

    @property
    def is_loaded(self) -> bool:
        return self.llm is not None


_llm_instance = None


def get_llm(model_path: str) -> LocalLLM:
    """Get or create LLM singleton."""
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = LocalLLM(model_path)
    return _llm_instance