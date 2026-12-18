"""Custom error hierarchy for Incident Commander.

The hierarchy lets callers distinguish recoverable problems (bad input,
invalid state transitions) from fatal/internal ones:

- ``ValidationError`` / ``InvalidStateTransitionError`` are recoverable —
  the caller can fix the input or retry with a different state.
- ``IncidentInternalError`` signals an unexpected failure that should not be
  swallowed.
"""


class IncidentError(Exception):
    """Base class for all Incident Commander errors."""


class ValidationError(IncidentError, ValueError):
    """Recoverable: input failed domain validation."""


class NotFoundError(IncidentError):
    """Recoverable: a referenced entity does not exist."""


class InvalidStateTransitionError(IncidentError):
    """Recoverable: an operation is not allowed in the current state."""


class IncidentInternalError(IncidentError):
    """Fatal: an unexpected internal failure."""


class LLMError(IncidentError):
    """Base class for LLM call failures."""


class LLMProviderError(LLMError):
    """The model provider call failed or returned an unusable response."""


class LLMTimeoutError(LLMError):
    """The model provider call exceeded the configured timeout."""


class LLMInvalidOutputError(LLMError):
    """The model output failed schema validation after all retries."""


class LLMCostCapExceededError(LLMError):
    """A model call exceeded the configured per-call cost cap."""
