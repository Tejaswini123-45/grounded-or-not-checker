"""Deterministic, evidence-oriented checking of policy answers."""

from .checker import ClaimResult, RequiredFactResult, check, check_required

__all__ = ["ClaimResult", "RequiredFactResult", "check", "check_required"]
