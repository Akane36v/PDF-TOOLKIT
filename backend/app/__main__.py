import argparse
import errno
import os
import socket
import sys
from multiprocessing import freeze_support
from threading import Thread

import uvicorn

from app.config import PROJECT_ROOT, Settings
from app.main import create_app


class DesktopServer(uvicorn.Server):
    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        if self.started:
            port = self.servers[0].sockets[0].getsockname()[1]
            print(f"PDF_TOOLKIT_READY {port}", flush=True)


def run_desktop(config: uvicorn.Config) -> None:
    server = DesktopServer(config)

    def wait_for_launcher() -> None:
        # EOF requests shutdown even if the launcher exits unexpectedly.
        try:
            os.read(sys.stdin.fileno(), 1)
        finally:
            server.should_exit = True

    with socket.socket() as listener:
        if os.name == "nt":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            listener.bind((config.host, config.port))
        except OSError as error:
            if error.errno not in {errno.EACCES, errno.EADDRINUSE, 10013, 10048}:
                raise
            listener.bind((config.host, 0))
        listener.listen()
        Thread(target=wait_for_launcher, daemon=True).start()
        server.run(sockets=[listener])


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PDF Toolkit on this computer.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--desktop", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")

    settings = Settings()
    if not (settings.frontend_dist / "index.html").is_file():
        parser.exit(1, "Frontend build not found. Run the setup script first.\n")
    if args.desktop and "temp_dir" not in settings.model_fields_set:
        settings.temp_dir = PROJECT_ROOT / ".venv" / "desktop-jobs"

    app = create_app(settings)
    try:
        if args.desktop:
            run_desktop(uvicorn.Config(app, host="127.0.0.1", port=args.port))
        else:
            uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    freeze_support()
    main()
