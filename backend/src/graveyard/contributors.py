"""Exact Git author identities and contribution evidence; no alias guessing."""

import hashlib
import re
from collections import Counter
from dataclasses import dataclass

_AUTHOR = re.compile(rb"author ([^<>\n]+) <([^<>\n]+)> -?[0-9]+ [+-][0-9]{4}")


@dataclass(frozen=True)
class CommitTouch:
    commit_id: str
    author_id: str | None
    author_name: str | None


def identify_author(commit_id: str, headers: list[bytes]) -> CommitTouch:
    """Trim outer ASCII spaces; retain case/internal spaces; ignore mailmap.

    The exact UTF-8 name/email pair defines identity. Missing/invalid identities
    remain unknown. A digest permits grouping without exporting email addresses.
    """
    lines = [line for line in headers if line.startswith(b"author ")]
    match = _AUTHOR.fullmatch(lines[0]) if len(lines) == 1 else None
    if match:
        try:
            name, email = (part.decode("utf-8").strip(" ") for part in match.groups())
        except UnicodeDecodeError:
            name = email = ""
        if name and email and not any(ord(c) < 32 or ord(c) == 127 for c in name + email):
            identity = hashlib.sha256((name + "\0" + email).encode()).hexdigest()
            return CommitTouch(commit_id, identity, name)
    return CommitTouch(commit_id, None, None)


def contribution_evidence(touches: tuple[CommitTouch, ...]) -> dict:
    """Each distinct commit counts once, regardless of changed line count."""
    unique = {touch.commit_id: touch for touch in touches}
    counts = Counter(touch.author_id for touch in unique.values() if touch.author_id is not None)
    names = {touch.author_id: touch.author_name for touch in unique.values()}
    total = len(unique)
    authors = [
        {"id": author, "name": names[author], "commits": count, "share": count / total}
        for author, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    top = authors[0]["share"] if authors else None
    return {
        "total_commits": total,
        "distinct_contributors": len(authors),
        "unknown_author_commits": sum(touch.author_id is None for touch in unique.values()),
        "authors": authors,
        "top_share": top,
        "top_author_ids": [author["id"] for author in authors if author["share"] == top],
        "commit_ids": sorted(unique),
    }
