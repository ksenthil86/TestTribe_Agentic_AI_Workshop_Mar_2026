"""
Gap Identifier Agent — Identifies stories with meaningful AC gaps (score < 8)
"""
from src.core import get_logger

logger = get_logger("ac_auditor.gap_identifier")

GAP_THRESHOLD = 8


def gap_identifier_agent(state):
    """Filter stories with score below threshold and catalogue their gaps."""
    logger.info("Gap Identifier running...")

    ac_scores = state.get("ac_scores", {})
    stories_with_gaps = []

    for key, result in ac_scores.items():
        if result.get("skipped"):
            continue
        score = result.get("score", 0) or 0
        missing = result.get("missing", [])
        if score < GAP_THRESHOLD and missing:
            stories_with_gaps.append(key)
            logger.info(f"  {key}: score {score}/10 — gaps: {missing}")

    logger.info(f"✅ Gap Identifier complete — {len(stories_with_gaps)} stories need improvement")

    return {
        "stories_with_gaps": stories_with_gaps,
        "steps_completed": state["steps_completed"] + ["gap_identifier"],
    }
