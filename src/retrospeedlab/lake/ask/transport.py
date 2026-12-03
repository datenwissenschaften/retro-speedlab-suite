from pyarrow import fs

from retrospeedlab.addresses import LAKE_REGION, LAKE_URL

# A bucket of its own, so the ask app's read-only key reaches the public snapshot and nothing else of the lake.
ASK_BUCKET = "retro-speedlab-ask"
ASK_SNAPSHOT = "retrospeedlab.duckdb"
SNAPSHOT_OBJECT = f"{ASK_BUCKET}/{ASK_SNAPSHOT}"


def object_store(access_key: str, secret_key: str) -> fs.S3FileSystem:
    # The S3 client takes the scheme from the endpoint.
    return fs.S3FileSystem(access_key=access_key, secret_key=secret_key, endpoint_override=LAKE_URL, region=LAKE_REGION)
