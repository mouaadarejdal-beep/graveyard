"""Offline fixture runner: python -m graveyard --fixture mixed > report.json."""

import argparse
import json
import sys
import threading
from datetime import UTC, datetime
from uuid import uuid4

from graveyard.git_process import AcquisitionError
from graveyard.pipeline import scan_fixture


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze a trusted Graveyard fixture offline.")
    parser.add_argument("--fixture", choices=("mixed", "limited"), default="mixed")
    args = parser.parse_args()
    try:
        report = scan_fixture(
            args.fixture,
            uuid4().hex,
            datetime.now(UTC),
            threading.Event(),
            lambda phase: print(phase, file=sys.stderr),
        )
    except AcquisitionError as error:
        print(json.dumps(error.as_dict()), file=sys.stderr)
        return 1
    print(report.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
