import asyncio
import logging
import time
import os
from typing import List, Dict, Any
from memory_store import ConversationMemory
from pydantic import BaseModel

# Optionally use Google Gemini for summarization (if available)
try:
    import google.generativeai as genai
    _HAS_GENAI = True
except Exception:
    _HAS_GENAI = False

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


class MemoryExtractor:
    """
    Watches a session chat history (list-like) and saves new messages to ConversationMemory.
    Use run_background(session_history) as an asyncio background task.
    """

    def __init__(self, user_id: str = "Harshit", interval: float = 2.0):
        self.user_id = user_id
        self.saved_message_count = 0
        self.memory = ConversationMemory(user_id)
        self.interval = interval

        # If genai available and GOOGLE_API_KEY set, configure it
        if _HAS_GENAI and os.getenv("GOOGLE_API_KEY"):
            try:
                genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
                logger.info("Google Generative AI configured for summarization.")
            except Exception as e:
                logger.warning(f"Could not configure Google GenAI: {e}")

    def _serialize_message(self, message: Any) -> Dict:
        """
        Convert message object into a plain dict with expected keys:
        {id, role, content, timestamp}
        Works with Pydantic objects, dicts, or objects with attributes.
        """
        try:
            if isinstance(message, BaseModel):
                msg = message.model_dump()
            elif isinstance(message, dict):
                msg = message.copy()
            else:
                # generic object: try attributes
                msg = {}
                for attr in ("id", "role", "content", "text", "created_at", "timestamp"):
                    if hasattr(message, attr):
                        val = getattr(message, attr)
                        if callable(val):
                            continue
                        msg[attr] = val
                # fallback: string representation
                if not msg:
                    msg = {"content": str(message)}
            # Normalize content field
            if "content" not in msg:
                if "text" in msg:
                    msg["content"] = msg.get("text")
                elif "message" in msg:
                    msg["content"] = msg.get("message")
            # ensure id
            if "id" not in msg:
                msg["id"] = msg.get("message_id") or f"m-{int(time.time() * 1000)}"
            # ensure role
            if "role" not in msg:
                msg["role"] = msg.get("author") or "user"
            # ensure timestamp
            if "timestamp" not in msg:
                msg["timestamp"] = time.time()
            return {
                "id": msg.get("id"),
                "role": msg.get("role"),
                "content": msg.get("content", "") if msg.get("content") is not None else "",
                "timestamp": msg.get("timestamp")
            }
        except Exception as e:
            logger.exception("Error serializing message, falling back to text.")
            return {"id": f"m-{int(time.time()*1000)}", "role": "user", "content": str(message), "timestamp": time.time()}

    async def _summarize_with_gemini(self, messages: List[Dict]) -> str:
        """
        Ask Gemini to summarise messages into a concise memory string.
        Falls back to local summarizer if gemini is not available.
        """
        if _HAS_GENAI and os.getenv("GOOGLE_API_KEY"):
            try:
                text = "\n".join([f"{m.get('role')}: {m.get('content')}" for m in messages])
                prompt = f"Summarize the important facts, preferences or persistent info in 2-3 sentences. Ignore chitchat.\n\n{text}"
                # Use a safe call that works with the installed genai version
                resp = genai.generate_text(model="gemini-1.5", prompt=prompt) if hasattr(genai, "generate_text") else None
                if resp and hasattr(resp, "text"):
                    return resp.text.strip()
                # newer genai may use different api
                if resp and isinstance(resp, dict) and resp.get("candidates"):
                    return resp["candidates"][0].get("content", "").strip()
            except Exception as e:
                logger.warning(f"Gemini summarization failed: {e}")

        # Fallback simple summarizer: pick the top user/system messages and join short snippets
        try:
            snippets = []
            for m in messages[-6:]:
                content = (m.get("content") or "").strip().replace("\n", " ")
                if content:
                    snippets.append(content[:180])
            summary = " | ".join(snippets)
            if len(summary) > 800:
                summary = summary[:800] + "..."
            return summary or "summary unavailable"
        except Exception:
            return "summary unavailable"

    async def run_background(self, session_history: List[Any]):
        """
        Run a background loop that watches session_history (list-like) for newly appended messages.
        Example: pass `session.history.items` or any list that grows over time.
        """
        logger.info("MemoryExtractor background loop started.")
        while True:
            try:
                await asyncio.sleep(self.interval)

                current_chat_history = session_history  # expecting list-like
                current_len = len(current_chat_history) if current_chat_history is not None else 0

                if current_len > self.saved_message_count:
                    # Grab new messages
                    new_slice = current_chat_history[self.saved_message_count:current_len]
                    serialized_msgs = [self._serialize_message(m) for m in new_slice]

                    # Summarize batch
                    summary = await self._summarize_with_gemini(serialized_msgs)

                    conversation_wrapper = {
                        "messages": serialized_msgs,
                        "summary": summary,
                        "timestamp": datetime_ts_now()
                    }

                    success = self.memory.save_conversation(conversation_wrapper)
                    if success:
                        logger.info(f"Memory saved: {summary[:120]}")
                    else:
                        logger.error("Failed to save memory batch.")

                    # update counter
                    self.saved_message_count = current_len
                else:
                    # nothing new
                    pass

            except Exception as e:
                logger.exception("Error in memory extractor loop (will continue): %s", e)
                # keep going even if an iteration errors


def datetime_ts_now():
    """Return ISO timestamp string for now."""
    from datetime import datetime
    return datetime.now().isoformat()
