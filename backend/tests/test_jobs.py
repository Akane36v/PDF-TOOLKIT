import os
import time
from threading import Event
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.errors import ToolkitError
from app.core.jobs import JobContext
from app.core.storage import JobStorage
from app.main import create_app


def test_ttl_waits_for_download_and_cleans_abandoned_storage(
    settings, make_pdf, wait_for_job
) -> None:
    settings.ttl_seconds = 1
    settings.cleanup_interval_seconds = 1
    abandoned = settings.temp_dir / str(uuid4())
    abandoned.mkdir(parents=True)
    old = time.time() - 10
    os.utime(abandoned, (old, old))
    source = make_pdf("source.pdf", ["One"])

    app = create_app(settings)
    with TestClient(app) as client:
        assert not abandoned.exists()
        response = client.post(
            "/api/split-pdf",
            files={"files": (source.name, source.read_bytes(), "application/pdf")},
            data={"options": '{"mode":"extract","pages":[1]}'},
        )
        assert response.status_code == 202
        job_id = response.json()["job_id"]
        assert wait_for_job(client, job_id)["status"] == "done"
        manager = app.state.jobs
        with manager.download(UUID(job_id)) as download:
            time.sleep(1.05)
            assert client.get(f"/api/jobs/{job_id}").status_code == 404
            manager.cleanup()
            assert download.path.is_file()

        deadline = time.monotonic() + 3
        while download.path.exists() and time.monotonic() < deadline:
            time.sleep(0.04)
        assert not download.path.parent.exists()


def test_concurrent_jobs_are_bounded(settings, make_pdf, wait_for_job) -> None:
    settings.max_workers = 1
    settings.max_active_jobs = 2
    first_started = Event()
    release_first = Event()
    source = make_pdf("source.pdf", ["One"])

    def first(context: JobContext):
        first_started.set()
        assert release_first.wait(5)
        return context.files[0]

    app = create_app(settings)
    with TestClient(app) as client:
        manager = app.state.jobs
        try:
            results = []
            for service in (first, lambda context: context.files[0]):
                job_id, directory = manager.storage.create()
                uploaded = directory / "source.pdf"
                uploaded.write_bytes(source.read_bytes())
                manager.submit(job_id, "test", directory, (uploaded,), service)
                results.append(job_id)

            assert first_started.wait(1)
            assert manager.get(results[0]).status == "processing"
            assert manager.get(results[1]).status == "pending"
            assert client.get(f"/api/jobs/{results[0]}/download").status_code == 409
            with pytest.raises(ToolkitError, match="trabajos activos"):
                manager.submit(uuid4(), "test", directory, (), first)
        finally:
            release_first.set()
        for job_id in results:
            assert wait_for_job(client, str(job_id))["status"] == "done"


def test_storage_prevents_two_process_owners(settings) -> None:
    with JobStorage(settings.temp_dir).own_root():
        with pytest.raises(RuntimeError, match="temporary directory"):
            with JobStorage(settings.temp_dir).own_root():
                pytest.fail("The second owner should not acquire the lock")
