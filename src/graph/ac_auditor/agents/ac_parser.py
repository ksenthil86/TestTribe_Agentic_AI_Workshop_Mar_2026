"""
AC Parser Agent — Extracts and structures acceptance criteria from story descriptions
"""
import re
from src.core import get_logger

logger = get_logger("ac_auditor.ac_parser")


def _parse_acs(description: str) -> list:
    """
    Parse acceptance criteria from a story description.
    Handles numbered lists (1. / 1) ) and bulleted lists (- / * / •).
    Falls back to splitting by newlines if no list markers found.
    """
    if not description:
        return []

    lines = description.splitlines()
    acs = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Numbered item: "1. ..." or "1) ..."
        numbered = re.match(r"^\d+[.)]\s+(.+)", stripped)
        if numbered:
            acs.append(numbered.group(1).strip())
            continue

        # Bulleted item: "- ..." or "* ..." or "• ..."
        bulleted = re.match(r"^[-*•]\s+(.+)", stripped)
        if bulleted:
            acs.append(bulleted.group(1).strip())
            continue

        # Given/When/Then lines (common AC format)
        gwt = re.match(r"^(Given|When|Then|And)\s+.+", stripped, re.IGNORECASE)
        if gwt:
            acs.append(stripped)

    # If nothing was parsed, treat each non-empty line as an AC
    if not acs:
        acs = [line.strip() for line in lines if line.strip()]

    return acs


def ac_parser_agent(state):
    """Extract acceptance criteria from each story's description."""
    logger.info("AC Parser running...")

    stories = state.get("stories", [])
    parsed_acs = {}

    for story in stories:
        key = story["key"]
        description = story.get("description", "")
        acs = _parse_acs(description)
        parsed_acs[key] = acs
        logger.info(f"  {key}: parsed {len(acs)} AC items")

    logger.info(f"✅ AC Parser complete — {len(parsed_acs)} stories parsed")

    return {
        "parsed_acs": parsed_acs,
        "steps_completed": state["steps_completed"] + ["ac_parser"],
    }
