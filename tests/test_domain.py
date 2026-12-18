"""Tests for the CB-01 incident domain report."""

from incident_commander.domain import build_report
from incident_commander.models import Corpus, Document, Ticket, TicketPriority


def test_build_report_summarizes_corpus() -> None:
    corpus = Corpus(
        documents=[
            Document(
                id="D1",
                title="VPN Runbook",
                source_uri="file:///runbook.md",
                content="Renew VPN certificate.",
            ),
            Document(
                id="D2",
                title="Billing FAQ",
                source_uri="file:///billing.md",
                content="Invoices monthly.",
            ),
        ],
        tickets=[
            Ticket(
                id="T1",
                title="VPN drops",
                requester="a@b.c",
                priority=TicketPriority.HIGH,
                description="certificate expired",
            ),
            Ticket(
                id="T2",
                title="Invoice question",
                requester="c@d.e",
                priority=TicketPriority.LOW,
                description="billing",
            ),
        ],
    )
    report = build_report(corpus)
    assert report["product"] == "Autonomous Incident Commander"
    assert report["ticket_count"] == 2
    assert report["by_priority"]["high"] == 1
    assert "D1" in report["runbook_documents"]
    assert report["approval_required_count"] == 1
