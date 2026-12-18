"""Command-line interface for Incident Commander."""

import argparse

from incident_commander import __version__


def main() -> None:
    """Entry point for the ``incident`` command."""
    parser = argparse.ArgumentParser(
        prog="incident",
        description="Incident Commander - incident triage and remediation copilot.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"incident-commander {__version__}",
    )
    parser.parse_args()
