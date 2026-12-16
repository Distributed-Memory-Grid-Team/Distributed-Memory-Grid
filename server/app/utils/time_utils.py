import time
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Callable, Any


class TimeUtils:

    @staticmethod
    def current_timestamp() -> float:
        return time.time()

    @staticmethod
    def current_datetime() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def current_iso_timestamp() -> str:
        return TimeUtils.current_datetime().isoformat()

    @staticmethod
    def measure_time(function: Callable, *args, **kwargs) -> tuple[Any, float]:
        start = time.perf_counter()

        result = function(*args, **kwargs)

        elapsed_ms = (time.perf_counter() - start) * 1000

        return result, round(elapsed_ms, 3)

    @staticmethod
    async def async_sleep(seconds: float) -> None:
        await asyncio.sleep(max(0, seconds))

    @staticmethod
    def format_duration(seconds: float) -> str:
        seconds = max(0, int(seconds))

        hours, remainder = divmod(seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    @staticmethod
    def timestamp_to_datetime(timestamp: float) -> datetime:
        return datetime.fromtimestamp(timestamp, tz=timezone.utc)

    @staticmethod
    def datetime_to_timestamp(value: datetime) -> float:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)

        return value.timestamp()

    @staticmethod
    def add_seconds(
        value: datetime,
        seconds: float,
    ) -> datetime:

        return value + timedelta(seconds=seconds)

    @staticmethod
    def is_expired(
        timestamp: float,
        timeout_seconds: float,
    ) -> bool:

        return time.time() - timestamp > timeout_seconds