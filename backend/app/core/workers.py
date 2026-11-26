import os
import signal
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
from multiprocessing import get_context
from pathlib import Path
from threading import Lock

from app.config import Settings
from app.core.errors import ToolkitError

PROGRESS_FILE = ".job-progress"


@dataclass(frozen=True)
class JobContext:
    directory: Path
    files: tuple[Path, ...]
    settings: Settings
    report: Callable[[int], None]


def let_server_handle_interrupts() -> None:
    # The server drains and closes the worker pool when it receives Ctrl+C.
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def process_job(
    operation: Callable[[JobContext], Path],
    directory: Path,
    files: tuple[Path, ...],
    settings: Settings,
) -> Path:
    latest = 0

    def report(value: int) -> None:
        nonlocal latest
        value = min(99, value)
        if value > latest:
            # There is a single writer and at most one line per percentage point.
            with (directory / PROGRESS_FILE).open("a", encoding="ascii") as log:
                log.write(f"{value}\n")
            latest = value

    return operation(JobContext(directory, files, settings, report))


class IsolatedWorkers:
    def __init__(self, max_workers: int) -> None:
        self._max_workers = min(max_workers, 61) if os.name == "nt" else max_workers
        self._lock = Lock()
        self._pool: ProcessPoolExecutor | None = None

    def run(self, operation: Callable[[JobContext], Path], context: JobContext) -> Path:
        with self._lock:
            if self._pool is None:
                self._pool = ProcessPoolExecutor(
                    max_workers=self._max_workers,
                    mp_context=get_context("spawn"),
                    initializer=let_server_handle_interrupts,
                )
            pool = self._pool

        progress = context.directory / PROGRESS_FILE
        try:
            future = pool.submit(
                process_job,
                operation,
                context.directory,
                context.files,
                context.settings,
            )
            while not future.done():
                wait((future,), timeout=0.2)
                try:
                    complete, _, _ = progress.read_text(encoding="ascii").rpartition(
                        "\n"
                    )
                except OSError:
                    continue
                if complete:
                    context.report(int(complete.rsplit("\n", 1)[-1]))
            return future.result()
        except BrokenProcessPool as exc:
            with self._lock:
                if self._pool is pool:
                    self._pool = None
                    pool.shutdown(wait=False, cancel_futures=True)
            raise ToolkitError(
                "conversion_worker_failed",
                "Se interrumpió el proceso de conversión. Intenta de nuevo.",
            ) from exc
        finally:
            progress.unlink(missing_ok=True)

    def close(self) -> None:
        if self._pool is not None:
            self._pool.shutdown(wait=True)
