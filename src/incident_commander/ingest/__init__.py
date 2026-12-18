"""Ingestion pipeline: load heterogeneous sources into one clean corpus."""

from incident_commander.ingest.pipeline import IngestReport, run_pipeline
from incident_commander.ingest.quality import QualityIssue, check_corpus
from incident_commander.ingest.settings import Settings
from incident_commander.models import Corpus

__all__ = [
    "Corpus",
    "IngestReport",
    "QualityIssue",
    "Settings",
    "check_corpus",
    "run_pipeline",
]
