"""Scope 2: resume analysis + Alumnx Jobs recommendations via MCP.

Pipeline: local parse -> Gemini JSON extraction -> MCP search (2 tools merged)
-> our own fit scoring -> top-5 job cards. The re-ranker is deliberately plain
code, not an LLM call - that is the value-add layer on top of the raw MCP
results (and it costs zero tokens)."""
import json
import re
from pathlib import Path
from statistics import mean

from sqlalchemy.orm import Session

from . import llm
from .config import settings
from .cost import cost_inr, est_tokens
from .models import Conversation, Message, Resume, TokenUsage, User
from .prompts import EXTRACTION_PROMPT
from . import sentiment as sentiment_mod
from .resume_parser import ParseError, extract_text

SENIORITY_LEVELS = ["fresher", "junior", "mid", "senior", "lead"]
SENIORITY_HINTS = {
    0: ["intern", "fresher", "trainee", "entry level", "0-1 year", "graduate"],
    1: ["junior", "associate", "1-2 year", "1+ year", "2 years"],
    2: ["mid", "3 year", "4 year", "engineer ii", "engineer 2"],
    3: ["senior", "sr.", "5 year", "6 year", "7 year", "lead engineer"],
    4: ["lead", "principal", "staff", "architect", "manager", "head of"],
}


class McpNotConfigured(Exception):
    pass


async def _mcp_call(tool: str, arg_candidates: list[dict]):
    """Call one tool on the Alumnx Jobs MCP server over streamable HTTP.
    Raw JSON-RPC via app/mcp_client.py. Tries the plausible argument names
    until one is accepted; returns parsed jobs or raises."""
    if not settings.alumnx_mcp_url:
        raise McpNotConfigured(
            "ALUMNX_MCP_URL is not set - get your personal link at "
            "https://alumnx.com/jobs (Connect through MCP).")

    from . import mcp_client
    last_err = "no argument shape accepted"
    for args in arg_candidates:
        try:
            result = await mcp_client.call_tool(tool, args)
            return _result_jobs(result)
        except RuntimeError as e:
            last_err = str(e)[:200]
            continue
    raise RuntimeError(f"{tool} failed: {last_err}")


def _parse_markdown_jobs(raw: str) -> list[dict]:
    """Parse Alumnx MCP markdown responses such as:
    1. **AI Engineer** at Orison InfoSystem
       Experience: 2-5 yrs | Location: India | Skills: Python, Machine Learning
       Apply: https://alumnx.com/jobs/57937cd2
    and:
    1. **AI Engineer Intern (Content Engine)**
       Mode: hybrid | Location: Bengaluru, India | Experience: Fresher
       Apply: https://alumnx.com/jobs/c1763546
    """
    header_re = re.compile(r"^\s*\d+\.\s+\*\*(.+?)\*\*(?:\s+at\s+(.+?))?\s*$")
    field_re = re.compile(
        r"^(experience|location|skills|mode|company|type|work mode|role)\s*:\s*(.*)$",
        re.I,
    )
    url_re = re.compile(r"https?://\S+")

    jobs: list[dict] = []
    blocks: list[tuple[str, str, list[str]]] = []
    current: tuple[str, str, list[str]] | None = None

    for line in raw.splitlines():
        m = header_re.match(line)
        if m:
            if current:
                blocks.append(current)
            current = (m.group(1).strip(), (m.group(2) or "").strip(), [])
        elif current is not None:
            current[2].append(line)
    if current:
        blocks.append(current)

    for idx, (title, company, body_lines) in enumerate(blocks):
        job: dict = {
            "title": title,
            "company": company,
            "location": "",
            "skills": [],
            "link": "",
        }
        experience = ""
        mode = ""
        locations: list[str] = []

        for line in body_lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.lower().startswith("apply:"):
                u = url_re.search(stripped)
                if u:
                    job["link"] = u.group(0).rstrip(").,;")
                continue
            # Split pipe-separated metadata segments; unlabelled segments after
            # Location: are extra locations (e.g. "Location: Hyderabad, India | India").
            active_key = ""
            for seg in (s.strip() for s in stripped.split("|")):
                if not seg:
                    continue
                fm = field_re.match(seg)
                if fm:
                    active_key = fm.group(1).lower()
                    val = fm.group(2).strip()
                    if active_key == "location" and val:
                        locations.append(val)
                    elif active_key == "experience" and val:
                        experience = val
                    elif active_key == "skills" and val:
                        job["skills"].extend(
                            s.strip() for s in re.split(r"[,;]", val) if s.strip()
                        )
                    elif active_key in ("mode", "work mode") and val:
                        mode = val
                    elif active_key == "company" and val and not job["company"]:
                        job["company"] = val
                elif active_key == "location":
                    locations.append(seg)
                elif active_key == "skills":
                    job["skills"].extend(
                        s.strip() for s in re.split(r"[,;]", seg) if s.strip()
                    )
                else:
                    u = url_re.search(seg)
                    if u and not job["link"]:
                        job["link"] = u.group(0).rstrip(").,;")

        if locations:
            # Preserve order while dropping redundant country-only duplicates.
            deduped: list[str] = []
            for loc in locations:
                if loc not in deduped and not any(
                    loc.lower() != d.lower() and loc.lower() in d.lower()
                    for d in locations
                ):
                    deduped.append(loc)
            job["location"] = " · ".join(deduped or locations[:1])

        desc_parts = []
        if experience:
            desc_parts.append(f"Experience: {experience}")
        if mode:
            desc_parts.append(f"Mode: {mode}")
        job["description"] = " | ".join(desc_parts)

        if job["link"]:
            slug = job["link"].rstrip("/").rsplit("/", 1)[-1]
            if slug:
                job["id"] = slug
        else:
            job["id"] = f"job_{idx}"

        if job["title"] and (job["link"] or job["description"] or job["skills"]):
            jobs.append(job)

    return jobs


def _result_jobs(result: dict) -> list[dict]:
    """Parse MCP text content (JSON or Alumnx markdown) as a list of job dicts."""
    parts = []
    for block in (result.get("content") or []):
        if isinstance(block, dict) and block.get("text"):
            parts.append(block["text"])
    raw = "\n".join(parts)
    if not raw.strip():
        return []

    data = None
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        match = re.search(r"[\[{].*[\]}]", raw, re.S)
        if match:
            try:
                data = json.loads(match.group(0))
            except json.JSONDecodeError:
                data = None

    if isinstance(data, dict):
        data = (data.get("jobs") or data.get("results") or data.get("data")
                or data.get("opportunities") or [])
    if isinstance(data, dict):
        data = [data]
    if isinstance(data, list):
        parsed = [job for job in data if isinstance(job, dict)]
        if parsed:
            return parsed

    return _parse_markdown_jobs(raw)


def _norm_job(job: dict, index: int) -> dict:
    link = (job.get("link") or job.get("url") or job.get("job_url")
            or job.get("apply_url") or job.get("applyUrl") or "")
    skills = (job.get("skills") or job.get("required_skills")
              or job.get("requiredSkills") or [])
    if isinstance(skills, str):
        skills = [skill.strip() for skill in re.split(r"[,;|]", skills) if skill.strip()]
    return {
        "id": str(job.get("id") or job.get("job_id") or job.get("_id") or f"job_{index}"),
        "title": job.get("title") or job.get("job_title") or job.get("role") or "Untitled role",
        "company": job.get("company") or job.get("company_name") or job.get("organization") or "",
        "location": job.get("location") or job.get("city") or "",
        "description": (job.get("description") or job.get("summary") or "")[:600],
        "skills": skills,
        "link": link,
    }


def _job_level(job: dict) -> int:
    text = f"{job['title']} {job['description']}".lower()
    exp_match = re.search(r"experience:\s*(\d+)\s*(?:-\s*(\d+)|\+)?\s*y(?:ea)?rs?", text)
    if exp_match:
        low = int(exp_match.group(1))
        if low <= 0:
            return 0
        if low <= 1:
            return 1
        if low <= 4:
            return 2
        if low <= 7:
            return 3
        return 4
    for level, hints in SENIORITY_HINTS.items():
        if any(hint in text for hint in hints):
            return level
    return 2


def score_jobs(profile: dict, jobs: list[dict]) -> list[dict]:
    """Rank jobs by skill overlap, seniority proximity, and role-title match."""
    skills = [skill.lower().strip() for skill in profile.get("skills", []) if skill.strip()]
    roles = [role.lower().strip() for role in profile.get("target_roles", []) if role.strip()]
    profile_level = (SENIORITY_LEVELS.index(profile.get("seniority", "mid"))
                     if profile.get("seniority") in SENIORITY_LEVELS else 2)

    seen, cards = set(), []
    for index, job in enumerate(jobs):
        normalized = _norm_job(job, index)
        key = normalized["link"] or normalized["id"]
        if key in seen:
            continue
        seen.add(key)

        text = (f"{normalized['title']} {normalized['company']} "
                f"{normalized['description']} {' '.join(normalized['skills'])}").lower()
        matched = [skill for skill in skills if skill in text]
        overlap = len(matched) / len(skills) if skills else 0.0
        proximity = 1.0 - (abs(_job_level(normalized) - profile_level) / 4.0)
        role_bonus = 1.0 if roles and any(role in normalized["title"].lower()
                                         for role in roles) else 0.0
        fit = round(100 * (0.65 * overlap + 0.25 * max(proximity, 0) + 0.10 * role_bonus))
        cards.append({**normalized, "fit_score": fit, "matched_skills": matched})

    cards.sort(key=lambda card: (-card["fit_score"], -len(card["matched_skills"])))
    return cards


def _log(db: Session, conv_id, message_id, stage, model, input_tokens, output_tokens) -> float:
    row = TokenUsage(conversation_id=conv_id, message_id=message_id, stage=stage,
                     model=model, input_tokens=input_tokens, output_tokens=output_tokens)
    input_price, output_price = settings.price_table.get(model, (0.25, 1.50))
    row.est_cost_usd = (input_tokens * input_price + output_tokens * output_price) / 1_000_000
    row.est_cost_inr = row.est_cost_usd * settings.usd_to_inr
    db.add(row)
    db.commit()
    return row.est_cost_inr


async def handle_resume(db: Session, user: User, conv: Conversation,
                        file_path: str) -> dict:
    """Analyze the uploaded resume and return matching jobs for the UI."""
    await sentiment_mod.maybe_infer(db, conv)

    fname = Path(file_path).name
    user_message = Message(conversation_id=conv.id, role="user",
                           content=f"📎 {fname}", question_category="jobs",
                           meta={"attachment": fname})
    db.add(user_message)
    db.commit()
    from datetime import datetime, timezone
    conv.updated_at = datetime.now(timezone.utc)
    if conv.title == "New chat":
        conv.title = "Resume & job recommendations"
    db.commit()

    try:
        text = extract_text(file_path)
    except ParseError as error:
        assistant_message = Message(conversation_id=conv.id, role="assistant",
                                    content=f"I couldn't read that resume: {error}")
        db.add(assistant_message)
        db.commit()
        return {"error": str(error), "assistant_message_id": assistant_message.id, "jobs": []}

    output, (input_tokens, output_tokens) = await llm.generate(
        EXTRACTION_PROMPT,
        [{"role": "user", "parts": [{"text": text[:8_000]}]}],
        json_mode=True, temperature=0.0)
    try:
        profile = json.loads(re.sub(r"^```(json)?|```$", "", output.strip(), flags=re.M))
    except json.JSONDecodeError:
        profile = {"skills": [], "target_roles": [], "seniority": "mid",
                   "years_of_experience": 0, "education": ""}

    resume = Resume(user_id=user.id, file_path=file_path, parsed_profile=profile)
    db.add(resume)
    db.commit()
    _log(db, conv.id, user_message.id, "extraction", settings.chat_model,
         input_tokens, output_tokens)

    raw_jobs: list[dict] = []
    keyword_search_errors: list[str] = []
    mcp_status = "ok"
    try:
        result = await _mcp_call("search_jobs_by_resume",
                                 [{"resumeText": text[:6_000], "topN": 10},
                                  {"resumeText": text[:6_000]}])
        raw_jobs.extend(result)
        for role in profile.get("target_roles", [])[:2]:
            try:
                keyword_jobs = await _mcp_call(
                    "search_jobs_by_keyword",
                    [{"keyword": role, "topN": 10},
                     {"keyword": role}])
                raw_jobs.extend(keyword_jobs)
            except RuntimeError as error:
                message = str(error).replace(settings.alumnx_mcp_url, "[redacted]")
                keyword_search_errors.append(message[:150] or "tool call failed")
    except McpNotConfigured:
        mcp_status = "not_configured"
    except Exception as error:
        message = str(error).replace(settings.alumnx_mcp_url, "[redacted]")
        mcp_status = f"error: {message[:150]}"

    cards = score_jobs(profile, raw_jobs)[:5]
    if not cards and keyword_search_errors:
        mcp_status = f"keyword search failed: {keyword_search_errors[0]}"

    if mcp_status == "ok":
        if cards:
            summary = (f"I analyzed your resume - {profile.get('seniority', 'mid')} level, "
                       f"{len(profile.get('skills', []))} skills found. "
                       f"Here are the {len(cards)} best-matching jobs on Alumnx Jobs:")
        else:
            summary = ("I analyzed your resume, but the jobs portal returned no matches. "
                       "Try a resume with more explicit skills, or ask me about the "
                       "Alumnx jobs board.")
    elif mcp_status == "not_configured":
        summary = ("I analyzed your resume (see the profile below). The Alumnx Jobs "
                   "MCP link isn't connected in this environment yet - once it is, "
                   "I'll search live jobs for you.")
    else:
        summary = ("I analyzed your resume (profile below), but the jobs portal "
                   f"search failed: {mcp_status}")

    assistant_message = Message(
        conversation_id=conv.id, role="assistant", content=summary,
        question_category="jobs", resume_id=resume.id,
        meta={"profile": profile, "jobs": cards, "mcp_status": mcp_status})
    db.add(assistant_message)
    db.commit()
    _log(db, conv.id, assistant_message.id, "generation", settings.chat_model,
         est_tokens(summary), est_tokens(summary))

    return {"user_message_id": user_message.id,
            "assistant_message_id": assistant_message.id,
            "profile": profile, "jobs": cards, "summary": summary,
            "mcp_status": mcp_status, "resume_id": resume.id}