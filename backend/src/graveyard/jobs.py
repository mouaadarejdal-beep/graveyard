"""One local scan at a time; safe in-memory states with bounded retention."""

import secrets
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

from graveyard.git_process import AcquisitionError
from graveyard.repository_acquisition import RepositoryIdentity


class JobManager:
    def __init__(self, runner):
        self.runner = runner
        self.lock = threading.Lock()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="graveyard")
        self.jobs = {}
        self.active = False
        self.cancellation = threading.Event()

    def start(self, target: str | RepositoryIdentity) -> dict:
        with self.lock:
            if self.active:
                raise AcquisitionError("busy")
            self.active = True
            self.cancellation = threading.Event()
            job_id = secrets.token_hex(16)
            job = {"id": job_id, "status": "queued", "phase": "Queued", "error": None}
            self.jobs[job_id] = {**job, "report": None}
            while len(self.jobs) > 3:
                del self.jobs[next(iter(self.jobs))]
            self.pool.submit(self._run, job_id, target, self.cancellation)
            return job

    def _run(self, job_id, target, cancellation):
        def progress(phase):
            with self.lock:
                self.jobs[job_id].update(status="running", phase=phase)

        started = datetime.now(UTC)
        try:
            report = self.runner(target, job_id, started, cancellation, progress)
            with self.lock:
                self.jobs[job_id].update(
                    status=report.status,
                    phase="Report ready",
                    report=report.model_dump(mode="json"),
                )
        except AcquisitionError as error:
            with self.lock:
                self.jobs[job_id].update(
                    status=error.as_dict()["status"], phase="Stopped", error=error.as_dict()
                )
        except Exception:
            # Do not return repository content, subprocess stderr or host paths.
            with self.lock:
                self.jobs[job_id].update(
                    status="failed",
                    phase="Stopped",
                    error={
                        "code": "analysis_failed",
                        "message": "Analysis could not produce a valid report.",
                    },
                )
        finally:
            with self.lock:
                self.active = False

    def get(self, job_id, include_report=False):
        with self.lock:
            job = self.jobs.get(job_id)
            if job is None:
                return None
            return {key: value for key, value in job.items() if include_report or key != "report"}

    def close(self):
        self.cancellation.set()
        self.pool.shutdown(wait=True, cancel_futures=True)
