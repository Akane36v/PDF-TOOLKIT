import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir

from app.core.errors import ToolkitError
from app.core.processes import find_libreoffice, run_local_process
from app.core.validation import open_pdf
from app.core.workers import JobContext

PROFILE_SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
  <item oor:path="/org.openoffice.Office.Common/Security/Scripting">
    <prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop>
    <prop oor:name="DisableActiveContent" oor:op="fuse"><value>true</value></prop>
    <prop oor:name="BlockUntrustedRefererLinks" oor:op="fuse"><value>true</value></prop>
  </item>
  <item oor:path="/org.openoffice.Office.Calc/Content/Update">
    <prop oor:name="Link" oor:op="fuse"><value>2</value></prop>
  </item>
</oor:items>
"""


class OfficeConversion:
    def __init__(self, context: JobContext, workspace: Path) -> None:
        executable = find_libreoffice(context.settings.libreoffice)
        if executable is None:
            raise ToolkitError(
                "engine_unavailable",
                "Instala LibreOffice o configura su ruta para convertir archivos de Office.",
                503,
            )
        self.executable = executable
        self.timeout = context.settings.libreoffice_timeout_seconds
        self.workspace = workspace
        self.profile = workspace / "profile"
        self.outbox = workspace / "output"
        self.outbox.mkdir()
        user = self.profile / "user"
        user.mkdir(parents=True)
        (user / "registrymodifications.xcu").write_text(
            PROFILE_SETTINGS, encoding="utf-8"
        )

    def convert(self, source: Path, target: str) -> Path:
        if not source.is_relative_to(self.workspace):
            staged = self.workspace / f"input{source.suffix}"
            shutil.copyfile(source, staged)
            source = staged
        run_local_process(
            self.executable,
            [
                f"-env:UserInstallation={self.profile.as_uri()}",
                "--headless",
                "--nologo",
                "--nodefault",
                "--norestore",
                "--convert-to",
                target,
                "--outdir",
                str(self.outbox),
                str(source),
            ],
            directory=self.workspace,
            timeout=self.timeout,
            name="LibreOffice",
        )
        suffix = target.split(":", 1)[0]
        result = self.outbox / f"{source.stem}.{suffix}"
        if not result.is_file() or result.stat().st_size == 0:
            raise ToolkitError(
                "office_conversion_failed",
                "LibreOffice no generó un resultado. Comprueba que el documento se pueda abrir y que no requiera contraseña.",
            )
        return result

    def to_pdf(self, source: Path, filter_name: str, output: Path) -> Path:
        converted = self.convert(source, f"pdf:{filter_name}")
        try:
            with open_pdf(converted):
                pass
        except ToolkitError as exc:
            raise ToolkitError(
                "invalid_engine_result", "LibreOffice no generó un PDF válido."
            ) from exc
        shutil.move(converted, output)
        return output


@contextmanager
def office_workspace(context: JobContext) -> Iterator[OfficeConversion]:
    directory = context.directory
    if os.name == "nt":
        # LibreOffice creates deeply nested profile paths with legacy Windows limits.
        candidates = [Path(gettempdir()), context.settings.temp_dir]
        directory = min(
            (path for path in candidates if path.is_dir()),
            key=lambda path: len(str(path)),
        )
    with TemporaryDirectory(dir=directory, prefix="lo-") as workspace:
        yield OfficeConversion(context, Path(workspace))
