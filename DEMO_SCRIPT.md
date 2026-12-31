# 2–3 minute demo video script

Total: ~2:40. Record the deployed URL (not localhost). Have one chat ready
with a couple of past conversations in the sidebar (shows memory across
sessions).

---

**0:00 – 0:20 — The problem (screen: title / blank app)**
"I'm Amrutha. For the Alumnx AI FDE Talent Hunt I built the WhatsApp-style
assistant for Alumnx AI Labs: it answers questions from their Knowledge Base,
matches resumes to jobs on their portal, and tracks what it costs."

**0:20 – 0:50 — Knowledge chat (Scope 1)**
New chat → type: "What is the AI FDE Accelerator and what does it cost?"
Point out: the answer with exact fees comes only from the Knowledge Base.
Then type a trap: "Does Alumnx offer a refund policy?"
Point out: it says it's not in the Knowledge Base instead of guessing —
that's the honest-fallback rule.
Mention: the small chip under each reply shows tokens and estimated cost
for that answer.

**0:50 – 1:30 — Resume → jobs (Scope 2)**
Attach the made-up resume (data/uploads/fake_resume.pdf).
Point out, in order: the extracted profile card (skills, seniority), then
the job cards from the live Alumnx Jobs portal — fit score, matched skills,
and the portal link. Say: "I don't just show the MCP search results — my own
scoring code re-ranks them by skill overlap and seniority fit."

**1:30 – 2:00 — Memory across sessions**
Reload the page. The conversation list still shows the chats; open the old
one and ask a follow-up ("and when does the next cohort start?") — it answers
in context. "Everything is persisted, so users can come back any time."

**2:00 – 2:40 — Dashboard (Scope 3)**
Click the Dashboard tab. Point out, in order:
- question categories chart,
- sentiment split into "Human provided" and "AI-evaluated" — the two sources
  are always separate (rate one message 👍 first if the human side is empty),
- token consumption and cost per day, and per stage,
- the API budget KPI that reads the hunt proxy's usage endpoint live.

Close: "FastAPI + React, Gemini 3.1 Flash-Lite through the hunt key,
ChromaDB for retrieval, MCP to the jobs portal. Roughly ₹0.06 per query, so
the ₹50 credit covers about 900 queries. Thanks!"

---

Tips: keep the mouse moving to what you're talking about; one take is fine;
upload unlisted to YouTube/Drive and check the link works in an incognito
window before submitting.
