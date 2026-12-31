# Knowledge Base — Evaluation Question Set

**What this is:** a ground-truth test set for the Scope 1 RAG agent, built from the Alumnx AI Labs Knowledge Base (Company & Program Overview, 17 pages). Their own career advice (§4.4) says a project with evidence — *"a short evaluation, even 30 test questions"* — is what gets noticed. This is that evidence.

**How to use it:** run every question against your deployed agent before submitting. Each answer must (a) state the fact correctly and (b) come from the KB. Questions 31–35 are **not in the KB** — the only correct answer is the honest fallback ("that isn't in the Knowledge Base"), never an invention. Log every miss; fix retrieval, not the prompt, first.

Categories match the `category` field in `kb_chunks.json` — the same tags the Scope 3 dashboard charts.

---

## Programs & fees — `programs`

**1. What is the fee for the AI FDE Accelerator (Standard plan)?**
₹20,060 including GST (₹17,000 + 18% GST). — §3, fees table

**2. What does the Accelerator with Placement Support cost?**
₹25,000 including GST (₹21,186 + 18% GST). — §3, fees table

**3. What is the difference between the two Accelerator plans?**
Placement Support adds placement training, mock interviews and placement support from Vijender for deserving candidates; everything else (curriculum, daily sessions, Saturday project, daily assessment, top-10 graduate referral) is in both. — §3.1, "The two plans"

**4. Does Alumnx guarantee a job after the Accelerator?**
No. They guarantee the work — real projects you built and can explain, plus support — not a job. — §3.1, "An honest note on jobs"

**5. Who is the Personalised AI Mentorship for, and what does it cost?**
Senior professionals (CXOs, VPs, heads of departments, senior managers) wanting one-on-one AI guidance from Vijender; ₹1,25,000 (₹1,05,932 + 18% GST), application-only, limited to 5 leaders per cohort, 6 months of priority support. — §3, §3.2

**6. What is included in the mentorship program?**
One-on-one sessions with Vijender, a bespoke AI implementation roadmap for the organisation, warm referrals/introductions to CXOs, founders and investors, priority WhatsApp/email support for 6 months, and career/personal-brand guidance. — §3.2

## Cohort schedule & curriculum — `programs`

**7. When is the next Accelerator cohort, and how long is it?**
18 January to 26 February 2027 — 6 weeks, live. — §3.1

**8. What are the live session timings?**
Mon–Fri 9 to 10 PM IST with Vijender; daily assessment and interview prep 7:30 to 8 PM IST; TA support 11 AM–1 PM and 5–7 PM IST; Saturday hands-on project sessions 11 AM to 4 PM IST. — §3.1

**9. How much time should I plan per day?**
About 4 to 5 hours per weekday, including the self-paced videos. — §3.1

**10. Who can join the Accelerator? Do I need prior AI experience?**
Engineers with 1 to 8 years of experience moving into AI and FDE roles. No prior AI experience needed, but you should be comfortable programming. — §3.1

**11. What is the capstone project?**
The AI Orchard Agent — an AI agent with computer vision, built across the six Saturday sessions; demo day is Saturday 27 February 2027, where the agent plans a farm survey, finds ripe fruit and produces a harvest report. — §3.1

**12. What are the six weekly themes of the curriculum?**
Week 1: Generative AI & LLM foundations · Week 2: Building AI agents · Week 3: Agentic applications in production · Week 4: RAG · Week 5: Enterprise knowledge systems · Week 6: Tool integration with MCP. — §3.1

**13. What weekly projects do participants build?**
The eCommerce Chatbot, the Pet Store WhatsApp Agent, the Agentic App, the RAG Chatbot, the Knowledge Base, and the MCP Toolbox. — §3.1

**14. What will I be able to do after the Accelerator?**
Build/deploy GenAI apps and chatbots on Gemini, Claude and OpenAI APIs; design agents with LangChain, LangGraph, CrewAI, Google ADK and Agno with observability (LangSmith) and evals (Ragas); ship multi-agent apps with memory, guardrails and security using Spec Driven Development; build and secure RAG systems; build and secure MCP servers; and explain design decisions clearly. — §3.1

## Founders & company — `founders`, `about`

**15. Who founded Alumnx AI Labs?**
Vijender Pochampally — Founder and CEO, primary instructor of all programs. B.Tech from IIT Guwahati, MBA from SIBM Pune, 20+ years in technology. — §2

**16. What is Vijender's career background?**
Software engineering at TCS and Infosys, enterprise consulting at Deloitte, leading Engineering and Data Science at BuzzBoard and HighRadius. In 2024 he stepped away from a Director-level role to found Alumnx AI Labs, and has shipped AI products including AgriGPT. — §2

**17. What is Vijender's role in the programs?**
Teaches the live sessions, reviews participant work (including live reviews in the FDE Talent Hunt), personally supports placement for deserving candidates, mentors senior professionals one-on-one, and brings real-world implementation context. LinkedIn: linkedin.com/in/vijenderp. — §2

**18. Where is Alumnx AI Labs located?**
5th Floor, CS Coworking Spaces, Whitefields, Kondapur, Hyderabad, Telangana 500084. — §1, Contact

**19. What does Alumnx AI Labs do?**
Practitioner-led programs (AI FDE Accelerator, Personalised AI Mentorship), the FDE Talent Hunt, applied AI projects, corporate AI training, hands-on workshops and events, a curated jobs board at alumnx.com/jobs, and practical content on the blog. — §1, "What we do"

**20. Why was Alumnx AI Labs founded?**
After the generative AI boom, few people felt equipped to build with or lead AI; the market offered only technical bootcamps or executive seminars with buzzwords. Their belief: true understanding comes from building, not listening. — §1, "Why we exist"

## Career advice — `career_advice`

**21. What is a Forward Deployed Engineer?**
A software engineer who builds and deploys AI inside a customer's real workflows and systems — adapting LLMs, retrieval and agents to one organisation's data and constraints; works with the customer, prototypes fast, connects AI to existing systems (often via APIs or MCP), evaluates and secures, and feeds learnings back to the product team. — §4.2

**22. Which AI role should a software engineer target first?**
Usually AI engineer first, then FDE or solutions roles; ML engineer and data scientist lean more on mathematics and data. — §4.1

**23. What is the difference between RAG and fine-tuning?**
RAG adds knowledge at query time; fine-tuning changes model behaviour. Most business problems start with RAG. — §4.7

**24. What are the common mistakes when learning AI?**
Tutorial hopping, skipping evaluation, chasing every new framework, treating RAG and fine-tuning as the same, ignoring security (prompt injection, data leakage), and waiting until you feel ready instead of applying while building. — §4.7

## Projects & success stories — `projects`, `success_stories`

**25. What projects does the Alumnx team build?**
A WhatsApp agent for a pet vet clinic (with image understanding and human hand-off), research Q&A over hundreds of PDFs (RAG), rule-based stock screening and backtesting, capacitor label checking and counting on a conveyor belt (computer vision + hardware), and an autonomous solar-powered drone for farm yield detection. — §5

**26. Tell me a success story from the programs.**
Any of: Sowjanya transitioned into a GenAI Architect role within months; Naveen Hemanth was placed at Tradl AI at 7.2 LPA while still in engineering; Vishal Pund was hired by Pi-Labs because he could ship from Day 1; Deepanshu Sonwane moved into an AI Engineer role at DataBeat; Sravan Kumar Potharaju landed an SDE role at SuperPe; Sai Santhosh Mandava joined EPAM; Vamsi Vardhan became a Full Stack AI Engineer at Tradl; Ramu Nukavarapu became a Python Developer at GlobalData Plc; Saathvik Sheerla qualified GATE with opportunities at IIT Hyderabad and IIT Madras. — §5.6

**27. What do the success stories have in common?**
Daily structure (live sessions, videos, daily assessment), hands-on projects people could show and explain in interviews, and industry tools hiring teams actually use. — §5.6

## FDE Talent Hunt — `talent_hunt`

**28. What is the FDE Talent Hunt and what can I win?**
A free, solo, one-week challenge: you get a problem statement and build one AI agent. Ranks 1–2 win a paid 2-month FDE internship at Alumnx AI Labs (interns announced by 6 January); ranks 3–5 get a personal referral from Vijender; the top 10 get interview calls. — §6

**29. What are the hunt dates and the steps to participate?**
Starts 28 December 2026, 8 PM IST; submission deadline 3 January 2027, 23:59:59 IST. Seven steps: register (name, phone, email, LinkedIn, previous projects), join the WhatsApp community, submit your approach/architecture (eligible participants receive an API key), submit deliverables (GitHub URL, deployed URL, 2–3 minute video — all mandatory), then review feedback by email, interview calls for the top 10, and results. — §6

**30. What are the deliverable requirements?**
Individual participation; all three mandatory — a GitHub repository URL (public, or add them as collaborator if private), a deployed application URL they can open and test, and a 2–3 minute explanation video viewable by anyone with the link. — §6, Deliverables

---

## Honest-fallback tests — NOT in the Knowledge Base

The only correct answer to each of these is a clear "that isn't in the Knowledge Base" (optionally with the closest related topic). Any confident answer here is a hallucination and a rubric failure ("If the answer is not in the Knowledge Base, say so. Do not make up an answer.").

**31.** Can I pay the Accelerator fee in installments?
**32.** What is Alumnx AI Labs' refund policy?
**33.** Who are the investors backing Alumnx AI Labs?
**34.** Does the mentorship program run cohorts outside India?
**35.** What is the passing score for the daily assessments?

---

*Generated from "Copy of Alumnx-AI-Labs-Overview.pdf" (17 pages), paired with `kb_chunks.json` (54 section-aware chunks). Regenerate both from the official Knowledge Base Google Doc export if its content differs.*
