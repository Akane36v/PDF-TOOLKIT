import os
import re
import shutil
import signal
import subprocess
from pathlib import Path

from app.core.errors import ToolkitError

PROGRAM_FILES = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))


def find_program(
    configured: Path | None, names: tuple[str, ...], fallback: Path | None = None
) -> Path | None:
    if configured is not None:
        return configured.resolve() if configured.is_file() else None
    for name in names:
        if executable := shutil.which(name):
            return Path(executable).resolve()
    return fallback.resolve() if fallback is not None and fallback.is_file() else None


def find_libreoffice(configured: Path | None = None) -> Path | None:
    if os.name == "nt":
        return find_program(
            configured,
            ("soffice.com", "soffice.exe"),
            PROGRAM_FILES / "LibreOffice/program/soffice.com",
        )
    return find_program(
        configured,
        ("libreoffice", "soffice"),
        Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
    )


def find_tesseract(configured: Path | None = None) -> Path | None:
    if os.name == "nt":
        return find_program(
            configured,
            ("tesseract.exe",),
            PROGRAM_FILES / "Tesseract-OCR/tesseract.exe",
        )
    return find_program(configured, ("tesseract",))


def find_ghostscript(configured: Path | None = None) -> Path | None:
    if configured is not None:
        return configured.resolve() if configured.is_file() else None

    names = ("gswin64c.exe", "gswin32c.exe") if os.name == "nt" else ("gs",)
    for name in names:
        if executable := shutil.which(name):
            return Path(executable).resolve()

    if os.name == "nt":
        base = PROGRAM_FILES / "gs"
        for install in sorted(
            base.glob("gs*"),
            key=lambda path: tuple(map(int, re.findall(r"\d+", path.name))),
            reverse=True,
        ):
            candidate = install / "bin" / "gswin64c.exe"
            if candidate.is_file():
                return candidate.resolve()
    return None


def stop_process_tree(process: subprocess.Popen[str]) -> None:
    if os.name == "nt":
        taskkill = (
            Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/taskkill.exe"
        )
        try:
            subprocess.run(
                [str(taskkill), "/PID", str(process.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if process.poll() is None:
        process.kill()


def run_local_process(
    executable: Path,
    args: list[str],
    *,
    directory: Path,
    timeout: float,
    name: str,
    env: dict[str, str] | None = None,
    capture_output: bool = False,
) -> str:
    try:
        with subprocess.Popen(
            [str(executable), *args],
            cwd=directory,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE if capture_output else subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=os.name != "nt",
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        ) as process:
            try:
                output, _ = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired as exc:
                stop_process_tree(process)
                raise ToolkitError(
                    "process_timeout",
                    f"{name} superó el tiempo máximo de procesamiento.",
                ) from exc
            if process.returncode:
                raise ToolkitError(
                    "process_failed", f"{name} no pudo procesar el archivo."
                )
            return output or ""
    except OSError as exc:
        raise ToolkitError(
            "engine_unavailable", f"No se pudo ejecutar {name}.", 503
        ) from exc
