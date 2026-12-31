"""Dashboard aggregation - pure SQL roll-ups over the five tables.
Human feedback and AI-evaluated sentiment are always reported separately."""
from datetime import datetime, timezone

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from .config import settings
from .models import Conversation, Feedback, Message, TokenUsage


def _d(v):  # dates -> ISO for JSON
    return v.isoformat() if isinstance(v, datetime) else v


def build_dashboard(db: Session) -> dict:
    total_msgs = db.query(func.count(Message.id)).scalar() or 0
    user_msgs = db.query(func.count(Message.id)).filter(Message.role == "user").scalar() or 0
    asst_msgs = total_msgs - user_msgs

    tok = db.query(
        func.sum(TokenUsage.input_tokens), func.sum(TokenUsage.output_tokens),
        func.sum(TokenUsage.est_cost_usd), func.sum(TokenUsage.est_cost_inr),
    ).one()
    total_cost_inr = round(tok[3] or 0.0, 4)

    # question categories (from user messages, tagged at answer time)
    categories = [{"category": c or "general", "count": n} for c, n in
                  db.query(Message.question_category, func.count(Message.id))
                    .filter(Message.role == "user")
                    .group_by(Message.question_category).all()]
    categories.sort(key=lambda x: -x["count"])

    # sentiment split by source
    sentiment = {"human": {"happy": 0, "neutral": 0, "unhappy": 0},
                 "ai_evaluated": {"happy": 0, "neutral": 0, "unhappy": 0}}
    for source, rating, n in db.query(Feedback.source, Feedback.rating,
                                      func.count(Feedback.id)).group_by(
                                          Feedback.source, Feedback.rating).all():
        if source in sentiment and rating in sentiment[source]:
            sentiment[source][rating] = n
    rated = sum(sentiment["human"].values())
    feedback_rate = round(rated / asst_msgs, 3) if asst_msgs else 0.0

    # usage by stage
    stages = []
    for stage, m, i, o, cu, ci in db.query(
            TokenUsage.stage, TokenUsage.model,
            func.sum(TokenUsage.input_tokens), func.sum(TokenUsage.output_tokens),
            func.sum(TokenUsage.est_cost_usd), func.sum(TokenUsage.est_cost_inr)
            ).group_by(TokenUsage.stage, TokenUsage.model).all():
        stages.append({"stage": stage, "model": m, "input_tokens": i or 0,
                       "output_tokens": o or 0, "cost_usd": round(cu or 0, 6),
                       "cost_inr": round(ci or 0, 4)})

    # daily cost/tokens
    daily = [{"date": str(d), "tokens": (i or 0) + (o or 0), "cost_inr": round(c or 0, 4)}
             for d, i, o, c in db.query(
                 func.date(TokenUsage.created_at),
                 func.sum(TokenUsage.input_tokens),
                 func.sum(TokenUsage.output_tokens),
                 func.sum(TokenUsage.est_cost_inr))
             .group_by(func.date(TokenUsage.created_at)).all()]

    # conversation-level table
    convs = []
    for c in db.query(Conversation).order_by(Conversation.updated_at.desc()).limit(50):
        n_msgs = db.query(func.count(Message.id)).filter(
            Message.conversation_id == c.id).scalar() or 0
        n_tok = db.query(func.sum(TokenUsage.input_tokens + TokenUsage.output_tokens)
                         ).filter(TokenUsage.conversation_id == c.id).scalar() or 0
        c_cost = db.query(func.sum(TokenUsage.est_cost_inr)).filter(
            TokenUsage.conversation_id == c.id).scalar() or 0.0
        fb = (db.query(Feedback).join(Message, Feedback.message_id == Message.id)
                .filter(Message.conversation_id == c.id)
                .order_by(Feedback.id.desc()).first())
        convs.append({"id": c.id, "title": c.title, "messages": n_msgs,
                      "tokens": n_tok, "cost_inr": round(c_cost, 4),
                      "updated_at": _d(c.updated_at),
                      "sentiment": fb.rating if fb else None,
                      "feedback_source": fb.source if fb else None})

    return {
        "kpis": {
            "total_messages": total_msgs,
            "user_messages": user_msgs,
            "assistant_messages": asst_msgs,
            "total_input_tokens": tok[0] or 0,
            "total_output_tokens": tok[1] or 0,
            "total_cost_usd": round(tok[2] or 0.0, 6),
            "total_cost_inr": total_cost_inr,
            "feedback_rate": feedback_rate,
            "model": settings.chat_model,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        },
        "categories": categories,
        "sentiment": sentiment,
        "stages": stages,
        "daily": daily,
        "conversations": convs,
    }


async def fetch_budget() -> dict:
    """Remaining credit from the proxy's usage endpoint (Rs 50 budget)."""
    if not settings.gemini_api_key:
        return {"available": False}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                f"{settings.gemini_base_url}/v1/usage",
                headers={"Authorization": f"Bearer {settings.gemini_api_key}"})
            return {"available": True, "usage": r.json()}
    except Exception as e:
        return {"available": False, "error": str(e)[:150]}
