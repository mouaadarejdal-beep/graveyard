"""URL-form acceptance evidence for FR-001/002 and AC-01 (no acquisition)."""

import pytest
from graveyard.repository_url import validate_repository_url


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("https://github.com/owner/repo", "https://github.com/owner/repo"),
        ("https://github.com/owner/repo/", "https://github.com/owner/repo"),
        ("https://github.com/owner/repo.git", "https://github.com/owner/repo"),
        ("https://github.com/owner/repo.git/", "https://github.com/owner/repo"),
        ("HTTPS://GitHub.COM/Owner/Repo", "https://github.com/Owner/Repo"),
        ("https://github.com/team-2/my_repo.v1-2", "https://github.com/team-2/my_repo.v1-2"),
        ("https://github.com/a/b", "https://github.com/a/b"),
        ("https://github.com/a/.github", "https://github.com/a/.github"),
        ("https://github.com/a/repo.git.backup", "https://github.com/a/repo.git.backup"),
        ("https://github.com/a/repo.GIT", "https://github.com/a/repo.GIT"),
    ],
)
def test_valid_urls_normalize_consistently(value, expected):
    assert validate_repository_url(value) == expected
    assert validate_repository_url(expected) == expected


def test_exactly_one_git_suffix_is_removed():
    assert validate_repository_url("https://github.com/a/repo.git.git/") == (
        "https://github.com/a/repo.git"
    )


@pytest.mark.parametrize(
    "value",
    [
        "",
        " ",
        None,
        42,
        b"https://github.com/a/b",
        "github.com/a/b",
        "//github.com/a/b",
        "http://github.com/a/b",
        "ssh://github.com/a/b",
        "git://github.com/a/b",
        "file:///github.com/a/b",
        "git@github.com:a/b.git",
        "https:/github.com/a/b",
        "https:///github.com/a/b",
        "https://gitlab.com/a/b",
        "https://www.github.com/a/b",
        "https://github.com.evil.example/a/b",
        "https://evilgithub.com/a/b",
        "https://github.com./a/b",
        "https://127.0.0.1/a/b",
        "https://[::1]/a/b",
        "https://[github.com/a/b",
        "https://github.com:443/a/b",
        "https://github.com:8080/a/b",
        "https://github.com:/a/b",
        "https://github.com:bad/a/b",
        "https://user:password@github.com/a/b",
        "https://user@github.com/a/b",
        "https://@github.com/a/b",
        "https://github.com@evil.example/a/b",
        "https://evil.example@github.com/a/b",
        "https://github.com",
        "https://github.com/",
        "https://github.com/a",
        "https://github.com/a/",
        "https://github.com//b",
        "https://github.com/a//b",
        "https://github.com/a/b//",
        "https://github.com/a/b/tree/main",
        "https://github.com/a/b/issues",
        "https://github.com/a/.",
        "https://github.com/a/..",
        "https://github.com/../b",
        "https://github.com/a/.git",
        "https://github.com/a/..git",
        "https://github.com/a/...git",
        "https://github.com/a_b/repo",
        "https://github.com/a.b/repo",
        "https://github.com/a/repo;command",
        "https://github.com/a/$(command)",
        "https://github.com/a/<script>",
        "https://github.com/a/b?x=1",
        "https://github.com/a/b?",
        "https://github.com/a/b#readme",
        "https://github.com/a/b#",
        "https://github.com/a/b?#",
        "https://github.com/a/%2e%2e",
        "https://github.com/a/b%2fc",
        "https://github.com/a/%62",
        "https://%67ithub.com/a/b",
        "https://github.com/a/b%",
        "https://github.com\\@evil.example/a/b",
        "https://github.com/a\\b",
        " https://github.com/a/b",
        "https://github.com/a/b ",
        "https://github.com/a/b\n",
        "https://git\thub.com/a/b",
        "https://github.com/a/b\r\n",
        "\x00https://github.com/a/b",
        "https://github.com/a/b\x7f",
        "https://github.com/a/b\u00a0",
        "https://github.com/a/b\u200b",
        "https://gіthub.com/a/b",  # Cyrillic i.
        "https://github.com/a/répo",
        "https://github.com／evil.example/a/b",  # Fullwidth slash.
    ],
)
def test_invalid_and_malicious_urls_are_rejected(value):
    with pytest.raises(ValueError) as error:
        validate_repository_url(value)
    assert str(error.value)


@pytest.mark.parametrize("character", [chr(code) for code in range(33)] + ["\x7f"])
def test_ascii_controls_and_spaces_are_never_silently_removed(character):
    for value in (
        character + "https://github.com/a/b",
        "https://git" + character + "hub.com/a/b",
        "https://github.com/a/b" + character,
    ):
        with pytest.raises(ValueError):
            validate_repository_url(value)


@pytest.mark.parametrize("authority", ["private-token@github.com", "[private-token"])
def test_errors_do_not_disclose_input_even_when_parsing_fails(authority):
    value = f"https://{authority}/owner/repo"
    with pytest.raises(ValueError) as error:
        validate_repository_url(value)
    assert "private-token" not in str(error.value)
    assert value not in str(error.value)
    assert error.value.__cause__ is None
    assert error.value.__suppress_context__ or error.value.__context__ is None


@pytest.mark.parametrize(
    ("value", "guidance"),
    [
        ("", "non-empty text"),
        ("http://github.com/a/b", "HTTPS"),
        ("https://example.com/a/b", "github.com"),
        ("https://github.com/a/b/tree/main", "/owner/repository"),
        ("https://github.com/a/b?", "Remove query parameters"),
    ],
)
def test_rejection_messages_explain_how_to_fix_input(value, guidance):
    with pytest.raises(ValueError, match=guidance):
        validate_repository_url(value)
