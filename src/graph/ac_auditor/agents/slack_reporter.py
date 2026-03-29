"""
Slack Reporter Agent — Posts the full AC audit report to #qa-reports
"""
from src.core import get_logger
from src.integrations import SlackClient

logger = get_logger("ac_auditor.slack_reporter")

client = SlackClient()


def _build_report(stories, ac_scores, suggested_acs) -> str:
    """Format the audit report for Slack."""
    story_lookup = {s["key"]: s for s in stories}
    total = len(stories)
    scored = [k for k, v in ac_scores.items() if not v.get("skipped")]
    skipped = [k for k, v in ac_scores.items() if v.get("skipped")]
    complete = [k for k in scored if (ac_scores[k].get("score") or 0) >= 8]
    needs_work = [k for k in scored if (ac_scores[k].get("score") or 0) < 8]

    lines = [
        "[AC Completeness Auditor] Sprint Story Audit",
        "",
        f"Stories analysed : {total}",
        f"Scored           : {len(scored)}",
        f"Skipped (no change): {len(skipped)}",
        f"Complete (≥8/10) : {len(complete)}",
        f"Need improvement : {len(needs_work)}",
        "",
        "─" * 50,
    ]

    for story in stories:
        key = story["key"]
        summary = story.get("summary", "")
        result = ac_scores.get(key, {})

        if result.get("skipped"):
            lines.append(f"\n{key}: {summary}")
            lines.append("  Status : No changes detected since last audit — skipped")
            continue

        score = result.get("score", 0)
        present = result.get("present", [])
        missing = result.get("missing", [])
        reasoning = result.get("reasoning", "")

        if score >= 9:
            status = "No action needed"
        elif score >= 8:
            status = "Minor improvements possible"
        else:
            status = "Improvement required"

        lines.append(f"\n{key}: {summary}")
        lines.append(f"  Score    : {score}/10 — {status}")
        lines.append(f"  Present  : {', '.join(present) if present else 'none'}")
        lines.append(f"  Missing  : {', '.join(missing) if missing else 'none'}")
        if reasoning:
            lines.append(f"  Summary  : {reasoning}")

        suggestions = suggested_acs.get(key, [])
        if suggestions:
            lines.append("  Suggested ACs:")
            for s in suggestions:
                category = s.get("category", "?")
                suggestion = s.get("suggestion", "")
                lines.append(f"    [{category}]")
                for sline in suggestion.splitlines():
                    lines.append(f"      {sline}")

    lines.append("\n" + "─" * 50)
    lines.append("Note: This agent is read-only — no changes made to Jira.")
    lines.append("Share suggested ACs with PMs to update stories before sprint begins.")

    return "\n".join(lines)


def slack_reporter_agent(state):
    """Format and post the AC audit report to Slack."""
    logger.info("Slack Reporter running...")

    stories = state.get("stories", [])
    ac_scores = state.get("ac_scores", {})
    suggested_acs = state.get("suggested_acs", {})

    try:
        message = _build_report(stories, ac_scores, suggested_acs)
        result = client.post_message(message)
        ts = result.get("ts", "sent")

        logger.info(f"✅ Slack report posted (ts: {ts})")

        return {
            "slack_message_ts": ts,
            "steps_completed": state["steps_completed"] + ["slack_reporter"],
        }

    except Exception as e:
        logger.error(f"❌ Slack Reporter failed: {e}")
        return {
            "slack_message_ts": "",
            "steps_completed": state["steps_completed"] + ["slack_reporter"],
            "errors": state["errors"] + [f"Slack Reporter: {e}"],
        }
