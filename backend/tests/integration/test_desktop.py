import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from zipfile import ZipFile

import httpx
import pytest

from app.config import PROJECT_ROOT


def wait_until_ready(process: subprocess.Popen, log_path: Path) -> int:
    deadline = time.monotonic() + 20
    while process.poll() is None and time.monotonic() < deadline:
        for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("PDF_TOOLKIT_READY "):
                return int(line.split()[1])
        time.sleep(0.05)
    pytest.fail(log_path.read_text(encoding="utf-8", errors="replace"))


@pytest.mark.skipif(
    sys.platform != "win32", reason="Exercises the Windows launcher backend"
)
def test_windowless_backend_finds_free_port_and_finishes_job_on_close(
    tmp_path, make_pdf
) -> None:
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if not pythonw.is_file():
        pytest.skip("The current Python installation does not include pythonw.exe")

    frontend = tmp_path / "frontend"
    frontend.mkdir()
    (frontend / "index.html").write_text("<h1>PDF Toolkit</h1>", encoding="utf-8")
    jobs = tmp_path / "jobs"
    source = make_pdf("sample.pdf", ["Desktop conversion"])
    log_path = tmp_path / "desktop.log"
    env = {
        **os.environ,
        "PDF_TOOLKIT_FRONTEND_DIST": str(frontend),
        "PDF_TOOLKIT_TEMP_DIR": str(jobs),
        "PYTHONIOENCODING": "utf-8",
    }

    with socket.socket() as reserved, log_path.open("wb") as log:
        reserved.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        reserved.bind(("127.0.0.1", 0))
        reserved.listen()
        requested_port = reserved.getsockname()[1]
        process = subprocess.Popen(
            [
                str(pythonw),
                "-B",
                "-m",
                "app",
                "--desktop",
                "--port",
                str(requested_port),
            ],
            cwd=PROJECT_ROOT / "backend",
            stdin=subprocess.PIPE,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
        )
        try:
            port = wait_until_ready(process, log_path)
            assert port != requested_port
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", trust_env=False
            ) as client:
                assert client.get("/").raise_for_status().text == "<h1>PDF Toolkit</h1>"
                created = client.post(
                    "/api/pdf-to-jpg",
                    files={"files": (source.name, source.read_bytes())},
                )
                assert created.status_code == 202, created.text
                job_id = created.json()["job_id"]
            assert process.stdin is not None
            process.stdin.close()
            assert process.wait(timeout=20) == 0
            assert "Application shutdown complete" in log_path.read_text(
                encoding="utf-8", errors="replace"
            )
            with ZipFile(jobs / job_id / "pdf-a-jpg.zip") as result:
                assert result.namelist() == ["pagina-0001.jpg"]
                assert result.read("pagina-0001.jpg").startswith(b"\xff\xd8")
            with socket.socket() as connection:
                connection.settimeout(1)
                assert connection.connect_ex(("127.0.0.1", port)) != 0
        finally:
            if process.stdin is not None:
                process.stdin.close()
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
