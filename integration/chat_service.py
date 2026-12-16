"""Thin wrapper around the chatbot module so the interface never crashes.

If the chatbot package, its dependencies or the Gemini API key are missing,
the interface falls back to manual specialty selection (as the project requires).
"""


def create_chatbot():
    """Return a VitaWayChatbot, or None if it cannot be created."""
    try:
        from chatbot.llm_chatbot import VitaWayChatbot
        return VitaWayChatbot()
    except Exception:
        return None


def llm_configured():
    """True if a Gemini API key was found (the key itself is never shown)."""
    try:
        from chatbot import llm_integration
        return llm_integration.client is not None
    except Exception:
        return False
