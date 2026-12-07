from pathlib import Path
from tempfile import TemporaryDirectory

from agentic_data_analyst import index_docs, read_pages
from loguru import logger
from pyarrow import fs
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from retrospeedlab.addresses import DOCS_URL
from retrospeedlab.lake.ask.public import PUBLIC_TABLES, PublicTable
from retrospeedlab.lake.ask.snapshot import write_snapshot
from retrospeedlab.lake.ask.transport import ASK_SNAPSHOT, SNAPSHOT_OBJECT, object_store
from retrospeedlab.lake.lake.tables import read
from retrospeedlab.lake.quality.gate import Gate
from retrospeedlab.lake.settings import LakeSettings, Settings

# The docs site's Markdown; the website's facts are all in the docs or the tables, so its Vue pages stay out.
DOCS_PAGES = Path(__file__).parents[4] / "docs-site" / "pages"
# The docs are English.
STEMMER = "porter"
INDEX_PAGE = "index"


def docs_url(page: Path) -> str:
    folder = page.parent if page.stem == INDEX_PAGE else page.with_suffix("")
    return f"{DOCS_URL}/" + "".join(f"{part}/" for part in folder.parts)


def public_rows(spark: SparkSession, lake: LakeSettings, table: PublicTable) -> DataFrame:
    rows = read(spark, table.source, lake)
    kept = rows if table.where is None else rows.where(table.where)
    return kept.select(*(F.col(column.source).alias(column.name) for column in table.columns))


def export_snapshot(spark: SparkSession, lake: LakeSettings, store: fs.FileSystem, target: str) -> int:
    tables = {table: public_rows(spark, lake, table).toArrow() for table in PUBLIC_TABLES}
    with TemporaryDirectory() as directory:
        path = Path(directory) / ASK_SNAPSHOT
        rows = write_snapshot(path, tables)
        passages = index_docs(path, read_pages(DOCS_PAGES, docs_url), STEMMER)
        fs.copy_files(str(path), target, destination_filesystem=store)
    logger.info(
        f"Ask me anything: {rows} public rows in {len(tables)} tables and {passages} docs passages went to {target}"
    )
    return rows


def export_ask(spark: SparkSession, settings: Settings, gate: Gate) -> int:
    store = object_store(settings.lake.access_key, settings.lake.secret_key)
    return export_snapshot(spark, settings.lake, store, SNAPSHOT_OBJECT)
