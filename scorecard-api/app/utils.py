"""Shared utility functions for the scorecard app."""


def enum_val(x) -> str:
    """Return the .value of an enum member, or str(x) for plain values."""
    return x.value if hasattr(x, "value") else str(x)
