import logging
import os
import shutil
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4

logger = logging.getLogger("pdf_toolkit.storage")


class JobStorage:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self._abandoned: dict[UUID, float] = {}

    @contextmanager
    def own_root(self) -> Iterator[None]:
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (self.root / ".lock").open("a+b") as lock_file:
            descriptor = lock_file.fileno()
            try:
                if os.name == "nt":
                    import msvcrt

                    lock_file.seek(0)
                    msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise RuntimeError(
                    "Another PDF Toolkit process owns this temporary directory."
                ) from exc

            # Closing the descriptor releases the lock, including on startup failure.
            for directory in self.root.iterdir():
                try:
                    job_id = UUID(directory.name)
                except ValueError:
                    continue
                if directory.name == str(job_id) and directory.is_dir():
                    self._abandoned[job_id] = directory.stat().st_mtime
            yield

    def create(self) -> tuple[UUID, Path]:
        job_id = uuid4()
        directory = self.root / str(job_id)
        directory.mkdir(mode=0o700)
        return job_id, directory

    def delete(self, job_id: UUID) -> bool:
        directory = self.root / str(job_id)
        try:
            if directory.is_symlink() or directory.resolve() != directory:
                raise OSError("Job directory points to an unexpected location.")
            shutil.rmtree(directory)
        except FileNotFoundError:
            return True
        except OSError:
            logger.warning(
                "job_directory_cleanup_failed", extra={"job_id": str(job_id)}
            )
            return False
        return True

    def prune_abandoned(self, ttl_seconds: int) -> None:
        cutoff = time.time() - ttl_seconds
        for job_id, modified in list(self._abandoned.items()):
            if modified <= cutoff and self.delete(job_id):
                del self._abandoned[job_id]
