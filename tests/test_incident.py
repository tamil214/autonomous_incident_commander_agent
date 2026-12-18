"""Tests for CB-01 incident triage, runbook matching, and endpoints."""

import asyncio

from fastapi.testclient import TestClient

from incident_commander.api import app
from incident_commander.incident import fallback_triage, runbook_matches, triage_incident
from incident_commander.models import Corpus, Document, Ticket, TicketPriority


def _corpus() -> Corpus:
    return Corpus(
        documents=[
            Document(
                id="RB-VPN",
                title="VPN Runbook",
                source_uri="file:///vpn.md",
                content="Renew the VPN certificate and restart the VPN service.",
            ),
            Document(
                id="RB-API",
                title="API Outage Runbook",
                source_uri="file:///api.md",
                content="Check database connectivity and restart the API service.",
            ),
        ],
        tickets=[
            Ticket(
                id="INC-1",
                title="VPN certificate expired",
                requester="netops@example.com",
                priority=TicketPriority.HIGH,
                description="Remote users cannot connect; certificate expired.",
            ),
            Ticket(
                id="INC-2",
                title="Billing question",
                requester="finance@example.com",
                priority=TicketPriority.LOW,
                description="Invoice question.",
            ),
        ],
    )


def test_runbook_matches_ranks_vpn_runbook() -> None:
    corpus = _corpus()
    matches = runbook_matches(corpus.tickets[0], corpus.documents)
    assert matches[0]["id"] == "RB-VPN"


def test_fallback_triage_flags_approval_for_high_priority() -> None:
    corpus = _corpus()
    triage = fallback_triage(corpus.tickets[0], corpus.documents)
    assert triage.severity == "high"
    assert triage.category == "authentication"
    assert triage.approval_required is True
    assert "RB-VPN" in triage.runbook_ids
    assert triage.remediation


def test_triage_incident_without_llm_uses_fallback() -> None:
    corpus = _corpus()
    result = asyncio.run(triage_incident(corpus.tickets[0], corpus, None))
    assert result["source"] == "fallback"
    assert result["ticket_id"] == "INC-1"
    assert result["approval_required"] is True


def test_incidents_endpoints() -> None:
    with TestClient(app) as client:
        app.state.incident.corpus = _corpus()
        app.state.incident.llm_client = None
        incidents = client.get("/incidents")
        assert incidents.status_code == 200
        assert len(incidents.json()) == 2

        triage = client.post("/incidents/triage", json={"ticket_id": "INC-1"})
        assert triage.status_code == 200
        body = triage.json()
        assert body["source"] == "fallback"
        assert body["approval_required"] is True

        missing = client.post("/incidents/triage", json={"ticket_id": "NOPE"})
        assert missing.status_code == 404

        stream = client.get("/incidents/stream")
        assert stream.status_code == 200
        assert "event: incident" in stream.text
        assert "event: done" in stream.text
