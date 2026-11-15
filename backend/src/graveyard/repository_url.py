"""Offline GitHub repository URL validation for FR-001, FR-002, and AC-01."""

import re
from urllib.parse import urlsplit


def validate_repository_url(value: str) -> str:
    """Return a validated HTTPS GitHub URL or raise a safe, actionable ValueError.

    Accept ASCII owner characters A-Z, a-z, 0-9 and hyphens; repository
    names additionally allow underscores and periods, except '.' and '..'.
    Scheme and host are case-insensitive; path capitalization is preserved.
    Ports, credentials, whitespace, controls, encoding, queries and fragments
    are rejected. Remove one trailing slash and one terminal '.git' suffix.
    Consequently, repeated '.git' suffixes lose one suffix per invocation.

    This checks syntax only: existence and public visibility are not verified.
    """
    if not isinstance(value, str) or not value:
        raise ValueError("Enter a GitHub repository URL as non-empty text.")

    # urlsplit can discard controls: reject them before parsing or normalization.
    if any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError("Remove whitespace and control characters from the URL.")
    if "\\" in value or "%" in value:
        raise ValueError("Use an unencoded URL without backslashes.")
    # Checking the raw delimiters also rejects empty queries and fragments.
    if "?" in value or "#" in value:
        raise ValueError("Remove query parameters and fragments from the URL.")

    try:
        parts = urlsplit(value)
    except ValueError:
        raise ValueError("Enter a URL in the form https://github.com/owner/repository.") from None

    if parts.scheme.lower() != "https":
        raise ValueError("Use an HTTPS URL: https://github.com/owner/repository.")
    # Compare the complete authority, so userinfo, ports and host suffixes fail.
    if parts.netloc.lower() != "github.com":
        raise ValueError("Use github.com without credentials, ports or subdomains.")

    segments = parts.path.removesuffix("/").split("/")
    if len(segments) != 3 or segments[0] != "":
        raise ValueError("Use exactly /owner/repository, without extra path segments.")
    owner, repository = segments[1], segments[2].removesuffix(".git")
    if re.fullmatch(r"[A-Za-z0-9-]+", owner) is None:
        raise ValueError("Use an owner name containing ASCII letters, digits or hyphens.")
    if re.fullmatch(r"[A-Za-z0-9_.-]+", repository) is None or repository in {".", ".."}:
        raise ValueError(
            "Use a repository name containing ASCII letters, digits, hyphens, underscores "
            "or periods; the name cannot be empty, '.' or '..'."
        )

    return f"https://github.com/{owner}/{repository}"
