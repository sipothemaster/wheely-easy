"""Project-specific exceptions."""

from __future__ import annotations


class WheelyEasyError(Exception):
    """Base exception for user-facing Wheely Easy failures."""


class ConfigurationError(WheelyEasyError):
    """Raised when a project configuration is missing or inconsistent."""
