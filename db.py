from pathlib import Path

import duckdb

DATA = Path(__file__).parent / "data"


def get_connection():
    """Return a DuckDB connection with the analysis views already created."""
    con = duckdb.connect()

    con.sql(f"""CREATE VIEW occupancy AS
                SELECT * FROM read_parquet('{DATA / "occupancy_clean.parquet"}')""")
    con.sql(f"""CREATE VIEW nights AS
                SELECT * FROM read_parquet('{DATA / "nights_clean.parquet"}')""")
    con.sql(f"""CREATE VIEW departments AS
                SELECT COD_MOD AS department, LIB_MOD AS department_name
                FROM read_csv('{DATA / "DS_TOUR_FREQ_metadata.csv"}',
                              delim=';', header=true, all_varchar=true)
                WHERE COD_VAR = 'GEO' AND GEO_OBJECT = 'DEP'""")

    con.sql("""CREATE VIEW hotel_monthly AS
               SELECT o.department,
                      d.department_name,
                      o.department || ' (' || d.department_name || ')' AS department_label,
                      o.month, o.year, o.month_num,
                      o.occupancy_rate, n.nights_thousands, o.is_covid
               FROM occupancy AS o
               LEFT JOIN nights AS n
                      ON o.department = n.department AND o.month = n.month
               LEFT JOIN departments AS d
                      ON o.department = d.department""")

    con.sql("""CREATE VIEW department_profile AS
               SELECT department_label,
                      ROUND(AVG(occupancy_rate), 1)   AS avg_occupancy,
                      ROUND(AVG(nights_thousands), 1) AS avg_nights_thousands
               FROM hotel_monthly
               WHERE NOT is_covid
               GROUP BY department_label""")
    return con
