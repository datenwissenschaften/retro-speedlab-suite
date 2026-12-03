from datetime import UTC, datetime, timedelta

JPEG_START = b"\xff\xd8"
MAX_BYTES = 300 * 1024
FRESH_FOR = timedelta(seconds=30)


class AttemptsMosaic:
    def __init__(self) -> None:
        self.jpeg = b""
        self.seeds: list[int] = []
        self.received_at = datetime.min.replace(tzinfo=UTC)

    def save(self, jpeg: bytes, seeds: list[int]) -> None:
        if not jpeg.startswith(JPEG_START) or len(jpeg) > MAX_BYTES:
            raise ValueError(f"The attempts mosaic is a JPEG of at most {MAX_BYTES} bytes")
        self.jpeg = jpeg
        self.seeds = seeds
        self.received_at = datetime.now(UTC)

    def fresh(self) -> bool:
        return datetime.now(UTC) - self.received_at < FRESH_FOR
