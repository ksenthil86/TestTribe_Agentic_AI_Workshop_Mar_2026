"""
Improvement Suggester Agent — Generates Given/When/Then ACs for each identified gap
"""
import json
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.core import get_logger, get_langchain_llm
from src.core import search_vector_store
from src.prompts.ac_auditor_prompts import AC_IMPROVEMENT_SUGGESTER_PROMPT

logger = get_logger("ac_auditor.improvement_suggester")

llm = get_langchain_llm()

prompt_template = ChatPromptTemplate.from_messages([
    ("system", AC_IMPROVEMENT_SUGGESTER_PROMPT),
    ("user", "{content}"),
])
parser = StrOutputParser()
chain = prompt_template | llm | parser


def improvement_suggester_agent(state):
    """Generate Given/When/Then AC suggestions for each story with gaps."""
    logger.info("Improvement Suggester running...")

    stories = state.get("stories", [])
    ac_scores = state.get("ac_scores", {})
    parsed_acs = state.get("parsed_acs", {})
    stories_with_gaps = state.get("stories_with_gaps", [])

    # Build a quick lookup for story details
    story_lookup = {s["key"]: s for s in stories}

    # Retrieve RAG context for AC writing standards
    results = search_vector_store(
        query="acceptance criteria writing standards Given When Then format",
        top_k=3
    )
    context_parts = []
    for doc, _ in results:
        source = doc.metadata.get("source", "Unknown").split("/")[-1]
        context_parts.append(f"[Source: {source}]\n{doc.page_content}")
    rag_context = "\n---\n".join(context_parts)
    logger.info(f"Retrieved {len(results)} RAG documents for AC writing standards")

    suggested_acs = {}

    for key in stories_with_gaps:
        story = story_lookup.get(key, {})
        score_data = ac_scores.get(key, {})
        missing_categories = score_data.get("missing", [])
        existing_acs = parsed_acs.get(key, [])

        if not missing_categories:
            suggested_acs[key] = []
            continue

        existing_text = "\n".join(f"- {ac}" for ac in existing_acs[:10])
        missing_text = "\n".join(f"- {cat}" for cat in missing_categories)

        user_content = f"""AC Writing Standards from Knowledge Base:
{rag_context}

---

Story: {key} — {story.get('summary', '')}

Existing Acceptance Criteria:
{existing_text if existing_text else '(none)'}

Missing scenario categories that need new ACs:
{missing_text}

Generate 1-2 Given/When/Then ACs for EACH missing category listed above."""

        try:
            response = chain.invoke({"content": user_content})
            suggestions = json.loads(response)
            suggested_acs[key] = suggestions
            logger.info(f"  {key}: generated {len(suggestions)} AC suggestion(s)")

        except json.JSONDecodeError as e:
            logger.error(f"  {key}: JSON parse error — {e}")
            suggested_acs[key] = []
        except Exception as e:
            logger.error(f"  {key}: LLM error — {e}")
            suggested_acs[key] = []

    # Stories not in gap list get an empty entry (no suggestions needed)
    for story in stories:
        key = story["key"]
        if key not in suggested_acs:
            suggested_acs[key] = []

    logger.info(f"✅ Improvement Suggester complete — suggestions for {len(stories_with_gaps)} stories")

    return {
        "suggested_acs": suggested_acs,
        "steps_completed": state["steps_completed"] + ["improvement_suggester"],
    }
