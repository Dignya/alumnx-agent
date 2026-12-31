"""The agent core: routes each message, retrieves, generates, logs, persists.
Knowledge path (this module) + resume path (jobs.py) = the two flows in the
approved architecture. The router itself is deterministic code - no LLM."""
from collections import Counter
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from . import llm, rag
from .config import settings
from .cost import cost_inr, est_tokens
from .models import Conversation, Message, TokenUsage, User
from .prompts import CONTEXT_HEADER, SYSTEM_PROMPT
from . import sentiment as sentiment_mod

HISTORY_TURNS = 10          # recent turns sent as context
FALLBACK_TEXT = ("I don't have that in the Alumnx Knowledge Base yet. For anything "
                 "not covered, the team is on WhatsApp at +91 99490 14298 and "
                 "support@alumnx.com.")


def _history_messages(db: Session, conv: Conversation,
                      exclude_id: int | None = None) -> list[dict]:
    q = db.query(Message).filter(Message.conversation_id == conv.id)
    if exclude_id is not None:
        q = q.filter(Message.id != exclude_id)
    msgs = q.order_by(Message.id.desc()).limit(HISTORY_TURNS).all()[::-1]
    return [{"role": "user" if m.role == "user" else "assistant",
             "parts": [{"text": m.content}]} for m in msgs]


def _dominant_category(chunks: list[dict]) -> str:
    cats = [c["meta"].get("category", "general") for c in chunks]
    return Counter(cats).most_common(1)[0][0] if cats else "general"


def _log_usage(db: Session, conv_id: str, message_id: int | None, stage: str,
               model: str, input_tokens: int, output_tokens: int) -> TokenUsage:
    row = TokenUsage(
        conversation_id=conv_id, message_id=message_id, stage=stage, model=model,
        input_tokens=input_tokens, output_tokens=output_tokens,
        est_cost_usd=0.0, est_cost_inr=0.0)
    row.est_cost_usd = (input_tokens * settings.price_table.get(model, (0.25, 1.50))[0]
                        + output_tokens * settings.price_table.get(model, (0.25, 1.50))[1]) / 1_000_000
    row.est_cost_inr = row.est_cost_usd * settings.usd_to_inr
    db.add(row)
    db.commit()
    return row


def _touch(db: Session, conv: Conversation, title_from: str | None = None) -> None:
    conv.updated_at = datetime.now(timezone.utc)
    if title_from and conv.title == "New chat":
        conv.title = title_from.strip()[:60] or "New chat"
    db.commit()


async def answer(db: Session, user: User, conv: Conversation, question: str):
    """Knowledge path. Async generator yielding SSE-serializable dicts:
    {'type': 'token'|'done'|'error', ...}. Never raises to the stream."""
    try:
        # 1) Save the user's message FIRST so sentiment inference (step 2)
        #    can see this message as a reaction to the previous reply.
        um = Message(conversation_id=conv.id, role="user", content=question)
        db.add(um)
        db.commit()
        _touch(db, conv, title_from=question)
        yield {"type": "user_saved", "message_id": um.id}

        # 2) If the user skipped rating the previous reply, infer sentiment now
        await sentiment_mod.maybe_infer(db, conv)

        # 3) Retrieve (embed the question first)
        qvec = (await llm.embed([question]))[0]
        _log_usage(db, conv.id, um.id, "embedding", settings.embed_model,
                   est_tokens(question), 0)

        chunks = rag.query(qvec)
        best_sim = chunks[0]["sim"] if chunks else 0.0
        category = _dominant_category(chunks)
        um.question_category = category      # tag the QUESTION (analytics groups by it)
        db.commit()

        if not chunks:      # empty index - deterministic fallback
            am = Message(conversation_id=conv.id, role="assistant",
                         content=FALLBACK_TEXT, question_category="general",
                         meta={"fallback": True})
            db.add(am)
            db.commit()
            yield {"type": "token", "text": FALLBACK_TEXT}
            yield {"type": "done", "message_id": am.id, "category": "general",
                   "usage": {"input": 0, "output": 0}, "cost_inr": 0.0,
                   "fallback": True}
            return

        # 4) Grounded generation. Retrieval always supplies the candidates;
        #    the model decides "answered" vs "not in the Knowledge Base"
        #    (the eval showed similarities can't separate these - see README).
        context = "\n\n".join(
            f"[{i}] (section: {c['meta'].get('section_id')} "
            f"{c['meta'].get('section_title')})\n{c['text']}"
            for i, c in enumerate(chunks, 1))
        if best_sim < settings.similarity_threshold:
            context = (context +
                       "\n\n(No strongly matching passages - these are loose "
                       "candidates; the answer is probably not in the "
                       "Knowledge Base.)")
        messages = (_history_messages(db, conv, exclude_id=um.id)
                    + [{"role": "user",
                        "parts": [{"text": f"{CONTEXT_HEADER}\n\n{context}"}]},
                       {"role": "user", "parts": [{"text": question}]}])

        usage_out: dict = {}
        parts: list[str] = []
        async for tok in llm.generate_stream(SYSTEM_PROMPT, messages,
                                             usage_out=usage_out):
            parts.append(tok)
            yield {"type": "token", "text": tok}

        text = "".join(parts) or FALLBACK_TEXT
        am = Message(conversation_id=conv.id, role="assistant", content=text,
                     question_category=category)
        db.add(am)
        db.commit()

        in_t, out_t = usage_out.get("usage", (0, 0))
        row = _log_usage(db, conv.id, am.id, "generation",
                         settings.chat_model, in_t, out_t)
        yield {"type": "done", "message_id": am.id, "category": category,
               "usage": {"input": in_t, "output": out_t},
               "cost_inr": round(row.est_cost_inr, 4)}
    except Exception as e:  # keep the stream alive and honest
        yield {"type": "error", "error": str(e)[:300]}
