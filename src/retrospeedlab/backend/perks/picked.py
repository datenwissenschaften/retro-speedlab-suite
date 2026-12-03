import gzip
import json

from .board import Pick


def lab_on_air(metadata: dict) -> bool:
    return "lab_run" in metadata and metadata["lab_run"]["active"]


def picked_snapshot(document: bytes, reported: dict, pick: Pick) -> bytes:
    snapshot = json.loads(gzip.decompress(document))
    metadata = {**snapshot["metadata"], "speedrun": reported, "pick": pick.model_dump(mode="json")}
    return gzip.compress(json.dumps({**snapshot, "metadata": metadata}).encode())
