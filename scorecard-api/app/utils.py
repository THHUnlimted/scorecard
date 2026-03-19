"""Shared utility functions for the scorecard app."""

import enum


def enum_val(x) -> str:
    """Return the .value of an enum member, or str(x) for plain values."""
    return x.value if hasattr(x, "value") else str(x)


def coerce_enum(value, enum_cls: type[enum.Enum]):
    """Coerce a string to an enum member, accepting name, value, or case-insensitive variants.

    Accepted forms (using Bureau.EXPERIAN = "experian" as example):
    - Enum member:      Bureau.EXPERIAN → "experian"
    - Exact value:      "experian"      → "experian"
    - Exact name:       "EXPERIAN"      → "experian"
    - Case-insensitive: "Experian"      → "experian"

    Returns the enum **.value** (str) on success.
    Raises ValueError with valid values list on failure.
    """
    if value is None:
        return None

    # Already an enum member
    if isinstance(value, enum_cls):
        return value.value

    s = str(value)

    # Exact value match
    for member in enum_cls:
        if member.value == s:
            return member.value

    # Exact name match
    for member in enum_cls:
        if member.name == s:
            return member.value

    # Case-insensitive match on both name and value
    s_lower = s.lower()
    for member in enum_cls:
        if member.value.lower() == s_lower or member.name.lower() == s_lower:
            return member.value

    valid = sorted(m.value for m in enum_cls)
    raise ValueError(
        f"Invalid value '{value}'. Must be one of: {valid}"
    )
