from collections.abc import Iterable
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def write_zip(destination: Path, members: Iterable[Path]) -> None:
    with ZipFile(
        destination, mode="x", compression=ZIP_DEFLATED, compresslevel=3
    ) as archive:
        for member in members:
            archive.write(member, arcname=member.name)
