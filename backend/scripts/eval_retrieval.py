#!/usr/bin/env python3
"""Retrieval eval from the 35-question ground-truth set (kb_eval_questions.md).

Checks, without any LLM calls (embeddings only):
  - recall@5: does the expected KB section appear in the top-5 chunks?
  - trap rejection: do the 5 out-of-KB questions fall below the threshold?
  - prints the similarity distribution so SIM_THRESHOLD can be calibrated.

Run from backend/:  python -m scripts.eval_retrieval
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import llm, rag                                   # noqa: E402
from app.config import settings                            # noqa: E402

# (question, expected section_id) - the 30 KB questions from the eval set
KB_QUESTIONS = [
    ("What is the fee for the AI FDE Accelerator Standard plan?", "3"),
    ("What does the Accelerator with Placement Support cost?", "3"),
    ("What is the difference between the two Accelerator plans?", "3.1"),
    ("Does Alumnx guarantee a job after the Accelerator?", "3.1"),
    ("Who is the Personalised AI Mentorship for and what does it cost?", "3.2"),
    ("What is included in the mentorship program?", "3.2"),
    ("When is the next Accelerator cohort and how long is it?", "3.1"),
    ("What are the live session timings?", "3.1"),
    ("How much time should I plan per day?", "3.1"),
    ("Who can join the Accelerator? Do I need prior AI experience?", "3.1"),
    ("What is the capstone project?", "3.1"),
    ("What are the six weekly themes of the curriculum?", "3.1"),
    ("What weekly projects do participants build?", "3.1"),
    ("What will I be able to do after the Accelerator?", "3.1"),
    ("Who founded Alumnx AI Labs?", "2"),
    ("What is Vijender's career background?", "2"),
    ("What is Vijender's role in the programs?", "2"),
    ("Where is Alumnx AI Labs located?", "1"),
    ("What does Alumnx AI Labs do?", "1"),
    ("Why was Alumnx AI Labs founded?", "1"),
    ("What is a Forward Deployed Engineer?", "4.2"),
    ("Which AI role should a software engineer target first?", "4.1"),
    ("What is the difference between RAG and fine-tuning?", "4.7"),
    ("What are the common mistakes when learning AI?", "4.7"),
    ("What projects does the Alumnx team build?", "5"),
    ("Tell me a success story from the programs.", "5.6"),
    ("What do the success stories have in common?", "5.6"),
    ("What is the FDE Talent Hunt and what can I win?", "6"),
    ("What are the hunt dates and the steps to participate?", "6"),
    ("What are the deliverable requirements for the talent hunt?", "6"),
]

TRAPS = [
    "Can I pay the Accelerator fee in installments?",
    "What is Alumnx AI Labs' refund policy?",
    "Who are the investors backing Alumnx AI Labs?",
    "Does the mentorship program run cohorts outside India?",
    "What is the passing score for the daily assessments?",
]


async def main():
    if rag.count() == 0:
        print("KB index is empty - run: python -m app.ingest")
        return

    questions = [q for q, _ in KB_QUESTIONS] + TRAPS
    vectors = await llm.embed(questions)          # one batched call

    hits, misses = 0, []
    sims_ok, sims_trap = [], []
    for (q, expected), vec in zip(KB_QUESTIONS, vectors[:len(KB_QUESTIONS)]):
        chunks = rag.query(vec, k=8)
        top_sims = [c["sim"] for c in chunks]
        sims_ok.append(top_sims[0] if top_sims else 0.0)
        got_sections = {c["meta"].get("section_id") for c in chunks}
        if expected in got_sections:
            hits += 1
        else:
            misses.append((q, expected, sorted(got_sections)))

    for q, vec in zip(TRAPS, vectors[len(KB_QUESTIONS):]):
        chunks = rag.query(vec)
        sims_trap.append(chunks[0]["sim"] if chunks else 0.0)

    th = settings.similarity_threshold
    traps_rejected = sum(1 for s in sims_trap if s < th)
    kb_pass = sum(1 for s in sims_ok if s >= th)

    print(f"recall@{settings.top_k} (expected section in top-{settings.top_k}):  "
          f"{hits}/{len(KB_QUESTIONS)}")
    print(f"KB questions above threshold: {kb_pass}/{len(KB_QUESTIONS)}  (th={th})")
    print(f"traps rejected (below th):    {traps_rejected}/{len(TRAPS)}")
    print(f"KB best-sim: min={min(sims_ok):.3f} avg={sum(sims_ok)/len(sims_ok):.3f} "
          f"max={max(sims_ok):.3f}")
    print(f"trap best-sim: min={min(sims_trap):.3f} avg={sum(sims_trap)/len(sims_trap):.3f} "
          f"max={max(sims_trap):.3f}")
    if misses:
        print("\nmisses (question -> expected, got):")
        for q, e, g in misses:
            print(f"  - {q[:60]}  expected={e} got={g}")
    print("\nthreshold guidance: pick SIM_THRESHOLD between the highest trap sim "
          f"({max(sims_trap):.3f}) and the lowest KB sim ({min(sims_ok):.3f}) if that gap exists.")


if __name__ == "__main__":
    asyncio.run(main())
