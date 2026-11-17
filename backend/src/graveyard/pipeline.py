"""Fixture scan orchestration. Independent detectors feed one validated report."""

import hashlib
from dataclasses import asdict
from datetime import UTC, datetime

from graveyard.contributors import contribution_evidence
from graveyard.demo import acquire_demo
from graveyard.git_history import HistorySettings
from graveyard.report import Check, Finding, Report, Repository, Score
from graveyard.source_files import language_for_path


def finding_id(commit, category, path_identity, location=""):
    return hashlib.sha256(
        "\0".join((commit or "empty", category, path_identity, location)).encode()
    ).hexdigest()


def scan_fixture(fixture, run_id, started_at, cancellation, progress):
    reference = datetime(2026, 11, 17, tzinfo=UTC)
    progress("Building and acquiring a trusted local fixture")
    with acquire_demo(fixture, cancellation) as acquired:
        return build_report(acquired, run_id, started_at, reference, progress, fixture=True)


def build_report(acquired, run_id, started_at, reference, progress, *, fixture):
    progress("Reading pinned Git history")
    history = acquired.analyze_history(HistorySettings(reference))
    findings = []
    checks = []
    evidence = []
    for file in history.files:
        acquired._git.budget.check()
        language = language_for_path(file.path)
        checks.append(
            Check(
                category="tombstones",
                path=file.path,
                language=language,
                capability="complete",
                status=file.status,
                eligible=int(file.eligible),
                assessed=int(file.eligible and file.inactivity_days is not None),
                flagged=int(file.tombstone is True),
                reason=", ".join(file.warnings) or None,
            )
        )
        details = asdict(file)
        details["contributions"] = contribution_evidence(file.touches)
        evidence.append(details)
        if file.tombstone:
            findings.append(
                Finding(
                    id=finding_id(history.commit_id, "tombstones", file.path_bytes_base64),
                    category="tombstones",
                    title="Inactive file",
                    path=file.path,
                    path_bytes_base64=file.path_bytes_base64,
                    certainty="heuristic",
                    status=file.status,
                    method=history.method,
                    evidence={
                        "last_observed_commit": file.last_observed_commit,
                        "last_observed_at": file.last_observed_at,
                        "inactivity_days": file.inactivity_days,
                        "threshold_days": history.threshold_days,
                    },
                    limitations=list(history.limitations) + list(file.warnings),
                )
            )
        for category in ("bus_factor", "ghosts", "cobwebs"):
            unsupported = category == "ghosts" and language not in {
                "Python",
                "JavaScript",
                "TypeScript",
            }
            checks.append(
                Check(
                    category=category,
                    path=file.path,
                    language=language,
                    capability="unavailable",
                    status="skipped",
                    eligible=int(file.eligible and not unsupported),
                    assessed=0,
                    flagged=0,
                    reason="unsupported" if unsupported else "policy_approval_pending",
                )
            )
    progress("Validating the report")
    report = Report(
        run_id=run_id,
        started_at=started_at,
        completed_at=datetime.now(UTC),
        reference_time=reference,
        status="partial",
        repository=Repository(
            url=history.repository_url,
            commit_id=history.commit_id,
            resolved_ref=history.resolved_ref,
            history=history.history,
            history_scope=history.history_scope,
            fixture=fixture,
        ),
        settings={
            "tombstone_threshold_days": history.threshold_days,
            "history_max_commits": history.max_commits,
            "history_max_path_visits": history.max_path_visits,
        },
        findings=sorted(findings, key=lambda finding: (finding.category, finding.path, finding.id)),
        coverage=checks,
        file_evidence=evidence,
        score=Score(
            value=None,
            reason="policy_approval_pending",
            formula_version="unconfigured",
            provisional=True,
            comparability="limited",
            components=[],
        ),
        warnings=sorted(
            set(history.warnings)
            | {
                *({"trusted_fixture_only", "worker_isolation_unverified"} if fixture else set()),
                "policy_approval_pending",
            }
        ),
        errors=[],
    )
    return report
