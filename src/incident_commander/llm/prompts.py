"""Prompt construction for Incident Commander LLM calls.

Prompts now live in the versioned ``incident_commander.prompts`` library; this
module keeps the historical import path working.
"""

from incident_commander.models import Ticket
from incident_commander.prompts.ticket_summary import ticket_summary_prompt as _render


def ticket_summary_prompt(ticket: Ticket) -> str:
    """Build the prompt used to summarize a support ticket."""
    return _render(ticket)
