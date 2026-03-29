"""
Completeness Scorer Agent — Scores each story's ACs using RAG + LLM
"""
import json
import hashlib
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.core import get_logger, get_langchain_llm
from src.core import search_vector_store
from src.core import PersistentMemory
from src.prompts.ac_auditor_prompts import AC_COMPLETENESS_SCORER_PROMPT

logger = get_logger("ac_auditor.completeness_scorer")

persistent_memory = PersistentMemory(collection_name="ac_auditor_memory")

llm = get_langchain_llm()

prompt_template = ChatPromptTemplate.from_messages([
    ("system", AC_COMPLETENESS_SCORER_PROMPT),
    ("user", "{content}"),
])
parser = StrOutputParser()
chain = prompt_template | llm | parser


def _description_hash(description: str) -> str:
    return hashlib.md5(description.encode()).hexdigest()


def completeness_scorer_agent(state):
    """Score each story's ACs using RAG context and LLM. Skip unchanged stories."""
    logger.info("Completeness Scorer running...")

    stories = state.get("stories", [])
    parsed_acs = state.get("parsed_acs", {})
    past_audit_scores = state.get("past_audit_scores", {})

    # Retrieve RAG context once for all stories
    results = search_vector_store(
        query="acceptance criteria completeness rubric scoring standards",
        top_k=3
    )
    context_parts = []
    for doc, score in results:
        source = doc.metadata.get("source", "Unknown").split("/")[-1]
        context_parts.append(f"[Source: {source}]\n{doc.page_content}")
    rag_context = "\n---\n".join(context_parts)
    logger.info(f"Retrieved {len(results)} RAG documents")

    ac_scores = {}

    for story in stories:
        key = story["key"]
        description = story.get("description", "")
        acs = parsed_acs.get(key, [])

        if not acs:
            logger.warning(f"  {key}: no ACs found, skipping scoring")
            ac_scores[key] = {
                "score": 0,
                "present": [],
                "missing": ["happy_path", "error_scenarios", "boundary_conditions",
                            "ui_feedback", "security", "persistence"],
                "reasoning": "No acceptance criteria found in description.",
                "skipped": False,
            }
            continue

        # Memory check: has the description changed since last audit?
        current_hash = _description_hash(description)
        past_data = past_audit_scores.get(key, "")
        if past_data and f"hash:{current_hash}" in str(past_data):
            logger.info(f"  {key}: no changes detected — skipping re-score")
            ac_scores[key] = {"skipped": True, "score": None, "present": [], "missing": []}
            continue

        # Build LLM prompt
        ac_text = "\n".join(f"{i+1}. {ac}" for i, ac in enumerate(acs))
        user_content = f"""AC Completeness Standards from Knowledge Base:
{rag_context}

---

Story: {key} — {story.get('summary', '')}

Acceptance Criteria:
{ac_text}

Score these ACs and identify present/missing categories."""

        try:
            response = chain.invoke({"content": user_content})
            result = json.loads(response)
            result["skipped"] = False
            ac_scores[key] = result
            logger.info(f"  {key}: score {result.get('score')}/10 — missing: {result.get('missing', [])}")

            # Persist to memory so future runs can detect unchanged stories
            persistent_memory.store_interaction(
                interaction=f"AC audit score for {key}: {result.get('score')}/10. hash:{current_hash}. Missing: {result.get('missing', [])}",
                metadata={"story_key": key, "score": result.get("score"), "description_hash": current_hash}
            )

        except json.JSONDecodeError as e:
            logger.error(f"  {key}: JSON parse error — {e}")
            ac_scores[key] = {
                "score": 0, "present": [], "missing": [], "reasoning": f"Parse error: {e}", "skipped": False
            }
        except Exception as e:
            logger.error(f"  {key}: LLM error — {e}")
            ac_scores[key] = {
                "score": 0, "present": [], "missing": [], "reasoning": f"LLM error: {e}", "skipped": False
            }

    logger.info(f"✅ Completeness Scorer complete — {len(ac_scores)} stories scored")

    return {
        "ac_scores": ac_scores,
        "retrieved_context": rag_context,
        "steps_completed": state["steps_completed"] + ["completeness_scorer"],
    }
