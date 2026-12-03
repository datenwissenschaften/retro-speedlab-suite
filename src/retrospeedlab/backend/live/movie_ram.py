from pydantic import BaseModel, Field

VERSION_PATTERN = r"^[0-9a-f]{6,64}$"


class MovieRam(BaseModel):
    version: str = Field(pattern=VERSION_PATTERN)
    every: int
    keys: list[str]
    samples: list[list[int | None]]
