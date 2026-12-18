"""Domain report for the Autonomous Incident Commander brief (CB-01)."""

from typing import Any

from incident_commander.models import Corpus

_RUNBOOK_HINTS = ("runbook", "incident", "outage", "vpn", "api", "database", "deploy")
_ACTION_HINTS = ("rollback", "restart", "renew", "failover", "escalate", "postmortem")


def _doc_kind(title: str) -> str:
    lowered = title.lower()
    if any(h in lowered for h in _RUNBOOK_HINTS):
        return "runbook"
    if any(h in lowered for h in _ACTION_HINTS):
        return "action"
    return "reference"


def build_report(corpus: Corpus) -> dict[str, Any]:
    """Build a triage/remediation report from the current corpus."""
    by_priority: dict[str, int] = {}
    by_status: dict[str, int] = {}
    entities: set[str] = set()
    for ticket in corpus.tickets:
        by_priority[ticket.priority.value] = by_priority.get(ticket.priority.value, 0) + 1
        by_status[ticket.status.value] = by_status.get(ticket.status.value, 0) + 1
        for word in f"{ticket.title} {ticket.description}".lower().split():
            if len(word) > 3 and word.isalpha():
                entities.add(word)

    docs = [{"id": d.id, "title": d.title, "kind": _doc_kind(d.title)} for d in corpus.documents]
    runbooks = [d["id"] for d in docs if d["kind"] == "runbook"]
    approval_required = sum(1 for t in corpus.tickets if t.priority.value in {"high", "urgent"})
    return {
        "product": "Autonomous Incident Commander",
        "ticket_count": len(corpus.tickets),
        "document_count": len(corpus.documents),
        "by_priority": by_priority,
        "by_status": by_status,
        "top_entities": sorted(entities)[:20],
        "runbook_documents": runbooks,
        "approval_required_count": approval_required,
        "recommended_actions": [
            "Correlate open incidents with runbook documents before proposing remediation.",
            "Require human approval before update_ticket_status or add_ticket_note.",
            "Escalate high/urgent incidents to the on-call owner.",
        ],
        "documents": docs,
    }
