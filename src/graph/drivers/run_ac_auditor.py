"""
Driver — AC Completeness Auditor
Run: python -m src.graph.drivers.run_ac_auditor
"""
from src.graph.ac_auditor.graph import build_graph
from src.core import get_logger

logger = get_logger("run_ac_auditor")


def main():
    logger.info("=" * 60)
    logger.info("  AC Completeness Auditor — Starting")
    logger.info("=" * 60)

    graph = build_graph()

    initial_state = {
        "next_agent": "",
        "stories": None,
        "parsed_acs": None,
        "ac_scores": None,
        "stories_with_gaps": None,
        "suggested_acs": None,
        "slack_message_ts": None,
        "retrieved_context": None,
        "past_audit_scores": None,
        "summary_report": "",
        "steps_completed": [],
        "errors": [],
    }

    result = graph.invoke(initial_state)

    print(result["summary_report"])

    if result.get("errors"):
        print("\nErrors encountered:")
        for err in result["errors"]:
            print(f"  - {err}")


if __name__ == "__main__":
    main()
