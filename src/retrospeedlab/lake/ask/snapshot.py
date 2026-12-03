from pathlib import Path

import duckdb
import pyarrow as pa

from retrospeedlab.lake.ask.public import PublicTable


def literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def write_snapshot(path: Path, tables: dict[PublicTable, pa.Table]) -> int:
    path.unlink(missing_ok=True)
    with duckdb.connect(str(path)) as snapshot:
        for table, rows in tables.items():
            snapshot.from_arrow(rows).create(table.name)
            snapshot.execute(f"COMMENT ON TABLE {table.name} IS {literal(table.description)}")
            for column in table.columns:
                snapshot.execute(f"COMMENT ON COLUMN {table.name}.{column.name} IS {literal(column.description)}")
    return sum(rows.num_rows for rows in tables.values())
