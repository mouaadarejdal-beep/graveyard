"""Application-owned synthetic Git history. Never accepts repository paths or code."""

import threading
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from graveyard.git_process import AcquisitionLimits, GitProcess, RunBudget
from graveyard.repository_acquisition import AcquisitionController, RepositoryIdentity


@contextmanager
def acquire_demo(kind: str, cancellation: threading.Event):
    if kind not in {"mixed", "limited"}:
        raise ValueError("Unknown fixture.")
    with TemporaryDirectory(prefix="graveyard-demo-") as temporary:
        parent = Path(temporary)
        runtime = parent / "runtime"
        runtime.mkdir(mode=0o700)
        git = GitProcess(runtime, RunBudget(AcquisitionLimits(), cancellation))
        source = parent / "source"
        git._git(("init", "--initial-branch=main", str(source)), parent)
        files = {
            "archive/old.py": "# TODO: document the old format\ndef _forgotten():\n    return 42\n",
            "src/app.py": "def _used():\n    return 1\n\nprint(_used())\n",
            "web/widget.ts": (
                "export {};\n// FIXME: support keyboard shortcuts\n"
                "function unusedWidget() { return 1; }\n"
            ),
            "web/helpers.js": "export {};\nfunction unusedHelper() { return 2; }\n",
            "legacy/Main.java": "// TODO: revisit format\nclass Main {}\n",
            "pages/index.html": "<p>A synthetic repository, never executed.</p>\n",
            "native/main.cpp": "// FIXME: clarify input contract\nint main() { return 0; }\n",
            "README.md": "# Synthetic demo\nNo public repository was downloaded.\n",
        }
        for index in range(10):
            if index == 0:
                for name, text in files.items():
                    target = source / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(text)
            (source / "src" / "app.py").write_text(files["src/app.py"] + f"\nVERSION = {index}\n")
            git._git(("add", "--", "."), source)
            author = "Ada" if index < 8 else "Lin"
            git.environment.update(
                {
                    "GIT_AUTHOR_NAME": author,
                    "GIT_AUTHOR_EMAIL": author.lower() + "@example.invalid",
                    "GIT_AUTHOR_DATE": f"2024-01-{index + 1:02d}T00:00:00Z",
                    "GIT_COMMITTER_DATE": f"2024-01-{index + 1:02d}T00:00:00Z",
                }
            )
            git._git(
                ("commit", "--quiet", "-m", f"Fixture revision {index}"),
                source,
                fixture_configuration=("user.name=Fixture", "user.email=fixture@example.invalid"),
            )
        runs = parent / "runs"
        runs.mkdir(mode=0o700)
        controller = AcquisitionController(runs)

        def transport(process, destination):
            process._clone(
                str(source),
                destination,
                depth=2 if kind == "limited" else None,
                fixture_configuration=("protocol.file.allow=always",),
            )

        with controller._acquire(
            RepositoryIdentity.from_url(f"https://github.com/graveyard-fixtures/{kind}"),
            transport,
            cancellation,
            _budget=git.budget,
        ) as acquired:
            yield acquired
