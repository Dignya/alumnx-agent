"""FastAPI app: WhatsApp-style chat agent for Alumnx AI Labs.
Run:  uvicorn app.main:app --reload   (from backend/)"""
import json
import os
import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from . import agent, analytics, jobs, sentiment
from .config import settings
from .db import SessionLocal, init_db
from .ingest import ingest
from .models import Conversation, Feedback, Message, TokenUsage, User
from .resume_parser import ALLOWED, MAX_BYTES

app = FastAPI(title="Alumnx AI Labs Agent", version="1.0.0")

# In dev the frontend runs on :5173; in production set FRONTEND_ORIGINS to the
# deployed URL(s), comma-separated.
origins = os.environ.get("FRONTEND_ORIGINS", "*").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins or ["*"],
                   allow_methods=["*"], allow_headers=["*"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_user(db: Session = Depends(get_db),
             x_user_token: str = Header(None)) -> User:
    if not x_user_token:
        raise HTTPException(401, "Missing X-User-Token header")
    user = db.query(User).filter(User.token == x_user_token).first()
    if not user:
        raise HTTPException(401, "Unknown user token - log in again")
    return user


@app.on_event("startup")
async def startup():
    init_db()
    n = await ingest()          # builds the KB index on first run
    print(f"[startup] knowledge base ready: {n} chunks | model={settings.chat_model}")


# ------------------------------------------------------------------- auth ----

class LoginIn(BaseModel):
    name: str


@app.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    name = body.name.strip()[:80] or "Guest"
    user = User(name=name)
    db.add(user)
    db.commit()
    return {"user_id": user.id, "token": user.token, "name": user.name}


@app.get("/api/me")
def me(user: User = Depends(get_user)):
    return {"user_id": user.id, "name": user.name}


# ------------------------------------------------------------ conversations --

class NewConv(BaseModel):
    title: str = "New chat"


@app.get("/api/conversations")
def list_conversations(db: Session = Depends(get_db),
                       user: User = Depends(get_user)):
    out = []
    for c in (db.query(Conversation)
                .filter(Conversation.user_id == user.id)
                .order_by(Conversation.updated_at.desc()).all()):
        last = (db.query(Message).filter(Message.conversation_id == c.id)
                  .order_by(Message.id.desc()).first())
        out.append({
            "id": c.id, "title": c.title, "updated_at": c.updated_at.isoformat(),
            "last_message": ({"role": last.role,
                              "content": last.content[:90]} if last else None),
        })
    return out


@app.post("/api/conversations")
def new_conversation(body: NewConv | None = None,
                     db: Session = Depends(get_db),
                     user: User = Depends(get_user)):
    c = Conversation(user_id=user.id, title=(body.title if body and body.title else "New chat"))
    db.add(c)
    db.commit()
    return {"id": c.id, "title": c.title}


@app.get("/api/conversations/{conv_id}/messages")
def get_messages(conv_id: str, db: Session = Depends(get_db),
                 user: User = Depends(get_user)):
    conv = db.query(Conversation).filter(Conversation.id == conv_id,
                                         Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(404, "Conversation not found")
    out = []
    for m in db.query(Message).filter(Message.conversation_id == conv_id)\
            .order_by(Message.id).all():
        fb = db.query(Feedback).filter(Feedback.message_id == m.id).first()
        row = db.query(func.sum(TokenUsage.input_tokens),
                       func.sum(TokenUsage.output_tokens),
                       func.sum(TokenUsage.est_cost_inr))\
                 .filter(TokenUsage.message_id == m.id).one()
        out.append({
            "id": m.id, "role": m.role, "content": m.content,
            "category": m.question_category, "meta": m.meta,
            "created_at": m.created_at.isoformat(),
            "feedback": ({"rating": fb.rating, "source": fb.source}
                         if fb else None),
            "usage": ({"input": row[0] or 0, "output": row[1] or 0,
                       "cost_inr": round(row[2] or 0, 4)} if (row[0] or row[1]) else None),
        })
    return out


# --------------------------------------------------------------------- chat --

class ChatIn(BaseModel):
    conversation_id: str
    text: str


@app.post("/api/chat")
async def chat(body: ChatIn, db: Session = Depends(get_db),
               user: User = Depends(get_user)):
    conv = db.query(Conversation).filter(
        Conversation.id == body.conversation_id,
        Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(404, "Conversation not found")
    question = body.text.strip()
    if not question:
        raise HTTPException(400, "Empty message")

    async def event_stream():
        try:
            async for ev in agent.answer(db, user, conv, question):
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"
        finally:
            db.close()

    return StreamingResponse(event_stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})


# ------------------------------------------------------------------ resume ---

@app.post("/api/upload/resume")
async def upload_resume(conversation_id: str = Form(...),
                        file: UploadFile = File(...),                        db: Session = Depends(get_db),
                        user: User = Depends(get_user)):
    conv = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(404, "Conversation not found")
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(400, "Only PDF or DOCX resumes are accepted")

    dest = Path(settings.uploads_path) / f"{user.id}_{uuid.uuid4().hex[:8]}{suffix}"
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(400, "File larger than 5 MB")
    dest.write_bytes(data)

    result = await jobs.handle_resume(db, user, conv, str(dest))
    db.close()
    return result


# ----------------------------------------------------------------- feedback --

class FeedbackIn(BaseModel):
    message_id: int
    rating: str          # happy | neutral | unhappy


@app.post("/api/feedback")
def feedback(body: FeedbackIn, db: Session = Depends(get_db),
             user: User = Depends(get_user)):
    msg = db.query(Message).join(Conversation).filter(
        Message.id == body.message_id,
        Conversation.user_id == user.id).first()
    if not msg:
        raise HTTPException(404, "Message not found")
    sentiment.set_human_feedback(db, body.message_id, body.rating)
    return {"ok": True, "message_id": body.message_id,
            "rating": body.rating, "source": "human"}


# ---------------------------------------------------------------- analytics --

@app.get("/api/analytics")
def analytics_route(db: Session = Depends(get_db),
                    user: User = Depends(get_user)):
    return analytics.build_dashboard(db)


@app.get("/api/budget")
async def budget_route(user: User = Depends(get_user)):
    return await analytics.fetch_budget()


@app.get("/api/health")
def health():
    return {"status": "ok", "model": settings.chat_model,
            "embed_model": settings.embed_model,
            "mcp_configured": bool(settings.alumnx_mcp_url)}


# Serve the built frontend (single-service deployment option).
_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _dist.exists():
    app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

    @app.get("/")
    def index():
        return FileResponse(_dist / "index.html")
