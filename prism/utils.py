"""
Utility functions for the Prism project manager.
"""

import re
from datetime import datetime
from typing import Optional


def slugify(text: str) -> str:
    """
    Convert a string into a URL-safe slug.

    Args:
        text: The text to slugify

    Returns:
        A lowercase, hyphenated slug safe for use as an identifier

    Example:
        >>> slugify("Build Authentication System")
        'build-authentication-system'
    """
    # Convert to lowercase
    text = text.lower()

    # Replace spaces and underscores with hyphens
    text = re.sub(r"[\s_]+", "-", text)

    # Remove any characters that aren't alphanumeric or hyphens
    text = re.sub(r"[^a-z0-9-]", "", text)

    # Remove multiple consecutive hyphens
    text = re.sub(r"-+", "-", text)

    # Strip leading/trailing hyphens
    text = text.strip("-")

    return text


def generate_unique_slug(base_slug: str, existing_slugs: list[str]) -> str:
    """
    Generate a unique slug by appending a number if the base slug already exists.

    Args:
        base_slug: The base slug to make unique
        existing_slugs: List of already-used slugs

    Returns:
        A unique slug, potentially with a numeric suffix

    Example:
        >>> generate_unique_slug("task", ["task", "task-2"])
        'task-3'
    """
    if base_slug not in existing_slugs:
        return base_slug

    counter = 2
    while f"{base_slug}-{counter}" in existing_slugs:
        counter += 1

    return f"{base_slug}-{counter}"


def format_timestamp(timestamp: Optional[datetime]) -> str:
    """
    Format a datetime object into a human-readable string.

    Args:
        timestamp: The datetime to format, or None

    Returns:
        A formatted string like "2025-01-15 14:30:45" or "Never"
    """
    if timestamp is None:
        return "Never"

    return timestamp.strftime("%Y-%m-%d %H:%M:%S")


def truncate_text(text: str, max_length: int = 50, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length, adding a suffix if truncated.

    Args:
        text: The text to truncate
        max_length: Maximum length before truncation
        suffix: String to append if truncated

    Returns:
        The original or truncated text
    """
    if len(text) <= max_length:
        return text

    return text[: max_length - len(suffix)] + suffix


def validate_slug(slug: str) -> bool:
    """
    Validate that a slug contains only allowed characters.

    Args:
        slug: The slug to validate

    Returns:
        True if the slug is valid, False otherwise
    """
    # Slug must be lowercase alphanumeric with hyphens, not starting/ending with hyphen
    pattern = r"^[a-z0-9]+(-[a-z0-9]+)*$"
    return bool(re.match(pattern, slug))
