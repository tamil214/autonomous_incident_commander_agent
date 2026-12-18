"""Incident triage, runbook correlation, and remediation proposals (CB-01)."""

import re
from typing import Any

from incident_commander.errors import LLMError
from incident_commander.llm.client import LLMClient
from incident_commander.llm.schemas import IncidentTriage
from incident_commander.models import Corpus, Document, Ticket

_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "from",
    "are",
    "was",
    "were",
    "has",
    "have",
    "had",
    "not",
    "but",
    "all",
    "can",
    "will",
    "would",
    "should",
}

_SEVERITY_BY_PRIORITY = {
    "low": "low",
    "medium": "medium",
    "high": "high",
    "urgent": "critical",
}

_CATEGORY_RULES = [
    ("outage", ("outage", "down", "503", "failover", "unreachable")),
    ("authentication", ("vpn", "certificate", "password", "login", "sso")),
    ("deployment", ("deploy", "release", "rollback", "build")),
    ("performance", ("latency", "slow", "timeout", "degradation", "cpu", "memory")),
    ("security", ("security", "breach", "exposure", "vulnerability", "secret")),
    ("billing", ("billing", "invoice", "payment", "charge")),
    ("monitoring", ("alert", "pager", "synthetic", "probe", "metric")),
]

_REMEDIATION_RULES = [
    (
        "vpn",
        ["Renew the VPN gateway certificate", "Restart the VPN service", "Verify remote access"],
    ),
    ("certificate", ["Renew the expired certificate", "Restart dependent services"]),
    ("api", ["Check database connectivity", "Restart the API service", "Verify upstream health"]),
    ("database", ["Check failover status", "Restart API after recovery", "Verify replication lag"]),
    ("deploy", ["Roll back the latest release", "Verify health checks", "Notify release owner"]),
    ("rollback", ["Execute rollback", "Verify service recovery", "Open postmortem"]),
    ("alert", ["Tune or silence the noisy check", "Verify real user impact", "Update runbook"]),
    (
        "latency",
        ["Check p95/p99 latency", "Inspect recent deploys", "Scale or roll back if needed"],
    ),
    ("security", ["Rotate exposed credentials", "Restrict access", "Open security incident"]),
]


def _tokens(text: str) -> set[str]:
    return {
        word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if len(word) > 2 and word not in _STOPWORDS
    }


def _category(text: str) -> str:
    lowered = text.lower()
    for category, hints in _CATEGORY_RULES:
        if any(hint in lowered for hint in hints):
            return category
    return "general"


def _entities(text: str, limit: int = 8) -> list[str]:
    counts: dict[str, int] = {}
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if len(word) > 2 and word not in _STOPWORDS:
            counts[word] = counts.get(word, 0) + 1
    return [word for word, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]


def _remediation(text: str) -> list[str]:
    lowered = text.lower()
    actions: list[str] = []
    for hint, steps in _REMEDIATION_RULES:
        if hint in lowered:
            actions.extend(steps)
    if not actions:
        actions = ["Reproduce the issue", "Check relevant runbooks", "Escalate if unresolved"]
    return actions[:5]


def runbook_matches(
    ticket: Ticket, documents: list[Document], limit: int = 3
) -> list[dict[str, Any]]:
    """Rank runbook/reference documents by token overlap with the incident."""
    incident_tokens = _tokens(f"{ticket.title} {ticket.description}")
    scored: list[tuple[int, Document]] = []
    for doc in documents:
        doc_tokens = _tokens(f"{doc.title} {doc.content[:1000]}")
        score = len(incident_tokens & doc_tokens)
        if score > 0:
            scored.append((score, doc))
    scored.sort(key=lambda item: (-item[0], item[1].id))
    return [{"id": doc.id, "title": doc.title, "score": score} for score, doc in scored[:limit]]


def fallback_triage(ticket: Ticket, documents: list[Document]) -> IncidentTriage:
    """Deterministic triage used when no LLM provider is configured."""
    text = f"{ticket.title} {ticket.description}"
    matches = runbook_matches(ticket, documents)
    severity = _SEVERITY_BY_PRIORITY.get(ticket.priority.value, "medium")
    category = _category(text)
    approval_required = ticket.priority.value in {"high", "urgent"} or category in {
        "outage",
        "security",
    }
    return IncidentTriage(
        severity=severity,  # type: ignore[arg-type]
        category=category,
        entities=_entities(text),
        runbook_ids=[match["id"] for match in matches],
        remediation=_remediation(text),
        approval_required=approval_required,
        summary=f"{ticket.title}: {category} incident requiring {severity} response.",
    )


def _prompt(ticket: Ticket, documents: list[Document], matches: list[dict[str, Any]]) -> str:
    runbooks = "\n".join(f"- {match['id']}: {match['title']}" for match in matches) or "- none"
    return (
        "Triage this incident and return JSON with keys: severity, category, entities, "
        "runbook_ids, remediation, approval_required, summary.\n\n"
        f"Ticket id: {ticket.id}\n"
        f"Title: {ticket.title}\n"
        f"Priority: {ticket.priority.value}\n"
        f"Status: {ticket.status.value}\n"
        f"Description: {ticket.description}\n\n"
        "Candidate runbooks:\n"
        f"{runbooks}\n\n"
        "Rules: severity is low|medium|high|critical; approval_required is true for "
        "high/urgent priority or outage/security categories; remediation is a list of "
        "concrete next steps; runbook_ids must come from the candidate list."
    )


async def triage_incident(
    ticket: Ticket,
    corpus: Corpus,
    llm_client: LLMClient | None,
) -> dict[str, Any]:
    """Triage one incident with the LLM when available, else deterministic rules."""
    matches = runbook_matches(ticket, corpus.documents)
    if llm_client is None:
        triage = fallback_triage(ticket, corpus.documents)
        return {
            "ticket_id": ticket.id,
            "source": "fallback",
            **triage.model_dump(),
            "runbook_matches": matches,
        }

    try:
        triage = await llm_client.complete_structured(
            _prompt(ticket, corpus.documents, matches),
            IncidentTriage,
            ticket_id=ticket.id,
        )
    except LLMError as exc:
        fallback = fallback_triage(ticket, corpus.documents)
        return {
            "ticket_id": ticket.id,
            "source": "fallback",
            "llm_error": str(exc),
            **fallback.model_dump(),
            "runbook_matches": matches,
        }

    if not triage.runbook_ids:
        triage.runbook_ids = [match["id"] for match in matches]
    if ticket.priority.value in {"high", "urgent"}:
        triage.approval_required = True
    return {
        "ticket_id": ticket.id,
        "source": "llm",
        **triage.model_dump(),
        "runbook_matches": matches,
    }
