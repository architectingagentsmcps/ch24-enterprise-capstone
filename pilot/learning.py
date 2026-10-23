from .chapter import SPEC


QUESTIONS = [question.model_dump() for question in SPEC.questions]

SECTIONS = [
    {"id": "about", "title": "About this Project", "text":
     "Build a CCNA study coach while learning agent architecture. Chapter 1 supports one "
     "narrow VLAN-definition task. Six domains have original starter lessons, not full coverage. "
     "Single-user local lab; no authentication, real-device writes, or production qualification."},
    {"id": "concept", "title": "Concept Preview", "text":
     "Known address: lookup. Known sequence: fixed workflow. Changing references: follow "
     "observations. Try the renamed lesson, then reduce reads to one. More agents is not the goal."},
    {"id": "architecture", "title": "Architecture", "text":
     "React -> API -> study-agent container -> read-only course-MCP container -> PostgreSQL. "
     "The seed job validates and ingests a pinned original corpus. The API stores comparison "
     "results. In the offline CLI, local tools replace network/database adapters."},
    {"id": "patterns", "title": "Patterns", "text":
     "Compare three policies over identical tools and allowances. The controller separates "
     "propose, admit, execute, observe, and validate. A reference-following deterministic "
     "workflow is a simpler alternative when dynamic model proposals add no value."},
    {"id": "formulas", "title": "Formulas & Algorithms", "text":
     "Read attempts <= max_reads; proposals <= max_steps. A citation is valid only when its "
     "quote is an exact span in a source read during this run and equals the supported fact. "
     "Ordinary /26 subnet: 2^(32-26)=64 addresses, 62 host addresses; /31 and /32 need separate "
     "rules. No subnet tool is implemented until Chapter 3."},
    {"id": "models", "title": "Models", "text":
     "Default: deterministic proposals, no model or embedding calls. Optional Azure OpenAI "
     "changes only the observation-driven proposer; admission and answer checks remain. "
     "Provider failures are explicit, never converted into deterministic success. "
     "Live Azure is not qualified by offline tests."},
    {"id": "code", "title": "Code Explained", "text":
     "corpus.py validates hashed source text; core.py contains the bounded loop; course_mcp.py "
     "exposes read-only tools; study_agent.py hosts one agent; store.py ingests and persists; "
     "api.py exposes typed contracts. CLI uses the same core as the container service."},
    {"id": "tools", "title": "Tools & Frameworks", "text":
     "Python, FastAPI, Pydantic, SQLAlchemy, psycopg, MCP SDK, HTTPX, PostgreSQL, React, "
     "TypeScript, Vite, nginx and Docker Compose. LangChain, LangGraph, pgvector and Temporal "
     "are deliberately deferred to the chapters that need them, not represented as deployed."},
    {"id": "glossary", "title": "Term Glossary", "text":
     "Agent: controller selecting actions from observations. Workflow: predetermined control "
     "structure, which may itself follow references. MCP: Model Context Protocol. VLAN: "
     "Virtual Local Area Network. ADR: Architecture Decision Record. RAG: Retrieval-Augmented "
     "Generation (not implemented here)."},
    {"id": "understanding", "title": "Check My Understanding", "text":
     "Seven original questions about the concept, project, safety boundaries, and VLAN example. "
     "This is a formative self-check, not a CCNA exam or independent learning assessment."},
]

for section in SECTIONS:
    if section["id"] in SPEC.knowledge:
        section["text"] = SPEC.knowledge[section["id"]]


def public_learning():
    return {"sections": SECTIONS,
            "questions": [{k: v for k, v in q.items() if k not in ("correct", "explanation")}
                          for q in QUESTIONS]}


def grade(answers):
    feedback = [{"id": q["id"], "correct": answer == q["correct"],
                 "correct_option": q["correct"], "explanation": q["explanation"]}
                for q, answer in zip(QUESTIONS, answers, strict=True)]
    return {"score": sum(row["correct"] for row in feedback), "total": len(QUESTIONS),
            "feedback": feedback}
