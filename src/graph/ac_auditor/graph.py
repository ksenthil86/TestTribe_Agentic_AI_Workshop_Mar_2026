"""
AC Completeness Auditor — LangGraph Multi-Agent Pipeline
"""
from langgraph.graph import StateGraph, END
from .state import ACAuditorState
from .supervisor import supervisor_router, supervisor_compile, route_next
from .agents import (
    jira_fetcher_agent,
    ac_parser_agent,
    completeness_scorer_agent,
    gap_identifier_agent,
    improvement_suggester_agent,
    slack_reporter_agent,
)
from src.core import get_logger

logger = get_logger("ac_auditor_graph")


def build_graph():
    """Build AC Auditor multi-agent graph with central supervisor router."""
    logger.info("Building AC Completeness Auditor graph...")

    workflow = StateGraph(ACAuditorState)

    # Routing node
    workflow.add_node("router", supervisor_router)

    # Specialist agent nodes
    workflow.add_node("jira_fetcher", jira_fetcher_agent)
    workflow.add_node("ac_parser", ac_parser_agent)
    workflow.add_node("completeness_scorer", completeness_scorer_agent)
    workflow.add_node("gap_identifier", gap_identifier_agent)
    workflow.add_node("improvement_suggester", improvement_suggester_agent)
    workflow.add_node("slack_reporter", slack_reporter_agent)

    # Compilation node
    workflow.add_node("compile_report", supervisor_compile)

    # Entry point
    workflow.set_entry_point("router")

    # Router decides which agent runs next
    workflow.add_conditional_edges(
        "router",
        route_next,
        {
            "jira_fetcher": "jira_fetcher",
            "ac_parser": "ac_parser",
            "completeness_scorer": "completeness_scorer",
            "gap_identifier": "gap_identifier",
            "improvement_suggester": "improvement_suggester",
            "slack_reporter": "slack_reporter",
            "FINISH": "compile_report",
        }
    )

    # All agents return to router
    workflow.add_edge("jira_fetcher", "router")
    workflow.add_edge("ac_parser", "router")
    workflow.add_edge("completeness_scorer", "router")
    workflow.add_edge("gap_identifier", "router")
    workflow.add_edge("improvement_suggester", "router")
    workflow.add_edge("slack_reporter", "router")

    # Compile then end
    workflow.add_edge("compile_report", END)

    logger.info("✅ AC Auditor graph built successfully")
    return workflow.compile()
