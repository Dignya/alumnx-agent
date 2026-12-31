"""Feedback + AI-evaluated sentiment. Human ratings always win; AI inference
only fills the gap when the user moved on without rating (Scope 3)."""
import json
import re

from sqlalchemy.orm import Session

from . import llm
from .config import settings
from .models import Conversation, Feedback, Message, TokenUsage
from .prompts import SENTIMENT_PROMPT


def set_human_feedback(db: Session, message_id: int, rating: str) -> None:
    rating = rating if rating in ("happy", "neutral", "unhappy") else "neutral"
    row = db.query(Feedback).filter(Feedback.message_id == message_id).first()
    if row:
        # a human rating may overwrite an AI-inferred one, never the reverse
        row.rating, row.source, row.confidence = rating, "human", None
    else:
        row = Feedback(message_id=message_id, rating=rating, source="human")
        db.add(row)
    db.commit()


async def maybe_infer(db: Session, conv: Conversation) -> None:
    """Called when a new user message arrives: if the previous assistant reply
    was never rated, classify the user's recent messages and store the result
    as ai_evaluated."""
    last_assistant = (db.query(Message)
                        .filter(Message.conversation_id == conv.id,
                                Message.role == "assistant")
                        .order_by(Message.id.desc()).first())
    if not last_assistant:
        return
    if db.query(Feedback).filter(Feedback.message_id == last_assistant.id).first():
        return  # already rated (by human or a previous inference)

    recent_user = [m.content for m in
                   db.query(Message)
                     .filter(Message.conversation_id == conv.id,
                             Message.role == "user")
                     .order_by(Message.id.desc()).limit(4).all()][::-1]
    if not recent_user:
        return

    convo = "\n".join(f"- {t}" for t in recent_user)
    try:
        out, (in_t, out_t) = await llm.generate(
            SENTIMENT_PROMPT,
            [{"role": "user", "parts": [{"text": convo}]}],
            json_mode=True, temperature=0.0)
        data = json.loads(re.sub(r"^```(json)?|```$", "", out.strip(), flags=re.M))
        rating = data.get("sentiment")
        if rating in ("happy", "neutral", "unhappy"):
            conf = float(data.get("confidence", 0.6))
            db.add(Feedback(message_id=last_assistant.id, rating=rating,
                            source="ai_evaluated", confidence=conf))
        in_price, out_price = settings.price_table.get(settings.chat_model, (0.25, 1.50))
        cost_usd = (in_t * in_price + out_t * out_price) / 1_000_000
        db.add(TokenUsage(
            conversation_id=conv.id, message_id=last_assistant.id,
            stage="sentiment", model=settings.chat_model,
            input_tokens=in_t, output_tokens=out_t,
            est_cost_usd=cost_usd, est_cost_inr=cost_usd * settings.usd_to_inr,
        ))
        db.commit()
    except Exception:
        pass  # sentiment inference must never break the chat flow
