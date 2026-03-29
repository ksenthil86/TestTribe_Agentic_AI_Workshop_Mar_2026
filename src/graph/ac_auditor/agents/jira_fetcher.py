"""
Jira Fetcher Agent — Fetches all Story-type issues and loads past audit scores from memory
"""
import os
import httpx
from dotenv import load_dotenv

from src.core import get_logger
from src.core import PersistentMemory

load_dotenv()

logger = get_logger("ac_auditor.jira_fetcher")

persistent_memory = PersistentMemory(collection_name="ac_auditor_memory")

JIRA_BASE_URL = os.getenv("JIRA_BASE_URL", "http://localhost:4001")
JIRA_TOKEN = os.getenv("JIRA_TOKEN")


def _extract_text(node: dict) -> str:
    """Recursively extract plain text from ADF (Atlassian Document Format) node."""
    if not node or not isinstance(node, dict):
        return ""
    if node.get("type") == "text":
        return node.get("text", "")
    parts = []
    for child in node.get("content", []):
        parts.append(_extract_text(child))
    return "\n".join(part for part in parts if part)


def jira_fetcher_agent(state):
    """Fetch all Jira Story issues and load past audit memory."""
    logger.info("Jira Fetcher running...")

    headers = {
        "Authorization": f"Bearer {JIRA_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        url = f"{JIRA_BASE_URL}/rest/api/3/search"
        params = {"jql": "issuetype = Story", "maxResults": 50}
        response = httpx.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

        issues = data.get("issues", [])
        stories = []
        for issue in issues:
            fields = issue.get("fields", {})
            stories.append({
                "key": issue.get("key"),
                "summary": fields.get("summary", ""),
                "description": _extract_text(fields.get("description", {})),
            })

        logger.info(f"✅ Fetched {len(stories)} stories from Jira")

        # Load past audit scores from long-term memory
        past_audit_scores = {}
        for story in stories:
            past_data = persistent_memory.get_context(
                query=f"AC audit score for {story['key']}",
                top_k=1
            )
            if past_data:
                past_audit_scores[story["key"]] = past_data
                logger.info(f"Found past audit data for {story['key']}")

        return {
            "stories": stories,
            "past_audit_scores": past_audit_scores,
            "steps_completed": state["steps_completed"] + ["jira_fetcher"],
        }

    except Exception as e:
        logger.error(f"❌ Jira Fetcher failed: {e}")
        return {
            "stories": [],
            "past_audit_scores": {},
            "steps_completed": state["steps_completed"] + ["jira_fetcher"],
            "errors": state["errors"] + [f"Jira Fetcher: {e}"],
        }
