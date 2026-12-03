from retrospeedlab.lake.lake.catalog import Layer, Table, table

DAILY_NUMBERS = table(Layer.GOLD, "daily_numbers", ("date", "metric"))
DAILY_TABLES: tuple[Table, ...] = (DAILY_NUMBERS,)
