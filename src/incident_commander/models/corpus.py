"""Normalized corpus: the single schema all sources merge into."""

from pydantic import BaseModel, Field

from incident_commander.models.document import Document
from incident_commander.models.ticket import Ticket


class Corpus(BaseModel):
    """The clean, validated collection Incident Commander reasons over."""

    documents: list[Document] = Field(default_factory=list)
    tickets: list[Ticket] = Field(default_factory=list)
