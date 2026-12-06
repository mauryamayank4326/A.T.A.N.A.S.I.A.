
from dataclasses import dataclass

import httpx


@dataclass(frozen=True, slots=True)
class ProviderTimeoutConfig:
    connect: float = 3.0
    read: float = 10.0
    write: float = 5.0
    pool: float = 3.0

    def __post_init__(self) -> None:
        values = (self.connect, self.read, self.write, self.pool)

        if any(value <= 0 for value in values):
            raise ValueError("All timeout values must be positive")

    def to_httpx_timeout(self) -> httpx.Timeout:
        return httpx.Timeout(
            connect=self.connect,
            read=self.read,
            write=self.write,
            pool=self.pool,
        )


DEFAULT_PROVIDER_TIMEOUTS = ProviderTimeoutConfig()
