"""
Shared utility functions
"""


def truncate_string(s: str, max_length: int = 100) -> str:
    """
    Truncate a string to a maximum length

    Args:
        s: String to truncate
        max_length: Maximum length

    Returns:
        Truncated string
    """
    if len(s) <= max_length:
        return s
    return s[:max_length] + "..."


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers, returning a default value if denominator is zero

    Args:
        numerator: Numerator
        denominator: Denominator
        default: Default value to return if denominator is zero

    Returns:
        Result of division or default value
    """
    if denominator == 0:
        return default
    return numerator / denominator
