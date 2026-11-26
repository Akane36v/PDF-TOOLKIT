import asyncio

from app.core.jobs import JobManager


async def clean_periodically(manager: JobManager, stop: asyncio.Event) -> None:
    while not stop.is_set():
        try:
            await asyncio.wait_for(
                stop.wait(), timeout=manager.settings.cleanup_interval_seconds
            )
        except TimeoutError:
            await asyncio.to_thread(manager.cleanup)
