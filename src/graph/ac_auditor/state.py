"""
AC Completeness Auditor — Shared State
"""
from typing import TypedDict, List, Optional, Dict, Any


class ACAuditorState(TypedDict):

    # Routing
    next_agent: str

    # Agent results (one field per agent)
    stories: Optional[List[Dict]]                      # from jira_fetcher: [{key, summary, description}]
    parsed_acs: Optional[Dict[str, List[str]]]         # from ac_parser: story_key -> [ac_text, ...]
    ac_scores: Optional[Dict[str, Dict]]               # from completeness_scorer: story_key -> {score, present, missing, reasoning}
    stories_with_gaps: Optional[List[str]]             # from gap_identifier: story keys with score < 8
    suggested_acs: Optional[Dict[str, List[Dict]]]     # from improvement_suggester: story_key -> [{category, suggestion}]
    slack_message_ts: Optional[str]                    # from slack_reporter

    # RAG / Memory
    retrieved_context: Optional[str]
    past_audit_scores: Optional[Dict[str, Any]]        # story_key -> {score, description_hash}

    # Final output + tracking
    summary_report: str
    steps_completed: List[str]
    errors: List[str]
